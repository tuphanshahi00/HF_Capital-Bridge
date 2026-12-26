from functools import wraps

from django.conf import settings
from django.core.cache import cache
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied, ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Prefetch, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import StaffRoleAssignment
from apps.accounts.permissions import IsEmailVerified, user_has_staff_role
from apps.campaigns.models import Campaign
from apps.community.models import CampaignCommentReport
from apps.finance.models import DonationIntent, PayoutRequest, RefundRecord
from apps.organizations.models import Organization, OrganizationEvidence, OrganizationEvidenceReviewEvent
from apps.payments.models import PaymentAttempt
from .models import (
    AdminAuditEvent,
    FeedbackEntry,
    PenetrationTestAssessment,
    SecurityControlEvidence,
    StaffRoleChangeRequest,
    SupportTicket,
)
from .permissions import (
    IsVerifiedAdmin,
    IsVerifiedAdminOrFinance,
    IsVerifiedAdminOrFinance,
    IsVerifiedAdminOrModerator,
    IsVerifiedAdminOrReviewer,
    IsVerifiedAdminOrSecurity,
    IsVerifiedAdminOrSupport,
    IsVerifiedStaff,
    is_platform_administrator,
)
from .serializers import (
    AdminAuditEventSerializer,
    AdminUserSerializer,
    FeedbackEntrySerializer,
    PenetrationTestAssessmentSerializer,
    SecurityControlEvidenceSerializer,
    StaffRoleChangeRequestSerializer,
    SupportTicketSerializer,
)
from .services import (
    SECURITY_CHECKS,
    build_security_readiness,
    record_admin_audit,
    request_staff_role_change,
    review_penetration_test,
    review_security_control,
    review_staff_role_change,
)

User = get_user_model()


def _admin_user_roles(user):
    return list(user.staff_role_assignments.filter(revoked_at__isnull=True).values_list("role", flat=True))


def _admin_list_payload(rows):
    return {"results": rows, "count": len(rows)}


