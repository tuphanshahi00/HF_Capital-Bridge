from django.db import IntegrityError, transaction
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsEmailVerified, user_has_staff_role
from apps.campaigns.models import Campaign, CampaignUpdate
from apps.campaigns.permissions import can_manage_campaign_updates
from apps.campaigns.views import PUBLIC_CAMPAIGN_STATUSES
from .models import CampaignComment, CampaignCommentReport, CampaignFollow, CampaignPoll, CampaignPollOption, CampaignPollVote, Notification
from .serializers import CampaignCommentSerializer, CampaignFollowSerializer, CampaignPollSerializer, NotificationSerializer
from .services import mark_notification_read, notify_user


def _is_public_campaign(campaign):
    return campaign.status in PUBLIC_CAMPAIGN_STATUSES


def _resolve_campaign_reference(reference):
    """Resolve a UUID campaign ID or public slug without invalid UUID lookups."""
    from uuid import UUID

    value = str(reference or "").strip()
    if not value or len(value) > 210:
        return None
    try:
        campaign_id = UUID(value)
    except (TypeError, ValueError, AttributeError):
        return Campaign.objects.filter(slug=value).first()
    return Campaign.objects.filter(pk=campaign_id).first()


class CampaignFollowListView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_follow"

    def get_throttles(self):
        return [] if self.request.method == "GET" else super().get_throttles()

    def get(self, request):
        qs = CampaignFollow.objects.filter(user=request.user).select_related("campaign").order_by("-created_at")
        return Response({"results": CampaignFollowSerializer(qs[:300], many=True).data})

    def post(self, request):
        campaign_ref = request.data.get("campaign_id") or request.data.get("campaign_slug")
        if not campaign_ref:
            raise ValidationError({"campaign_id": "A campaign ID or slug is required."})
        campaign = _resolve_campaign_reference(campaign_ref)
        if not campaign or not _is_public_campaign(campaign):
            raise ValidationError({"campaign_id": "Only a published or active campaign can be followed."})
        if campaign.creator_id == request.user.pk:
            raise ValidationError({"campaign_id": "You cannot follow your own campaign."})
        preference_supplied = "notifications_enabled" in request.data
        notifications_enabled = request.data.get("notifications_enabled", True)
        if not isinstance(notifications_enabled, bool):
            raise ValidationError({"notifications_enabled": "This value must be true or false."})
        follow, created = CampaignFollow.objects.get_or_create(
            campaign=campaign,
            user=request.user,
            defaults={"notifications_enabled": notifications_enabled},
        )
        if not created and preference_supplied and follow.notifications_enabled != notifications_enabled:
            follow.notifications_enabled = notifications_enabled
            follow.save(update_fields=["notifications_enabled"])
        if created:
            notify_user(
                recipient=campaign.creator,
                kind=Notification.Kind.NEW_FOLLOWER,
                title="Your campaign has a new follower",
                message=f"Someone started following {campaign.title}.",
                target_path="/creator/dashboard",
                dedupe_key=f"new-follower:{campaign.pk}:{request.user.pk}",
            )
        return Response(CampaignFollowSerializer(follow).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    def delete(self, request):
        campaign_ref = request.query_params.get("campaign_id") or request.data.get("campaign_id")
        if not campaign_ref:
            raise ValidationError({"campaign_id": "A campaign ID is required."})
        campaign = _resolve_campaign_reference(campaign_ref)
        if campaign is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        deleted, _ = CampaignFollow.objects.filter(user=request.user, campaign=campaign).delete()
        return Response(status=status.HTTP_204_NO_CONTENT if deleted else status.HTTP_404_NOT_FOUND)


class CommunityFeedView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        campaign_ids = CampaignFollow.objects.filter(user=request.user).values_list("campaign_id", flat=True)
        updates = CampaignUpdate.objects.filter(
            campaign_id__in=campaign_ids,
            is_public=True,
            campaign__status__in=PUBLIC_CAMPAIGN_STATUSES,
        ).select_related("campaign", "author").order_by("-created_at")[:100]
        results = [{
            "id": str(item.pk), "campaign_id": str(item.campaign_id),
            "campaign_slug": item.campaign.slug, "campaign_title": item.campaign.title,
            "title": item.title, "body": item.body, "author_name": item.author.display_name or "Campaign team",
            "created_at": item.created_at.isoformat(),
        } for item in updates]
        return Response({"results": results})


class CampaignCommentsView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_comment"

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEmailVerified()]

    def get_campaign(self):
        return get_object_or_404(Campaign, slug=self.kwargs["slug"])

    def get(self, request, slug):
        campaign = self.get_campaign()
        if not _is_public_campaign(campaign) and not (request.user.is_authenticated and can_manage_campaign_updates(request.user, campaign)):
            raise PermissionDenied("Comments are not available for this campaign.")
        reply_queryset = CampaignComment.objects.filter(
            status=CampaignComment.Status.PUBLISHED
        ).select_related("author").order_by("created_at")
        qs = CampaignComment.objects.filter(campaign=campaign).select_related(
            "author", "campaign", "parent"
        ).prefetch_related(Prefetch("replies", queryset=reply_queryset))
        if request.user.is_authenticated and can_manage_campaign_updates(request.user, campaign):
            pass
        elif request.user.is_authenticated:
            qs = qs.filter(Q(status=CampaignComment.Status.PUBLISHED) | Q(author=request.user))
        else:
            qs = qs.filter(status=CampaignComment.Status.PUBLISHED)
        qs = qs.filter(parent__isnull=True).order_by("created_at")[:200]
        results = []
        for comment in qs:
            serializer_context = {"request": request}
            row = CampaignCommentSerializer(comment, context=serializer_context).data
            row["replies"] = CampaignCommentSerializer(comment.replies.all(), many=True, context=serializer_context).data
            results.append(row)
        return Response({"results": results})

    @transaction.atomic
    def post(self, request, slug):
        campaign = self.get_campaign()
        if not _is_public_campaign(campaign):
            raise ValidationError("Comments can only be added to published campaigns.")
        body = str(request.data.get("body") or "").strip()
        if len(body) < 2 or len(body) > 3000:
            raise ValidationError({"body": "Comment must contain 2–3,000 characters."})
        parent = None
        parent_id = request.data.get("parent_id")
        if parent_id:
            parent = get_object_or_404(CampaignComment, pk=parent_id, campaign=campaign, status=CampaignComment.Status.PUBLISHED)
            if parent.parent_id:
                raise ValidationError({"parent_id": "Replies can be one level deep."})
        comment = CampaignComment.objects.create(campaign=campaign, author=request.user, parent=parent, body=body)
        recipient = parent.author if parent and parent.author_id != request.user.pk else campaign.creator
        if recipient_id := getattr(recipient, "pk", None):
            notify_user(
                recipient=recipient,
                kind=Notification.Kind.REPLY if parent else Notification.Kind.COMMENT,
                title="New campaign reply" if parent else "New campaign comment",
                message=f"A supporter commented on {campaign.title}.",
                target_path=f"/campaign/{campaign.slug}",
                dedupe_key=f"campaign-comment:{comment.pk}:recipient:{recipient_id}",
            )
        return Response(CampaignCommentSerializer(comment, context={"request": request}).data, status=status.HTTP_201_CREATED)


class CampaignCommentDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def patch(self, request, slug, comment_id):
        campaign = get_object_or_404(Campaign, slug=slug)
        comment = get_object_or_404(CampaignComment, campaign=campaign, pk=comment_id)
        is_author = comment.author_id == request.user.pk
        is_manager = can_manage_campaign_updates(request.user, campaign)
        is_moderator = user_has_staff_role(request.user, "moderator") or user_has_staff_role(request.user, "administrator")
        if not (is_author or is_manager or is_moderator):
            raise PermissionDenied()
        body = request.data.get("body")
        if body is not None:
            if not isinstance(body, str):
                raise ValidationError({"body": "Comment body must be text."})
            body = body.strip()
            if not is_author or not body or len(body) > 3000:
                raise ValidationError({"body": "Only the comment author can edit a non-empty comment up to 3,000 characters."})
            comment.body = body
            comment.edited_at = timezone.now()
        action = str(request.data.get("action") or "").strip().lower()
        if action == "hide":
            if not (is_manager or is_moderator):
                raise PermissionDenied("Only campaign managers or moderators can hide a comment.")
            comment.status = CampaignComment.Status.HIDDEN
        elif action:
            raise ValidationError({"action": "Only the supported hide action is available."})
        elif body is None:
            raise ValidationError({"action": "Provide a comment body or the supported hide action."})
        comment.save(update_fields=["body", "edited_at", "status", "updated_at"])
        return Response(CampaignCommentSerializer(comment, context={"request": request}).data)

    def delete(self, request, slug, comment_id):
        campaign = get_object_or_404(Campaign, slug=slug)
        comment = get_object_or_404(CampaignComment, campaign=campaign, pk=comment_id)
        if comment.author_id != request.user.pk and not can_manage_campaign_updates(request.user, campaign) and not (
            user_has_staff_role(request.user, "moderator") or user_has_staff_role(request.user, "administrator")
        ):
            raise PermissionDenied()
        comment.status = CampaignComment.Status.HIDDEN
        comment.save(update_fields=["status", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class CampaignCommentReportView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_comment_report"

    def post(self, request, slug, comment_id):
        campaign = get_object_or_404(Campaign, slug=slug)
        comment = get_object_or_404(CampaignComment, campaign=campaign, pk=comment_id, status=CampaignComment.Status.PUBLISHED)
        if comment.author_id == request.user.pk:
            raise ValidationError("You cannot report your own comment.")
        reason = str(request.data.get("reason") or "").strip()
        details = str(request.data.get("details") or "").strip()
        if not reason or len(reason) > 80:
            raise ValidationError({"reason": "A report reason of 1–80 characters is required."})
        if len(details) > 1000:
            raise ValidationError({"details": "Report details cannot exceed 1,000 characters."})
        report, created = CampaignCommentReport.objects.get_or_create(
            comment=comment, reporter=request.user,
            defaults={"reason": reason, "details": details},
        )
        return Response({"id": str(report.pk), "status": report.status}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class CreatorCommentsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        from apps.campaigns.models import CampaignTeamMembership
        campaign_ids = set(Campaign.objects.filter(creator=request.user).values_list("pk", flat=True))
        campaign_ids.update(Campaign.objects.filter(organization__memberships__user=request.user, organization__memberships__status="active", organization__memberships__role__in=("owner", "admin", "editor")).values_list("pk", flat=True))
        campaign_ids.update(CampaignTeamMembership.objects.filter(user=request.user, active=True, role__in=("editor", "story_manager", "updates_manager")).values_list("campaign_id", flat=True))
        comments = CampaignComment.objects.filter(campaign_id__in=campaign_ids).select_related("campaign", "author").order_by("-created_at")[:200]
        rows = [{**CampaignCommentSerializer(item, context={"request": request}).data, "campaign_title": item.campaign.title} for item in comments]
        return Response({"results": rows})


class CampaignPollListCreateView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_poll"

    def get(self, request):
        campaign_ref = request.query_params.get("campaign_id") or request.query_params.get("campaign_slug")
        if not campaign_ref:
            raise ValidationError({"campaign_id": "A campaign ID or slug is required."})
        campaign = _resolve_campaign_reference(campaign_ref)
        if not campaign or not _is_public_campaign(campaign):
            raise ValidationError("Polls are not available for this campaign.")
        option_queryset = CampaignPollOption.objects.annotate(vote_count=Count("votes")).order_by("sort_order", "created_at")
        polls = CampaignPoll.objects.filter(
            campaign=campaign,
            status=CampaignPoll.Status.OPEN,
        ).filter(
            Q(closes_at__isnull=True) | Q(closes_at__gt=timezone.now())
        ).prefetch_related(Prefetch("options", queryset=option_queryset), "votes")
        return Response({"results": CampaignPollSerializer(polls, many=True, context={"request": request}).data})

    def post(self, request):
        if not request.user.is_authenticated or request.user.email_verified_at is None:
            raise PermissionDenied("A verified account is required to create a campaign poll.")
        campaign_ref = request.data.get("campaign_id") or request.data.get("campaign_slug")
        campaign = _resolve_campaign_reference(campaign_ref)
        if not campaign or not can_manage_campaign_updates(request.user, campaign):
            raise PermissionDenied("Only the campaign creator or updates manager can create a poll.")
        if campaign.status not in PUBLIC_CAMPAIGN_STATUSES:
            raise ValidationError("Polls can only be created for published campaigns.")
        question = str(request.data.get("question") or "").strip()
        options = request.data.get("options")
        if len(question) < 5 or len(question) > 240 or not isinstance(options, list) or not 2 <= len(options) <= 8:
            raise ValidationError("A poll requires a 5–240 character question and 2–8 options.")
        labels = []
        for item in options:
            raw_label = item.get("label") if isinstance(item, dict) else item
            if not isinstance(raw_label, str):
                raise ValidationError({"options": "Each poll option must be a text label."})
            labels.append(raw_label.strip())
        if any(not label or len(label) > 160 for label in labels) or len(set(label.casefold() for label in labels)) != len(labels):
            raise ValidationError({"options": "Poll options must be unique non-empty labels up to 160 characters."})
        raw_closes_at = request.data.get("closes_at")
        closes_at = None
        if raw_closes_at:
            closes_at = parse_datetime(str(raw_closes_at))
            if closes_at is None or timezone.is_naive(closes_at):
                raise ValidationError({"closes_at": "Provide a valid ISO-8601 date-time with a timezone."})
            if closes_at <= timezone.now():
                raise ValidationError({"closes_at": "Poll closing time must be in the future."})
        description = str(request.data.get("description") or "").strip()
        if len(description) > 1000:
            raise ValidationError({"description": "Description cannot exceed 1,000 characters."})
        with transaction.atomic():
            poll = CampaignPoll.objects.create(campaign=campaign, question=question, description=description, created_by=request.user, closes_at=closes_at)
            CampaignPollOption.objects.bulk_create([CampaignPollOption(poll=poll, label=label, sort_order=index) for index, label in enumerate(labels)])
        return Response(CampaignPollSerializer(poll, context={"request": request}).data, status=status.HTTP_201_CREATED)


class CampaignPollVoteView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_poll_vote"

    @transaction.atomic
    def post(self, request):
        poll_id = request.data.get("poll_id")
        option_id = request.data.get("option_id")
        poll = get_object_or_404(CampaignPoll.objects.select_for_update(of=("self",)).select_related("campaign"), pk=poll_id)
        campaign_ref = request.data.get("campaign_id") or request.data.get("campaign_slug")
        if campaign_ref:
            supplied_campaign = _resolve_campaign_reference(campaign_ref)
            if supplied_campaign is None or supplied_campaign.pk != poll.campaign_id:
                raise ValidationError({"campaign_id": "This poll does not belong to the supplied campaign."})
        if not _is_public_campaign(poll.campaign) or poll.status != CampaignPoll.Status.OPEN or (poll.closes_at and poll.closes_at <= timezone.now()):
            raise ValidationError("This poll is closed.")
        option = get_object_or_404(CampaignPollOption, poll=poll, pk=option_id)
        if poll.campaign.creator_id == request.user.pk:
            raise ValidationError("Campaign creators cannot vote in their own poll.")
        try:
            # Use a savepoint so a duplicate-vote constraint does not poison the outer transaction.
            with transaction.atomic():
                vote = CampaignPollVote.objects.create(poll=poll, option=option, voter=request.user)
        except IntegrityError:
            if CampaignPollVote.objects.filter(poll=poll, voter=request.user).exists():
                raise ValidationError("You have already voted in this poll.")
            raise
        return Response({"poll_id": str(poll.pk), "option_id": str(vote.option_id), "recorded": True}, status=status.HTTP_201_CREATED)


class CampaignPollDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    @transaction.atomic
    def patch(self, request, poll_id):
        poll = get_object_or_404(CampaignPoll.objects.select_for_update(of=("self",)), pk=poll_id)
        if not can_manage_campaign_updates(request.user, poll.campaign):
            raise PermissionDenied("Only campaign managers can close or archive this poll.")
        action = str(request.data.get("action") or "").strip().lower()
        if action == "close" and poll.status == CampaignPoll.Status.OPEN:
            poll.status = CampaignPoll.Status.CLOSED
        elif action == "archive" and poll.status in {CampaignPoll.Status.OPEN, CampaignPoll.Status.CLOSED}:
            poll.status = CampaignPoll.Status.ARCHIVED
        else:
            raise ValidationError({"action": "Choose a valid close or archive action for the current poll state."})
        poll.save(update_fields=["status"])
        return Response(CampaignPollSerializer(poll, context={"request": request}).data)


class CommentReportsQueueView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        if not (user_has_staff_role(request.user, "moderator") or user_has_staff_role(request.user, "administrator")):
            raise PermissionDenied("A moderator or administrator role is required.")
        reports = CampaignCommentReport.objects.filter(status=CampaignCommentReport.Status.OPEN).select_related(
            "comment", "comment__campaign", "comment__author", "reporter"
        ).order_by("created_at")[:300]
        return Response({"results": [{
            "id": str(report.pk),
            "comment_id": str(report.comment_id),
            "campaign_id": str(report.comment.campaign_id),
            "campaign_slug": report.comment.campaign.slug,
            "campaign_title": report.comment.campaign.title,
            "comment_body": report.comment.body,
            "comment_status": report.comment.status,
            "author_name": report.comment.author.display_name or "Supporter",
            "reason": report.reason,
            "details": report.details,
            "created_at": report.created_at.isoformat(),
        } for report in reports]})


class CommentReportReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    @transaction.atomic
    def patch(self, request, report_id):
        if not (user_has_staff_role(request.user, "moderator") or user_has_staff_role(request.user, "administrator")):
            raise PermissionDenied("A moderator or administrator role is required.")
        report = get_object_or_404(
            CampaignCommentReport.objects.select_for_update(of=("self",)).select_related("comment"), pk=report_id
        )
        if report.status != CampaignCommentReport.Status.OPEN:
            raise ValidationError("This report has already been reviewed.")
        action = str(request.data.get("action") or "").strip().lower()
        note = str(request.data.get("review_note") or "").strip()
        if len(note) > 500:
            raise ValidationError({"review_note": "Review note cannot exceed 500 characters."})
        if action == "hide":
            report.comment.status = CampaignComment.Status.HIDDEN
            report.comment.save(update_fields=["status", "updated_at"])
            report.status = CampaignCommentReport.Status.REVIEWED
        elif action == "dismiss":
            report.status = CampaignCommentReport.Status.DISMISSED
        else:
            raise ValidationError({"action": "Choose either hide or dismiss."})
        report.reviewed_by = request.user
        report.review_note = note
        report.reviewed_at = timezone.now()
        report.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])
        return Response({"id": str(report.pk), "status": report.status, "reviewed_at": report.reviewed_at.isoformat()})


class NotificationListView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        qs = Notification.objects.filter(recipient=request.user).order_by("-created_at")[:200]
        return Response({"results": NotificationSerializer(qs, many=True).data, "unread_count": Notification.objects.filter(recipient=request.user, read_at__isnull=True).count()})


class NotificationDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def patch(self, request, notification_id):
        notification = get_object_or_404(Notification, recipient=request.user, pk=notification_id)
        if request.data.get("read") is not True:
            raise ValidationError({"read": "Only marking a notification as read is supported."})
        notification = mark_notification_read(notification)
        return Response(NotificationSerializer(notification).data)


class NotificationReadAllView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request):
        count = Notification.objects.filter(recipient=request.user, read_at__isnull=True).update(read_at=timezone.now())
        return Response({"updated": count})



class DeviceTokenView(APIView):
    """Register or remove the signed-in user's Expo push token (mobile app)."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        from django.utils import timezone

        from .models import DeviceToken

        token = str(request.data.get("token") or "").strip()
        if not (token.startswith("ExponentPushToken[") or token.startswith("ExpoPushToken[")) or len(token) > 200 or not token.endswith("]"):
            raise ValidationError({"token": "A valid Expo push token is required."})
        platform = str(request.data.get("platform") or "android")[:16]
        obj, _ = DeviceToken.objects.update_or_create(
            token=token, defaults={"user": request.user, "platform": platform, "last_seen_at": timezone.now()}
        )
        return Response({"id": str(obj.id)}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        from .models import DeviceToken

        token = str(request.query_params.get("token") or request.data.get("token") or "")
        DeviceToken.objects.filter(user=request.user, token=token).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