def _paginate(request, qs, search_fields=()):
    """Server-side search and paging. Returns (items, meta); meta["count"] is the full match count."""
    search = str(request.query_params.get("search") or "").strip()
    if search and search_fields:
        match = Q()
        for field in search_fields:
            match |= Q(**{f"{field}__icontains": search})
        qs = qs.filter(match)

    def number(name, default):
        try:
            return max(1, int(request.query_params.get(name, default)))
        except (TypeError, ValueError):
            return default

    size = min(number("page_size", 200), 200)
    count = qs.count()
    pages = max(1, -(-count // size))
    page = min(number("page", 1), pages)
    return qs[(page - 1) * size:page * size], {"count": count, "page": page, "pages": pages}


def _service_call(function, **kwargs):
    try:
        return function(**kwargs)
    except DjangoValidationError as exc:
        if getattr(exc, "message_dict", None):
            raise ValidationError(exc.message_dict) from exc
        raise ValidationError(getattr(exc, "messages", [str(exc)])) from exc
    except DjangoPermissionDenied as exc:
        raise PermissionDenied(str(exc)) from exc


def cached_per_user(view):
    """Admin counts cost many queries; reuse them briefly for the same staff user."""
    @wraps(view)
    def get(self, request):
        seconds = getattr(settings, "ADMIN_CACHE_SECONDS", 20)
        key = f"admin:{view.__qualname__}:{request.user.pk}"
        data = cache.get(key) if seconds else None
        if data is None:
            data = view(self, request).data
            if seconds:
                cache.set(key, data, seconds)
        return Response(data)
    return get


class AdminDashboardView(APIView):
    permission_classes = [IsVerifiedStaff]

    @cached_per_user
    def get(self, request):
        from apps.community.models import Notification
        from apps.fulfilment.models import RewardOrder

        roles = set(_admin_user_roles(request.user))
        is_superuser = bool(request.user.is_superuser)
        is_admin = is_superuser or StaffRoleAssignment.Role.ADMINISTRATOR in roles
        is_reviewer = StaffRoleAssignment.Role.VERIFICATION_REVIEWER in roles
        is_moderator = StaffRoleAssignment.Role.MODERATOR in roles
        is_finance = StaffRoleAssignment.Role.FINANCE_REVIEWER in roles
        is_support = StaffRoleAssignment.Role.SUPPORT in roles
        is_security = StaffRoleAssignment.Role.SECURITY_ADMIN in roles
        metrics = []

        def add(key, label, value):
            metrics.append({"key": key, "label": label, "value": value})

        if is_admin:
            add("total_users", "Registered users", User.objects.count())
            add("active_users", "Active users", User.objects.filter(is_active=True).count())
            add("organizations", "Organizations", Organization.objects.count())
            add("campaigns", "Campaigns", Campaign.objects.count())
            add("campaigns_under_review", "Campaigns awaiting review", Campaign.objects.filter(status__in=(Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW)).count())
            add("verified_payments", "Verified contributions", DonationIntent.objects.filter(status=DonationIntent.Status.SUCCEEDED, confirmed_at__isnull=False).count())
            add("refunds_pending", "Refunds awaiting review", RefundRecord.objects.filter(status=RefundRecord.Status.REQUESTED).count())
            add("payouts_pending", "Payouts awaiting review", PayoutRequest.objects.filter(status=PayoutRequest.Status.REQUESTED).count())
            add("open_support", "Open support tickets", SupportTicket.objects.exclude(status__in=(SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED)).count())
            add("open_reports", "Open comment reports", CampaignCommentReport.objects.filter(status=CampaignCommentReport.Status.OPEN).count())
            add("reward_orders", "Reward orders", RewardOrder.objects.count())
        else:
            if is_reviewer or is_moderator:
                add("campaigns", "Campaigns", Campaign.objects.count())
                add("campaigns_under_review", "Campaigns awaiting review", Campaign.objects.filter(status__in=(Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW)).count())
                add("open_reports", "Open comment reports", CampaignCommentReport.objects.filter(status=CampaignCommentReport.Status.OPEN).count())
                if is_reviewer:
                    add("organizations", "Organizations", Organization.objects.count())
            if is_finance:
                add("verified_payments", "Verified contributions", DonationIntent.objects.filter(status=DonationIntent.Status.SUCCEEDED, confirmed_at__isnull=False).count())
                add("refunds_pending", "Refunds awaiting review", RefundRecord.objects.filter(status=RefundRecord.Status.REQUESTED).count())
                add("payouts_pending", "Payouts awaiting review", PayoutRequest.objects.filter(status=PayoutRequest.Status.REQUESTED).count())
                add("reward_orders", "Reward orders", RewardOrder.objects.count())
            if is_support:
                add("open_support", "Open support tickets", SupportTicket.objects.exclude(status__in=(SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED)).count())

        # A staff dashboard may show the signed-in user's own notification count,
        # never a platform-wide count of other users' private notifications.
        add("unread_notifications", "Your unread notifications", Notification.objects.filter(
            recipient=request.user, read_at__isnull=True
        ).count())

        payload = {"metrics": metrics}
        if is_admin or is_security:
            recent = AdminAuditEvent.objects.select_related("actor").order_by("-created_at")[:8]
            payload["recent_activity"] = [{
                "id": str(row.pk), "actor": row.actor.display_name or row.actor.email,
                "action": row.action, "target_type": row.target_type,
                "target_id": row.target_id, "outcome": row.outcome,
                "created_at": row.created_at.isoformat(),
            } for row in recent]
        return Response(payload)


class AdminUserListView(APIView):
    permission_classes = [IsVerifiedAdminOrSupport]

    def get(self, request):
        qs = User.objects.all().order_by("-date_joined")
        state = request.query_params.get("status")
        if state == "active":
            qs = qs.filter(is_active=True)
        elif state == "inactive":
            qs = qs.filter(is_active=False)
        qs = qs.prefetch_related(Prefetch(
            "staff_role_assignments",
            queryset=StaffRoleAssignment.objects.filter(revoked_at__isnull=True),
            to_attr="active_role_rows",
        ))
        items, meta = _paginate(request, qs, ("email", "display_name"))
        return Response({"results": AdminUserSerializer(items, many=True).data, **meta})


class AdminUserStatusView(APIView):
    permission_classes = [IsVerifiedAdmin]

    @transaction.atomic
    def post(self, request, user_id):
        target = get_object_or_404(User.objects.select_for_update(of=("self",)), pk=user_id)
        desired = request.data.get("is_active")
        reason = str(request.data.get("reason") or "").strip()
        if not isinstance(desired, bool):
            raise ValidationError({"is_active": "A boolean is required."})
        if len(reason) < 10:
            raise ValidationError({"reason": "Provide a reason of at least 10 characters."})
        if target.pk == request.user.pk:
            raise PermissionDenied("Administrators cannot change their own account status here.")
        if target.is_superuser:
            raise PermissionDenied("Superuser accounts cannot be modified through this API.")
        if target.is_active == desired:
            return Response(AdminUserSerializer(target).data)
        target.is_active = desired
        target.save(update_fields=("is_active",))
        if not desired:
            now = timezone.now()
            StaffRoleAssignment.objects.filter(user=target, revoked_at__isnull=True).update(revoked_at=now, revoked_by=request.user)
        record_admin_audit(
            actor=request.user, action="user.activated" if desired else "user.deactivated",
            target_type="user", target_id=str(target.pk), reason=reason,
        )
        return Response(AdminUserSerializer(target).data)


class AdminCreatorListView(APIView):
    permission_classes = [IsVerifiedAdminOrReviewer]

    def get(self, request):
        qs = User.objects.filter(campaigns_created__isnull=False).annotate(campaign_count=Count("campaigns_created", distinct=True)).order_by("-date_joined").distinct()
        items, meta = _paginate(request, qs, ("email", "display_name"))
        rows = [{
            "id": str(user.pk), "creator_name": user.display_name or user.email,
            "email": user.email, "verification_status": "identity_verified" if user.email_verified_at else "email_unverified",
            "campaign_count": user.campaign_count, "status": "active" if user.is_active else "inactive",
        } for user in items]
        return Response({"results": rows, **meta})


class AdminCampaignListView(APIView):
    permission_classes = [IsVerifiedAdminOrModerator]

    def get(self, request):
        qs = Campaign.objects.select_related("creator", "organization").order_by("-created_at")
        state = request.query_params.get("status")
        if state:
            qs = qs.filter(status=state)
        items, meta = _paginate(request, qs, ("title", "creator__email"))
        rows = [{
            "id": str(item.pk), "title": item.title,
            "creator_name": item.creator.display_name or item.creator.email,
            "category": item.category, "status": item.status,
            "created_at": item.created_at.isoformat(),
        } for item in items]
        return Response({"results": rows, **meta})


class AdminCampaignHideView(APIView):
    """Take a listed project off the website. The creator cannot republish a hidden project."""
    permission_classes = [IsVerifiedAdminOrModerator]

    @transaction.atomic
    def post(self, request, campaign_id):
        campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), pk=campaign_id)
        reason = str(request.data.get("reason") or "").strip()
        if len(reason) < 10:
            raise ValidationError({"reason": "Provide a reason of at least 10 characters."})
        if campaign.status not in (Campaign.Status.PUBLISHED, Campaign.Status.ACTIVE):
            raise ValidationError({"status": "Only a listed project can be hidden."})
        campaign.status = Campaign.Status.REJECTED
        campaign.payment_eligibility = Campaign.PaymentEligibility.DISABLED
        campaign.review_note = reason[:3000]
        campaign.save(update_fields=("status", "payment_eligibility", "review_note", "updated_at"))
        record_admin_audit(actor=request.user, action="campaign.hidden", target_type="campaign", target_id=str(campaign.pk), reason=reason)
        return Response({"id": str(campaign.pk), "status": campaign.status})


class AdminOrganizationListView(APIView):
    permission_classes = [IsVerifiedAdminOrReviewer]

    def get(self, request):
        qs = Organization.objects.select_related("created_by").order_by("-created_at")
        state = request.query_params.get("verification_status")
        if state:
            qs = qs.filter(verification_status=state)
        items, meta = _paginate(request, qs, ("name", "created_by__email"))
        rows = [{
            "id": str(item.pk), "name": item.name, "organization_type": item.organization_type,
            "verification_status": item.verification_status,
            "creator_name": item.created_by.display_name or item.created_by.email,
            "created_at": item.created_at.isoformat(),
        } for item in items]
        return Response({"results": rows, **meta})


class AdminOrganizationVerificationView(APIView):
    permission_classes = [IsVerifiedAdminOrReviewer]

    @transaction.atomic
    def post(self, request, organization_id):
        organization = get_object_or_404(Organization.objects.select_for_update(of=("self",)), pk=organization_id)
        decision = str(request.data.get("decision") or "").strip().lower()
        reason = str(request.data.get("reason") or "").strip()
        allowed = {"verified", "changes_requested", "rejected", "suspended"}
        if decision not in allowed:
            raise ValidationError({"decision": "Choose a supported organization verification decision."})
        if decision == "verified":
            if not is_platform_administrator(request.user):
                raise PermissionDenied("Only a platform administrator can finalize organization verification after independent evidence review.")
            if organization.verification_status != Organization.VerificationStatus.PENDING_REVIEW:
                raise ValidationError({"decision": "Only an organization with a submitted verification case can be verified."})
            required = {OrganizationEvidence.EvidenceType.IDENTITY, OrganizationEvidence.EvidenceType.AUTHORITY}
            if organization.organization_type in {Organization.Type.NONPROFIT, Organization.Type.COMPANY, Organization.Type.EDUCATION}:
                required.add(OrganizationEvidence.EvidenceType.REGISTRATION)
            latest_required = {}
            for item in organization.evidence_documents.filter(evidence_type__in=required).select_related("reviewed_by").order_by("-created_at", "-pk"):
                latest_required.setdefault(item.evidence_type, item)
            if set(latest_required) != required or any(item.status != OrganizationEvidence.Status.VERIFIED for item in latest_required.values()):
                raise ValidationError({"decision": "The latest identity, authority and (where applicable) registration documents must be independently verified first."})
            if any(item.reviewed_by_id == request.user.pk for item in latest_required.values()):
                raise ValidationError({"decision": "A different administrator must finalize verification after the evidence reviewer."})
            latest_all = {}
            for item in organization.evidence_documents.select_related("reviewed_by").order_by("-created_at", "-pk"):
                latest_all.setdefault(item.evidence_type, item)
            if any(item.status != OrganizationEvidence.Status.VERIFIED for item in latest_all.values()):
                raise ValidationError({"decision": "The latest document in every submitted evidence category must be verified before final organization verification."})
            if any(item.reviewed_by_id == request.user.pk for item in latest_all.values()):
                raise ValidationError({"decision": "The final organization decision must be made by someone other than the evidence reviewer."})
        if len(reason) < 5:
            raise ValidationError({"reason": "A review reason of at least 5 characters is required."})
        previous = organization.verification_status
        organization.verification_status = decision
        organization.save(update_fields=("verification_status", "updated_at"))
        record_admin_audit(
            actor=request.user, action="organization.verification_decision",
            target_type="organization", target_id=str(organization.pk), reason=reason,
            metadata={"previous_status": previous, "new_status": decision},
        )
        return Response({"id": str(organization.pk), "verification_status": organization.verification_status})


class AdminPaymentListView(APIView):
    permission_classes = [IsVerifiedAdminOrFinance]

    def get(self, request):
        qs = PaymentAttempt.objects.select_related("donation", "donation__campaign").order_by("-created_at")
        state = request.query_params.get("status")
        if state:
            qs = qs.filter(status=state)
        items, meta = _paginate(request, qs, ("merchant_reference", "donation__campaign__title"))
        rows = [{
            "id": str(item.pk), "reference": item.merchant_reference,
            "campaign_title": item.donation.campaign.title,
            "amount": str(item.amount), "currency": item.currency,
            "provider": item.provider, "status": item.status,
            "created_at": item.created_at.isoformat(),
        } for item in items]
        return Response({"results": rows, **meta})


class AdminRefundListView(APIView):
    permission_classes = [IsVerifiedAdminOrFinance]

    def get(self, request):
        qs = RefundRecord.objects.select_related("donation", "donation__campaign", "requested_by").order_by("-created_at")
        state = request.query_params.get("status")
        if state:
            qs = qs.filter(status=state)
        items, meta = _paginate(request, qs, ("donation__provider_reference", "donation__campaign__title"))
        rows = [{
            "id": str(item.pk), "reference": str(item.pk),
            "contribution_reference": item.donation.provider_reference or str(item.donation_id),
            "amount": str(item.amount), "currency": item.donation.currency,
            "status": item.status, "requested_at": item.created_at.isoformat(),
        } for item in items]
        return Response({"results": rows, **meta})


class AdminPayoutListView(APIView):
    permission_classes = [IsVerifiedAdminOrFinance]

    def get(self, request):
        qs = PayoutRequest.objects.select_related("campaign", "campaign__creator").order_by("-created_at")
        state = request.query_params.get("status")
        if state:
            qs = qs.filter(status=state)
        items, meta = _paginate(request, qs, ("campaign__title", "campaign__creator__email"))
        rows = [{
            "id": str(item.pk), "reference": str(item.pk),
            "creator_name": item.campaign.creator.display_name or item.campaign.creator.email,
            "amount": str(item.amount), "currency": item.currency,
            "status": item.status, "requested_at": item.created_at.isoformat(),
        } for item in items]
        return Response({"results": rows, **meta})


class AdminCommentReportListView(APIView):
    permission_classes = [IsVerifiedAdminOrModerator]

    def get(self, request):
        qs = CampaignCommentReport.objects.select_related("comment", "comment__campaign").order_by("-created_at")
        state = request.query_params.get("status", CampaignCommentReport.Status.OPEN)
        if state:
            qs = qs.filter(status=state)
        items, meta = _paginate(request, qs, ("reason", "comment__campaign__title"))
        rows = [{
            "id": str(item.pk), "reference": str(item.pk),
            "target_type": "campaign_comment", "reason": item.reason,
            "status": item.status, "created_at": item.created_at.isoformat(),
            "campaign_title": item.comment.campaign.title,
        } for item in items]
        return Response({"results": rows, **meta})


class StaffRoleChangeRequestListCreateView(APIView):
    permission_classes = [IsVerifiedAdmin]

    def get(self, request):
        qs = StaffRoleChangeRequest.objects.select_related("target_user", "requested_by", "reviewed_by").order_by("-requested_at")[:200]
        return Response(StaffRoleChangeRequestSerializer(qs, many=True).data)

    def post(self, request):
        target = get_object_or_404(User, pk=request.data.get("target_user"))
        try:
            change = _service_call(
                request_staff_role_change,
                target_user=target, role=request.data.get("role"),
                action=request.data.get("action"), requester=request.user,
                reason=request.data.get("reason", ""),
            )
        except (ValueError, TypeError) as exc:
            raise ValidationError({"target_user": "A valid target user is required."}) from exc
        return Response(StaffRoleChangeRequestSerializer(change).data, status=status.HTTP_201_CREATED)


class StaffRoleChangeRequestReviewView(APIView):
    permission_classes = [IsVerifiedAdmin]

    def post(self, request, request_id):
        decision = request.data.get("decision")
        if decision not in {"approve", "reject"}:
            raise ValidationError({"decision": "Choose approve or reject."})
        try:
            change = _service_call(
                review_staff_role_change,
                request_id=request_id, reviewer=request.user,
                approve=decision == "approve", note=request.data.get("note", ""),
            )
        except StaffRoleChangeRequest.DoesNotExist:
            return Response({"detail": "Staff role request not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(StaffRoleChangeRequestSerializer(change).data)


class AdminAuditLogListView(APIView):
    permission_classes = [IsVerifiedAdminOrSecurity]

    def get(self, request):
        qs = AdminAuditEvent.objects.select_related("actor").order_by("-created_at")
        action = str(request.query_params.get("action") or "").strip()
        target_type = str(request.query_params.get("target_type") or "").strip()
        if action:
            qs = qs.filter(action__icontains=action)
        if target_type:
            qs = qs.filter(target_type=target_type)
        items, meta = _paginate(request, qs, ("action", "target_type", "actor__email"))
        return Response({"results": AdminAuditEventSerializer(items, many=True).data, **meta})


class SupportTicketListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsVerifiedAdminOrSupport()]
        return [IsEmailVerified()]

    def get(self, request):
        qs = SupportTicket.objects.select_related("requester", "assigned_to").order_by("-created_at")
        state = request.query_params.get("status")
        if state:
            qs = qs.filter(status=state)
        items, meta = _paginate(request, qs, ("subject", "requester__email"))
        return Response({"results": SupportTicketSerializer(items, many=True).data, **meta})

    def post(self, request):
        serializer = SupportTicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket = serializer.save(requester=request.user)
        return Response(SupportTicketSerializer(ticket).data, status=status.HTTP_201_CREATED)


class SupportTicketDetailView(APIView):
    permission_classes = [IsVerifiedAdminOrSupport]

    @transaction.atomic
    def patch(self, request, ticket_id):
        ticket = get_object_or_404(SupportTicket.objects.select_for_update(of=("self",)), pk=ticket_id)
        allowed_status = set(SupportTicket.Status.values)
        state = request.data.get("status")
        if state not in allowed_status:
            raise ValidationError({"status": "Choose a supported ticket status."})
        note = str(request.data.get("resolution_note") or "").strip()
        assigned_to = request.data.get("assigned_to")
        if assigned_to:
            assignee = get_object_or_404(User, pk=assigned_to, is_active=True)
            if assignee.email_verified_at is None or not (
                is_platform_administrator(assignee) or user_has_staff_role(assignee, "support")
            ):
                raise ValidationError({"assigned_to": "The assignee must be active, email-verified and hold an active support or administrator role."})
            ticket.assigned_to = assignee
        if state in {SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED} and len(note) < 5:
            raise ValidationError({"resolution_note": "A resolution note of at least 5 characters is required."})
        ticket.status = state
        ticket.resolution_note = note
        ticket.resolved_at = timezone.now() if state in {SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED} else None
        ticket.save(update_fields=("status", "resolution_note", "resolved_at", "assigned_to", "updated_at"))
        record_admin_audit(actor=request.user, action="support_ticket.updated", target_type="support_ticket", target_id=str(ticket.pk), reason=note)
        return Response(SupportTicketSerializer(ticket).data)


class FeedbackListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [IsVerifiedAdminOrSupport()]
        return [IsEmailVerified()]

    def get(self, request):
        qs = FeedbackEntry.objects.select_related("user", "reviewed_by").order_by("-created_at")
        state = request.query_params.get("status")
        if state:
            qs = qs.filter(status=state)
        items, meta = _paginate(request, qs, ("topic", "message"))
        return Response({"results": FeedbackEntrySerializer(items, many=True).data, **meta})

    def post(self, request):
        serializer = FeedbackEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = serializer.save(user=request.user)
        return Response(FeedbackEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class FeedbackDetailView(APIView):
    permission_classes = [IsVerifiedAdminOrSupport]

    @transaction.atomic
    def patch(self, request, feedback_id):
        entry = get_object_or_404(FeedbackEntry.objects.select_for_update(of=("self",)), pk=feedback_id)
        state = request.data.get("status")
        if state not in FeedbackEntry.Status.values:
            raise ValidationError({"status": "Choose a supported feedback status."})
        response_note = str(request.data.get("staff_response") or "").strip()
        entry.status = state
        entry.staff_response = response_note[:1000]
        entry.reviewed_by = request.user
        entry.reviewed_at = timezone.now()
        entry.save(update_fields=("status", "staff_response", "reviewed_by", "reviewed_at"))
        record_admin_audit(actor=request.user, action="feedback.reviewed", target_type="feedback", target_id=str(entry.pk), reason=response_note)
        return Response(FeedbackEntrySerializer(entry).data)


class SecurityControlEvidenceListCreateView(APIView):
    permission_classes = [IsVerifiedAdminOrSecurity]

    def get(self, request):
        qs = SecurityControlEvidence.objects.select_related("submitted_by", "reviewed_by").order_by("-submitted_at")
        readiness = build_security_readiness()
        return Response(readiness)

    def post(self, request):
        document_key = request.data.get("document_key")
        check_key = str(request.data.get("check_key") or "").strip()
        evidence_reference = str(request.data.get("evidence_reference") or "").strip()
        note = str(request.data.get("note") or "").strip()
        valid_until = request.data.get("valid_until") or None
        if document_key not in SECURITY_CHECKS or check_key not in SECURITY_CHECKS[document_key]:
            raise ValidationError({"check_key": "The requested security control is not defined."})
        if (document_key == "threatMap" and check_key == "penetration_test") or (
            document_key == "launchChecklist" and check_key == "penetration_test_zero_open_issues"
        ):
            raise ValidationError({"check_key": "Penetration-test checks must be submitted through the independent assessment workflow."})
        if len(evidence_reference) < 4 or len(evidence_reference) > 240:
            raise ValidationError({"evidence_reference": "Provide an internal evidence reference of 4–240 characters."})
        item = SecurityControlEvidence.objects.create(
            document_key=document_key, check_key=check_key,
            evidence_reference=evidence_reference, note=note[:1000],
            submitted_by=request.user, valid_until=valid_until,
        )
        record_admin_audit(actor=request.user, action="security_control.submitted", target_type="security_evidence", target_id=str(item.pk), reason=note, metadata={"document_key": document_key, "check_key": check_key})
        return Response(SecurityControlEvidenceSerializer(item).data, status=status.HTTP_201_CREATED)


class SecurityControlEvidenceReviewView(APIView):
    permission_classes = [IsVerifiedAdminOrSecurity]

    def post(self, request, evidence_id):
        decision = request.data.get("decision")
        if decision not in {"verify", "reject"}:
            raise ValidationError({"decision": "Choose verify or reject."})
        try:
            item = _service_call(
                review_security_control,
                evidence_id=evidence_id, reviewer=request.user,
                approve=decision == "verify", note=request.data.get("note", ""),
            )
        except SecurityControlEvidence.DoesNotExist:
            return Response({"detail": "Security evidence not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(SecurityControlEvidenceSerializer(item).data)


class PenetrationTestAssessmentListCreateView(APIView):
    permission_classes = [IsVerifiedAdminOrSecurity]

    def get(self, request):
        qs = PenetrationTestAssessment.objects.select_related("submitted_by", "reviewed_by").order_by("-test_completed_at")[:100]
        return Response(_admin_list_payload(PenetrationTestAssessmentSerializer(qs, many=True).data))

    def post(self, request):
        from django.utils.dateparse import parse_datetime
        assessor = str(request.data.get("assessor") or "").strip()
        scope = str(request.data.get("scope") or "").strip()
        report_reference = str(request.data.get("report_reference") or "").strip()
        completed = request.data.get("test_completed_at")
        test_completed_at = parse_datetime(str(completed)) if completed else None
        try:
            open_findings = int(request.data.get("open_findings"))
        except (TypeError, ValueError):
            raise ValidationError({"open_findings": "A non-negative integer is required."})
        if not assessor or len(scope) < 10 or len(report_reference) < 4 or not test_completed_at or open_findings < 0:
            raise ValidationError("Provide assessor, meaningful scope, report reference, completion date and non-negative finding count.")
        item = PenetrationTestAssessment.objects.create(
            assessor=assessor[:180], scope=scope[:1000], report_reference=report_reference[:240],
            test_completed_at=test_completed_at, open_findings=open_findings, submitted_by=request.user,
        )
        record_admin_audit(actor=request.user, action="penetration_test.submitted", target_type="penetration_test", target_id=str(item.pk), reason="Penetration test report submitted for independent review.", metadata={"open_findings": open_findings})
        return Response(PenetrationTestAssessmentSerializer(item).data, status=status.HTTP_201_CREATED)


class PenetrationTestAssessmentReviewView(APIView):
    permission_classes = [IsVerifiedAdminOrSecurity]

    def post(self, request, assessment_id):
        decision = request.data.get("decision")
        if decision not in {"pass", "fail"}:
            raise ValidationError({"decision": "Choose pass or fail."})
        try:
            item = _service_call(
                review_penetration_test,
                assessment_id=assessment_id, reviewer=request.user,
                approve=decision == "pass", note=request.data.get("note", ""),
            )
        except PenetrationTestAssessment.DoesNotExist:
            return Response({"detail": "Penetration-test assessment not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PenetrationTestAssessmentSerializer(item).data)


class AdminLaunchReadinessView(APIView):
    permission_classes = [IsVerifiedAdminOrSecurity]

    def get(self, request):
        return Response(build_security_readiness())


class AdminAnalyticsView(APIView):
    permission_classes = [IsVerifiedAdminOrFinance]

    @cached_per_user
    def get(self, request):
        cutoff = timezone.now() - timedelta(days=30)
        campaign_statuses = list(Campaign.objects.values("status").annotate(total=Count("id")).order_by("status"))
        campaign_categories = list(Campaign.objects.values("category").annotate(total=Count("id")).order_by("category"))
        verified_total = DonationIntent.objects.filter(status=DonationIntent.Status.SUCCEEDED, confirmed_at__isnull=False).aggregate(total=Sum("amount"))["total"]
        return Response({
            "metrics": [
                {"key": "registered_users", "label": "Registered users", "value": User.objects.count()},
                {"key": "new_users_30d", "label": "New users (30 days)", "value": User.objects.filter(date_joined__gte=cutoff).count()},
                {"key": "campaigns", "label": "Campaigns", "value": Campaign.objects.count()},
                {"key": "verified_contributions", "label": "Verified contributions", "value": DonationIntent.objects.filter(status=DonationIntent.Status.SUCCEEDED, confirmed_at__isnull=False).count()},
                {"key": "verified_contribution_volume_npr", "label": "Verified contribution volume (NPR)", "value": str(verified_total or 0)},
                {"key": "open_support_tickets", "label": "Open support tickets", "value": SupportTicket.objects.exclude(status__in=(SupportTicket.Status.RESOLVED, SupportTicket.Status.CLOSED)).count()},
            ],
            "campaigns_by_status": campaign_statuses,
            "campaigns_by_category": campaign_categories,
            "financial_data_note": "Only server-confirmed succeeded donation intents are included; pending attempts are excluded.",
        })


class AdminOrganizationEvidenceReviewView(APIView):
    permission_classes = [IsVerifiedAdminOrReviewer]

    @transaction.atomic
    def post(self, request, organization_id, evidence_id):
        from apps.organizations.serializers import OrganizationEvidenceReviewSerializer
        organization = get_object_or_404(Organization.objects.select_for_update(of=("self",)), pk=organization_id)
        if organization.verification_status != Organization.VerificationStatus.PENDING_REVIEW:
            raise ValidationError("Organization evidence can only be reviewed while the organization is pending review.")
        serializer = OrganizationEvidenceReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        evidence = get_object_or_404(OrganizationEvidence.objects.select_for_update(of=("self",)), organization=organization, pk=evidence_id)
        if evidence.uploaded_by_id == request.user.pk:
            raise PermissionDenied("A different reviewer must review the submitted evidence.")
        if evidence.status != OrganizationEvidence.Status.PENDING:
            raise ValidationError("Only pending evidence can receive a review decision.")
        decision = serializer.validated_data["decision"]
        note = serializer.validated_data["note"]
        evidence.status = decision
        evidence.reviewed_by = request.user
        evidence.review_note = note
        evidence.reviewed_at = timezone.now()
        evidence.save(update_fields=("status", "reviewed_by", "review_note", "reviewed_at"))
        OrganizationEvidenceReviewEvent.objects.create(evidence=evidence, reviewer=request.user, decision=decision, note=note)
        if decision in (OrganizationEvidence.Status.CHANGES_REQUESTED, OrganizationEvidence.Status.REJECTED):
            organization.verification_status = Organization.VerificationStatus.CHANGES_REQUESTED if decision == OrganizationEvidence.Status.CHANGES_REQUESTED else Organization.VerificationStatus.REJECTED
            organization.save(update_fields=("verification_status", "updated_at"))
        record_admin_audit(
            actor=request.user, action=f"organization.evidence.{decision}",
            target_type="organization_evidence", target_id=str(evidence.pk), reason=note,
            metadata={"organization_id": str(organization.pk), "evidence_type": evidence.evidence_type},
        )
        return Response({"id": str(evidence.pk), "status": evidence.status, "organization_status": organization.verification_status})


class AdminOrganizationEvidenceListView(APIView):
    permission_classes = [IsVerifiedAdminOrReviewer]

    def get(self, request, organization_id):
        organization = get_object_or_404(Organization, pk=organization_id)
        if organization.verification_status != Organization.VerificationStatus.PENDING_REVIEW:
            raise ValidationError("Organization evidence is available to reviewers only while verification is pending review.")
        rows = organization.evidence_documents.select_related("uploaded_by", "reviewed_by").order_by("created_at")
        return Response({"results": [{
            "id": str(item.pk), "evidence_type": item.evidence_type,
            "original_filename": item.original_filename, "mime_type": item.mime_type,
            "file_size": item.file_size, "sha256": item.sha256,
            "status": item.status, "review_note": item.review_note,
            "uploaded_by": item.uploaded_by.display_name or item.uploaded_by.email,
            "reviewed_by": (item.reviewed_by.display_name or item.reviewed_by.email) if item.reviewed_by_id else None,
            "reviewed_by_id": str(item.reviewed_by_id) if item.reviewed_by_id else None,
            "created_at": item.created_at.isoformat(),
            "file_url": f"/api/v1/organizations/{organization.pk}/evidence/{item.pk}/file/",
        } for item in rows], "count": rows.count()})


class AdminIdentityVerificationCasesView(APIView):
    """Reviewer queue and independent finalization for creator/investor KYC cases."""
    permission_classes = [IsVerifiedAdminOrReviewer]

    def get(self, request):
        from apps.accounts.models import IdentityVerificationCase
        qs = IdentityVerificationCase.objects.select_related("user", "reviewed_by").order_by("submitted_at")
        state = request.query_params.get("status")
        applicant_type = request.query_params.get("applicant_type")
        if state:
            qs = qs.filter(status=state)
        if applicant_type:
            qs = qs.filter(applicant_type=applicant_type)
        return Response([{
            "id": str(item.pk), "user_id": str(item.user_id),
            "applicant_email": item.user.email,
            "applicant_name": item.user.display_name,
            "applicant_type": item.applicant_type, "status": item.status,
            "submitted_at": item.submitted_at, "reviewed_at": item.reviewed_at,
            "reviewed_by": item.reviewed_by.email if item.reviewed_by else None,
            "evidence_reference_present": bool(item.evidence_reference),
            "policy_version": item.policy_version,
        } for item in qs[:200]])


class AdminIdentityVerificationReviewView(APIView):
    permission_classes = [IsVerifiedAdminOrReviewer]

    @transaction.atomic
    def post(self, request, case_id):
        from apps.accounts.models import IdentityVerificationCase
        case = get_object_or_404(
            IdentityVerificationCase.objects.select_for_update(of=("self",)).select_related("user", "reviewed_by"),
            pk=case_id,
        )
        decision = str(request.data.get("decision") or "").strip().lower()
        reason = str(request.data.get("reason") or "").strip()
        if len(reason) < 5:
            raise ValidationError({"reason": "A review reason of at least 5 characters is required."})
        if decision in {"changes_requested", "rejected"}:
            if case.status != IdentityVerificationCase.Status.PENDING_REVIEW:
                raise ValidationError({"decision": "Only a newly submitted case can receive this review decision."})
            case.status = decision
            case.reviewed_by = request.user
            case.reviewed_at = timezone.now()
            case.review_reason = reason
            case.save(update_fields=("status", "reviewed_by", "reviewed_at", "review_reason", "updated_at"))
            record_admin_audit(actor=request.user, action="identity_verification.reviewed", target_type="identity_verification_case", target_id=str(case.pk), reason=reason, metadata={"applicant_type": case.applicant_type, "decision": decision})
            return Response({"id": str(case.pk), "status": case.status})
        if decision != "verified":
            raise ValidationError({"decision": "Choose verified, changes_requested or rejected."})
        if case.status == IdentityVerificationCase.Status.PENDING_REVIEW:
            if not case.evidence_reference:
                raise ValidationError({"decision": "A secure evidence-provider reference is required before review."})
            case.status = IdentityVerificationCase.Status.PENDING_FINALIZATION
            case.reviewed_by = request.user
            case.reviewed_at = timezone.now()
            case.review_reason = reason
            case.save(update_fields=("status", "reviewed_by", "reviewed_at", "review_reason", "updated_at"))
            record_admin_audit(actor=request.user, action="identity_verification.evidence_reviewed", target_type="identity_verification_case", target_id=str(case.pk), reason=reason, metadata={"applicant_type": case.applicant_type, "decision": "pending_finalization"})
            return Response({"id": str(case.pk), "status": case.status})
        if case.status != IdentityVerificationCase.Status.PENDING_FINALIZATION:
            raise ValidationError({"decision": "This case is not awaiting independent finalization."})
        if not is_platform_administrator(request.user):
            raise PermissionDenied("Only a platform administrator can finalize identity verification.")
        if case.reviewed_by_id == request.user.pk:
            raise PermissionDenied("A different administrator must finalize the case after evidence review.")
        case.status = IdentityVerificationCase.Status.VERIFIED
        case.review_reason = reason
        case.save(update_fields=("status", "review_reason", "updated_at"))
        if case.applicant_type == IdentityVerificationCase.ApplicantType.CREATOR:
            from apps.campaigns.views import publish_if_ready
            for campaign in Campaign.objects.select_for_update(of=("self",)).filter(creator=case.user, status=Campaign.Status.APPROVED):
                publish_if_ready(campaign)
        record_admin_audit(actor=request.user, action="identity_verification.finalized", target_type="identity_verification_case", target_id=str(case.pk), reason=reason, metadata={"applicant_type": case.applicant_type, "decision": "verified"})
        return Response({"id": str(case.pk), "status": case.status})
