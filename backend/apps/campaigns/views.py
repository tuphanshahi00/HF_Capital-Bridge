from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.db.models import Count, DecimalField, F, IntegerField, OuterRef, Prefetch, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce, Greatest
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import get_valid_filename
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.organizations.models import OrganizationMembership
from apps.accounts.permissions import IsEmailVerified, user_has_staff_role
from .models import (
    Campaign,
    CampaignBudgetItem,
    CampaignEvidence,
    CampaignEvidenceReviewEvent,
    CampaignFAQ,
    CampaignMedia,
    CampaignMilestone,
    CampaignRewardAddOn,
    CampaignRewardTier,
    CampaignReviewEvent,
    CampaignTeamMembership,
    CampaignUpdate,
)
from .permissions import (
    can_manage_campaign,
    can_manage_campaign_evidence,
    can_manage_campaign_team,
    can_manage_campaign_updates,
    can_review_campaign,
    can_view_campaign_draft,
)
from .throttles import CampaignEvidenceUploadThrottle, CampaignMediaUploadThrottle
from .serializers import (
    CampaignEvidenceReviewEventSerializer,
    CampaignEvidenceReviewSerializer,
    CampaignEvidenceSerializer,
    CampaignEvidenceUploadSerializer,
    CampaignMediaSerializer,
    CampaignMediaUpdateSerializer,
    CampaignMediaUploadSerializer,
    CampaignReviewEventSerializer,
    CampaignSerializer,
    CampaignStudioSerializer,
    CampaignSubmitSerializer,
    CampaignSummarySerializer,
    CampaignTeamSerializer,
    CampaignUpdateSerializer,
    ReviewAssignmentSerializer,
    ReviewDecisionSerializer,
)

PUBLIC_CAMPAIGN_STATUSES = (
    Campaign.Status.PUBLISHED,
    Campaign.Status.ACTIVE,
    Campaign.Status.COMPLETED,
    Campaign.Status.EXPIRED,
)
EDITABLE_CAMPAIGN_STATUSES = (Campaign.Status.DRAFT, Campaign.Status.CHANGES_REQUESTED)


def _notify_campaign_update_followers(campaign, update):
    """Create idempotent in-app notifications for a newly public update."""
    from apps.community.models import Notification
    from apps.community.services import notify_campaign_followers

    return notify_campaign_followers(
        campaign=campaign,
        kind=Notification.Kind.CAMPAIGN_UPDATE,
        title=f"New update: {update.title}",
        message=f"The campaign team posted an update for {campaign.title}.",
        target_path=f"/campaign/{campaign.slug}",
        event_key=f"campaign-update:{update.pk}",
    )


def _reward_tier_queryset():
    from apps.finance.models import DonationIntent

    return CampaignRewardTier.objects.annotate(
        claimed_quantity=Count(
            "donation_intents",
            filter=Q(donation_intents__status__in=(
                DonationIntent.Status.CREATED,
                DonationIntent.Status.PENDING,
                DonationIntent.Status.SUCCEEDED,
            )),
        )
    ).prefetch_related("add_ons")


def _campaign_queryset():
    """Load campaign content together with financial progress from verified records.

    Pending/failed/cancelled donations never contribute to public progress. Fully
    refunded donations remain in the gross-confirmed base and their processed
    refunds are subtracted, so the same refund is never subtracted twice after
    the donation status changes to REFUNDED.
    """
    from apps.finance.models import DonationIntent, RefundRecord

    confirmed_statuses = (DonationIntent.Status.SUCCEEDED, DonationIntent.Status.REFUNDED)
    confirmed_gross = (
        DonationIntent.objects.filter(campaign_id=OuterRef("pk"), status__in=confirmed_statuses)
        .order_by()
        .values("campaign_id")
        .annotate(total=Sum("amount"))
        .values("total")[:1]
    )
    processed_refunds = (
        RefundRecord.objects.filter(
            donation__campaign_id=OuterRef("pk"),
            status=RefundRecord.Status.PROCESSED,
        )
        .order_by()
        .values("donation__campaign_id")
        .annotate(total=Sum("amount"))
        .values("total")[:1]
    )
    supporter_totals = (
        DonationIntent.objects.filter(campaign_id=OuterRef("pk"), status=DonationIntent.Status.SUCCEEDED)
        .order_by()
        .values("campaign_id")
        .annotate(
            registered_supporters=Count(
                "supporter_id",
                filter=Q(supporter_id__isnull=False),
                distinct=True,
            ),
            unlinked_contributions=Count(
                "pk",
                filter=Q(supporter_id__isnull=True),
                distinct=True,
            ),
        )
        .annotate(total=F("registered_supporters") + F("unlinked_contributions"))
        .values("total")[:1]
    )
    money_field = DecimalField(max_digits=14, decimal_places=2)
    zero_money = Value(Decimal("0.00"), output_field=money_field)
    return Campaign.objects.select_related("creator", "organization").annotate(
        _confirmed_gross=Coalesce(Subquery(confirmed_gross, output_field=money_field), zero_money),
        _processed_refunds=Coalesce(Subquery(processed_refunds, output_field=money_field), zero_money),
        _confirmed_supporter_total=Coalesce(Subquery(supporter_totals, output_field=IntegerField()), Value(0)),
    ).prefetch_related(
        "budget_items", "milestones", "faqs",
        Prefetch("reward_tiers", queryset=_reward_tier_queryset()),
        "media_items",
    )


class PublicStatsView(APIView):
    """Public, read-only platform totals for the homepage.

    Only publicly listed NPR campaigns count. Money uses the same rule as campaign
    progress (confirmed gross minus processed refunds); supporters are summed per
    campaign, so one person backing two projects counts twice.
    """

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        from django.core.cache import cache

        cached = cache.get("public-stats")
        if cached is not None:
            return Response(cached)
        # Aggregate in PostgreSQL instead of materializing every public campaign
        # in Python. The correlated subqueries preserve the same confirmed-money,
        # refund and per-campaign supporter-count semantics as campaign cards.
        money_field = DecimalField(max_digits=14, decimal_places=2)
        zero_money = Value(Decimal("0.00"), output_field=money_field)
        totals = _campaign_queryset().filter(
            status__in=PUBLIC_CAMPAIGN_STATUSES, currency="NPR"
        ).prefetch_related(None).aggregate(
            projects=Count("pk"),
            raised=Sum(Greatest(F("_confirmed_gross") - F("_processed_refunds"), zero_money)),
            supporters=Sum("_confirmed_supporter_total"),
        )
        raised = totals["raised"] or Decimal("0.00")
        payload = {
            "projects": totals["projects"],
            "supporters": totals["supporters"] or 0,
            "raised_npr": f"{raised:.2f}",
        }
        cache.set("public-stats", payload, 60)
        return Response(payload)


def _is_locked_for_edit(campaign):
    return campaign.status in {Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW, Campaign.Status.APPROVED}


def _stays_live_on_edit(campaign):
    """Instant-publish projects stay listed while edited. Anything that can take money must be re-reviewed."""
    return (
        settings.CAMPAIGN_INSTANT_PUBLISH
        and campaign.status == Campaign.Status.PUBLISHED
        and campaign.payment_eligibility != Campaign.PaymentEligibility.ENABLED
    )


def _can_change_media(campaign):
    return campaign.status in EDITABLE_CAMPAIGN_STATUSES or _stays_live_on_edit(campaign)


def publish_campaign(campaign):
    """List a project publicly without claiming that anything about it has been verified."""
    now = timezone.now()
    campaign.status = Campaign.Status.PUBLISHED
    campaign.submitted_at = campaign.submitted_at or now
    campaign.published_at = now
    campaign.payment_eligibility = Campaign.PaymentEligibility.DISABLED
    campaign.save(update_fields=["status", "submitted_at", "published_at", "payment_eligibility", "updated_at"])
    campaign.media_items.update(is_public=True)
    campaign.faqs.update(is_public=True)


def _creator_kyc_ok(campaign):
    if not settings.CAMPAIGN_REQUIRE_CREATOR_KYC:
        return True
    from apps.accounts.models import IdentityVerificationCase
    return IdentityVerificationCase.objects.filter(
        user=campaign.creator,
        applicant_type=IdentityVerificationCase.ApplicantType.CREATOR,
        status=IdentityVerificationCase.Status.VERIFIED,
    ).exists()


def publish_if_ready(campaign):
    """Publish an admin-approved project as soon as nothing else is blocking it."""
    if (campaign.status == Campaign.Status.APPROVED and _creator_kyc_ok(campaign)
            and campaign.media_items.filter(kind=CampaignMedia.Kind.COVER).exists()):
        publish_campaign(campaign)


def _notify_review_decision(campaign, event):
    from apps.community.models import Notification
    from apps.community.services import notify_user

    if campaign.status == Campaign.Status.PUBLISHED:
        title, message = "Your project is live", f"{campaign.title} was approved and published."
    elif campaign.status == Campaign.Status.APPROVED:
        title, message = "Your project was approved", f"{campaign.title} is approved and waiting to be published."
    else:
        title = "Changes requested" if campaign.status == Campaign.Status.CHANGES_REQUESTED else "Your project was not approved"
        message = f"{campaign.title}: {campaign.review_note}"
    notify_user(recipient=campaign.creator, kind=Notification.Kind.SYSTEM, title=title, message=message[:500],
                target_path=f"/creator/projects/{campaign.slug}", dedupe_key=f"campaign-review:{event.pk}")


def _reset_public_campaign_for_review(campaign):
    if _stays_live_on_edit(campaign):
        if campaign.campaign_verification_status == Campaign.VerificationStatus.VERIFIED:
            campaign.campaign_verification_status = Campaign.VerificationStatus.NOT_STARTED
            campaign.save(update_fields=["campaign_verification_status", "updated_at"])
        return
    if campaign.status in {Campaign.Status.PUBLISHED, Campaign.Status.ACTIVE}:
        campaign.status = Campaign.Status.DRAFT
        campaign.payment_eligibility = Campaign.PaymentEligibility.DISABLED
        campaign.published_at = None
        campaign.media_items.update(is_public=False)
        campaign.faqs.update(is_public=False)
        campaign.updates.update(is_public=False)


class CampaignListCreateView(generics.ListCreateAPIView):
    serializer_class = CampaignSerializer

    def get_serializer_class(self):
        # Public reads remain on the read-only serializer. Campaign creation uses
        # the same writable nested schema as Creator Studio so milestones (and
        # other wizard sections) can be saved in the initial POST when supplied.
        if self.request.method == "POST":
            return CampaignStudioSerializer
        return CampaignSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEmailVerified()]

    def get_queryset(self):
        qs = _campaign_queryset().filter(status__in=PUBLIC_CAMPAIGN_STATUSES)
        params = self.request.query_params
        if params.get("q"):
            qs = qs.filter(
                Q(title__icontains=params["q"])
                | Q(short_description__icontains=params["q"])
                | Q(beneficiary_name__icontains=params["q"])
            )
        for key in ("category", "country", "campaign_model"):
            if params.get(key):
                qs = qs.filter(**{key: params[key]})
        ordering = params.get("sort", "newest")
        if ordering == "ending_soon":
            qs = qs.order_by("deadline", "-created_at")
        elif ordering == "goal":
            qs = qs.order_by("-goal_amount")
        else:
            qs = qs.order_by("-published_at", "-created_at")
        return qs

    def perform_create(self, serializer):
        if not self.request.user.email_verified_at:
            raise PermissionDenied("Verify your email before creating a campaign.")
        serializer.save(creator=self.request.user)


class MyCampaignsView(generics.ListAPIView):
    serializer_class = CampaignSummarySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return _campaign_queryset().prefetch_related(None).prefetch_related("media_items").filter(
            Q(creator=self.request.user)
            | Q(team_memberships__user=self.request.user, team_memberships__active=True)
            | Q(
                organization__memberships__user=self.request.user,
                organization__memberships__status=OrganizationMembership.Status.ACTIVE,
                organization__memberships__role__in=(
                    OrganizationMembership.Role.OWNER,
                    OrganizationMembership.Role.ADMIN,
                    OrganizationMembership.Role.EDITOR,
                ),
            )
        ).distinct().order_by("-updated_at")


class CampaignDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = CampaignSerializer
    lookup_field = "slug"

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEmailVerified()]

    def get_queryset(self):
        qs = _campaign_queryset()
        if self.request.method == "GET":
            return qs.filter(status__in=PUBLIC_CAMPAIGN_STATUSES)
        return qs

    def retrieve(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.status not in PUBLIC_CAMPAIGN_STATUSES:
            raise PermissionDenied("This campaign is not publicly available.")
        return Response(self.get_serializer(obj).data)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            obj = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=self.kwargs["slug"])
            if not can_manage_campaign(request.user, obj):
                raise PermissionDenied()
            if _is_locked_for_edit(obj):
                raise ValidationError("Campaign editing is locked during review. Wait for a review decision.")
            _reset_public_campaign_for_review(obj)
            serializer = self.get_serializer(obj, data=request.data, partial=kwargs.pop("partial", False))
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
            return Response(serializer.data)


class CampaignStudioView(APIView):
    """Authenticated, creator-facing persistence endpoint for the complete creator wizard."""
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get_campaign(self, slug, *, lock=False):
        queryset = Campaign.objects.select_related("creator", "organization").prefetch_related(
            "budget_items", "milestones", "faqs",
            Prefetch("reward_tiers", queryset=_reward_tier_queryset()),
            "media_items",
        )
        if lock:
            queryset = queryset.select_for_update(of=("self",))
        campaign = get_object_or_404(queryset, slug=slug)
        if not can_view_campaign_draft(self.request.user, campaign):
            raise PermissionDenied()
        return campaign

    def get(self, request, slug):
        campaign = self.get_campaign(slug)
        return Response(self._payload(campaign, request))

    def _payload(self, campaign, request):
        data = CampaignStudioSerializer(campaign, context={"request": request}).data
        return {**data, "instant_publish": settings.CAMPAIGN_INSTANT_PUBLISH, "review_note": campaign.review_note}

    def patch(self, request, slug):
        with transaction.atomic():
            campaign = self.get_campaign(slug, lock=True)
            if not can_manage_campaign(request.user, campaign):
                raise PermissionDenied("You do not have permission to edit core campaign details.")
            if _is_locked_for_edit(campaign):
                raise ValidationError("Campaign editing is locked while it is submitted, under review or approved.")
            _reset_public_campaign_for_review(campaign)
            serializer = CampaignStudioSerializer(
                campaign,
                data=request.data,
                partial=True,
                context={"request": request},
            )
            serializer.is_valid(raise_exception=True)
            updated = serializer.save()
            if _stays_live_on_edit(updated):
                updated.faqs.update(is_public=True)
            updated.refresh_from_db()
        return Response(self._payload(updated, request))


class CampaignSubmitView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request, slug):
        serializer = CampaignSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            campaign = get_object_or_404(_campaign_queryset().select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign(request.user, campaign):
                raise PermissionDenied()
            if campaign.status not in EDITABLE_CAMPAIGN_STATUSES:
                raise ValidationError("Only draft or changes-requested campaigns can be submitted.")

            if settings.CAMPAIGN_INSTANT_PUBLISH:
                missing = {
                    field: "This field is required before publishing."
                    for field in ("title", "short_description", "story", "category", "beneficiary_name")
                    if not str(getattr(campaign, field) or "").strip()
                }
                if campaign.goal_amount <= 0:
                    missing["goal_amount"] = "A positive funding goal is required."
                if missing:
                    raise ValidationError({"submission_requirements": missing})
                publish_campaign(campaign)
                return Response(CampaignSerializer(campaign, context={"request": request}).data)

            missing = {}
            required_text = {
                "title": campaign.title,
                "short_description": campaign.short_description,
                "story": campaign.story,
                "category": campaign.category,
                "beneficiary_name": campaign.beneficiary_name,
                "beneficiary_relationship": campaign.beneficiary_relationship,
            }
            for field, value in required_text.items():
                if not str(value or "").strip():
                    missing[field] = "This field is required before submission."
            if campaign.goal_amount <= 0:
                missing["goal_amount"] = "A positive funding goal is required."
            if not campaign.beneficiary_consent or not campaign.beneficiary_consent_confirmed_at:
                missing["beneficiary_consent"] = "Confirm permission to share beneficiary information."
            if not campaign.media_items.filter(kind=CampaignMedia.Kind.COVER).exists():
                missing["cover_image"] = "Upload a campaign cover image before submission."
            budget_items = list(campaign.budget_items.all())
            if not budget_items:
                missing["budget_items"] = "Add at least one budget item."
            elif sum((row.amount for row in budget_items), start=Decimal("0.00")) > campaign.goal_amount:
                missing["budget_items"] = "The budget breakdown cannot exceed the campaign goal."
            if not campaign.milestones.exists():
                missing["milestones"] = "Add at least one campaign milestone."
            if campaign.campaign_model == Campaign.Model.REWARD and not campaign.reward_tiers.filter(is_active=True).exists():
                missing["reward_tiers"] = "Reward-based campaigns need at least one active reward tier."
            if not campaign.evidence_documents.filter(
                evidence_type__in=[CampaignEvidence.EvidenceType.BENEFICIARY_AUTHORITY, CampaignEvidence.EvidenceType.BENEFICIARY_CONSENT],
                status__in=[CampaignEvidence.Status.PENDING, CampaignEvidence.Status.VERIFIED],
            ).exists():
                missing["beneficiary_evidence"] = "Upload valid private beneficiary authority or consent evidence."
            if missing:
                raise ValidationError({"submission_requirements": missing})

            campaign.status = Campaign.Status.SUBMITTED
            campaign.submitted_at = timezone.now()
            campaign.save(update_fields=["status", "submitted_at", "updated_at"])
        return Response(CampaignSerializer(campaign, context={"request": request}).data, status=status.HTTP_200_OK)


class CampaignMediaView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    throttle_classes = [CampaignMediaUploadThrottle]
    parser_classes = [MultiPartParser, FormParser]

    def get_campaign(self, slug, *, lock=False):
        queryset = Campaign.objects.select_related("creator", "organization")
        if lock:
            queryset = queryset.select_for_update(of=("self",))
        campaign = get_object_or_404(queryset, slug=slug)
        if not can_manage_campaign(self.request.user, campaign):
            raise PermissionDenied()
        return campaign

    def get(self, request, slug):
        campaign = self.get_campaign(slug)
        media = campaign.media_items.all()
        return Response(CampaignMediaSerializer(media, many=True, context={"request": request}).data)

    def post(self, request, slug):
        # Authorize before parsing, hashing or reading a potentially large upload.
        authorized_campaign = self.get_campaign(slug)
        if not _can_change_media(authorized_campaign):
            raise ValidationError("Media can only be uploaded while the campaign is an editable draft.")
        serializer = CampaignMediaUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            campaign = self.get_campaign(slug, lock=True)
            if not _can_change_media(campaign):
                raise ValidationError("Media can only be uploaded while the campaign is an editable draft.")
            data = serializer.validated_data
            client_upload_id = data.get("client_upload_id")
            if client_upload_id:
                existing = campaign.media_items.filter(client_upload_id=client_upload_id).first()
                if existing:
                    if existing.sha256 != data["sha256"] or existing.kind != data["kind"]:
                        raise ValidationError({"client_upload_id": "This upload ID was already used for different file contents or a different media kind."})
                    return Response(CampaignMediaSerializer(existing, context={"request": request}).data, status=status.HTTP_200_OK)
            kind = data["kind"]
            if kind == CampaignMedia.Kind.COVER:
                if campaign.media_items.filter(kind=kind).count() >= 1:
                    raise ValidationError({"kind": "A cover image already exists. Delete it before uploading a replacement."})
            elif kind == CampaignMedia.Kind.VIDEO:
                if campaign.media_items.filter(kind=kind).count() >= 1:
                    raise ValidationError({"kind": "Only one campaign video is allowed."})
            elif campaign.media_items.filter(kind=kind).count() >= 8:
                raise ValidationError({"kind": "A campaign can contain at most eight gallery images."})
            upload = data["file"]
            media = CampaignMedia.objects.create(
                campaign=campaign,
                kind=kind,
                file=upload,
                original_filename=data["original_filename"],
                mime_type=data["mime_type"],
                file_size=data["file_size"],
                sha256=data["sha256"],
                alt_text=data.get("alt_text", ""),
                sort_order=data.get("sort_order", 0),
                client_upload_id=client_upload_id,
                is_public=_stays_live_on_edit(campaign),
                uploaded_by=request.user,
            )
        return Response(CampaignMediaSerializer(media, context={"request": request}).data, status=status.HTTP_201_CREATED)


class CampaignMediaDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def patch(self, request, slug, media_id):
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign(request.user, campaign):
                raise PermissionDenied()
            if not _can_change_media(campaign):
                raise ValidationError("Campaign media cannot be changed while the campaign is awaiting review or locked.")
            media = get_object_or_404(CampaignMedia, campaign=campaign, pk=media_id)
            serializer = CampaignMediaUpdateSerializer(media, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            media = serializer.save()
        return Response(CampaignMediaSerializer(media, context={"request": request}).data)

    def delete(self, request, slug, media_id):
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign(request.user, campaign):
                raise PermissionDenied()
            if not _can_change_media(campaign):
                raise ValidationError("Campaign media cannot be changed while the campaign is awaiting review or locked.")
            media = get_object_or_404(CampaignMedia, campaign=campaign, pk=media_id)
            stored_file = media.file
            media.delete()
            # Delete the physical file only after the database transaction commits.
            # If the DB transaction rolls back, the media row still references it.
            transaction.on_commit(lambda: stored_file.delete(save=False))
        return Response(status=status.HTTP_204_NO_CONTENT)


class CampaignMediaFileView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, slug, media_id):
        campaign = get_object_or_404(Campaign, slug=slug)
        media = get_object_or_404(CampaignMedia, campaign=campaign, pk=media_id)
        is_public = campaign.status in PUBLIC_CAMPAIGN_STATUSES and media.is_public
        can_manage = request.user.is_authenticated and (
            can_view_campaign_draft(request.user, campaign) or can_review_campaign(request.user, campaign)
        )
        if not (is_public or can_manage):
            raise PermissionDenied("This campaign media file is not publicly available.")
        if not media.file or not media.file.storage.exists(media.file.name):
            raise ValidationError("The media file is unavailable.")
        response = FileResponse(media.file.open("rb"), content_type=media.mime_type)
        safe_name = get_valid_filename(Path(media.original_filename).name) or "campaign-media"
        response["Content-Disposition"] = f'inline; filename="{safe_name}"'
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "public, max-age=300" if is_public else "private, no-store"
        return response


class CampaignEvidenceView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    throttle_classes = [CampaignEvidenceUploadThrottle]
    parser_classes = [MultiPartParser, FormParser]

    def get_campaign(self, slug, *, lock=False, allow_reviewer=False):
        queryset = Campaign.objects.select_related("creator", "organization")
        if lock:
            queryset = queryset.select_for_update(of=("self",))
        campaign = get_object_or_404(queryset, slug=slug)
        allowed = can_manage_campaign_evidence(self.request.user, campaign)
        if allow_reviewer and campaign.status in {Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW}:
            allowed = allowed or can_review_campaign(self.request.user, campaign)
        if not allowed:
            raise PermissionDenied("Private beneficiary evidence is limited to campaign principals and assigned reviewers.")
        return campaign

    def get(self, request, slug):
        campaign = self.get_campaign(slug, allow_reviewer=True)
        return Response(CampaignEvidenceSerializer(campaign.evidence_documents.all(), many=True).data)

    def post(self, request, slug):
        # Authorize before reading and hashing private evidence uploads.
        authorized_campaign = self.get_campaign(slug)
        if authorized_campaign.status not in EDITABLE_CAMPAIGN_STATUSES:
            raise ValidationError("Beneficiary evidence can only be added while the campaign is an editable draft.")
        serializer = CampaignEvidenceUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            campaign = self.get_campaign(slug, lock=True)
            if campaign.status not in EDITABLE_CAMPAIGN_STATUSES:
                raise ValidationError("Beneficiary evidence can only be added while the campaign is an editable draft.")
            data = serializer.validated_data
            client_upload_id = data.get("client_upload_id")
            if client_upload_id:
                existing = campaign.evidence_documents.filter(client_upload_id=client_upload_id).first()
                if existing:
                    if existing.sha256 != data["sha256"] or existing.evidence_type != data["evidence_type"]:
                        raise ValidationError({"client_upload_id": "This evidence upload ID was already used for different file contents or an evidence type."})
                    return Response(CampaignEvidenceSerializer(existing).data, status=status.HTTP_200_OK)
            if campaign.evidence_documents.count() >= 5:
                raise ValidationError("A campaign can contain at most five supporting documents.")
            evidence = CampaignEvidence.objects.create(
                campaign=campaign,
                evidence_type=data["evidence_type"],
                file=data["file"],
                original_filename=data["original_filename"],
                mime_type=data["mime_type"],
                file_size=data["file_size"],
                sha256=data["sha256"],
                client_upload_id=client_upload_id,
                uploaded_by=request.user,
            )
        return Response(CampaignEvidenceSerializer(evidence).data, status=status.HTTP_201_CREATED)


class CampaignEvidenceReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request, slug, evidence_id):
        serializer = CampaignEvidenceReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_review_campaign(request.user, campaign):
                raise PermissionDenied("Only an assigned verification reviewer or administrator can review beneficiary evidence.")
            if campaign.status not in {Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW}:
                raise ValidationError("Evidence can only be reviewed while the campaign is in the review queue.")
            evidence = get_object_or_404(CampaignEvidence.objects.select_for_update(of=("self",)), campaign=campaign, pk=evidence_id)
            if evidence.status != CampaignEvidence.Status.PENDING:
                raise ValidationError("Only pending beneficiary evidence can receive a review decision.")
            decision = serializer.validated_data["decision"]
            note = serializer.validated_data["note"]
            evidence.status = decision
            evidence.review_note = note
            evidence.reviewed_by = request.user
            evidence.save(update_fields=["status", "review_note", "reviewed_by"])
            CampaignEvidenceReviewEvent.objects.create(
                evidence=evidence, reviewer=request.user, decision=decision, note=note
            )
            verified_beneficiary_evidence = campaign.evidence_documents.filter(
                evidence_type__in=[CampaignEvidence.EvidenceType.BENEFICIARY_AUTHORITY, CampaignEvidence.EvidenceType.BENEFICIARY_CONSENT],
                status=CampaignEvidence.Status.VERIFIED,
            ).exists()
            if verified_beneficiary_evidence and campaign.beneficiary_consent_confirmed_at:
                campaign.beneficiary_verification_status = Campaign.VerificationStatus.VERIFIED
            elif not verified_beneficiary_evidence and decision == CampaignEvidence.Status.CHANGES_REQUESTED:
                campaign.beneficiary_verification_status = Campaign.VerificationStatus.CHANGES_REQUESTED
            elif not verified_beneficiary_evidence and decision == CampaignEvidence.Status.REJECTED:
                campaign.beneficiary_verification_status = Campaign.VerificationStatus.REJECTED
            campaign.save(update_fields=["beneficiary_verification_status", "updated_at"])
        return Response(CampaignEvidenceSerializer(evidence).data)


class CampaignEvidenceReviewHistoryView(generics.ListAPIView):
    serializer_class = CampaignEvidenceReviewEventSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get_queryset(self):
        campaign = get_object_or_404(Campaign, slug=self.kwargs["slug"])
        can_view_history = can_manage_campaign_evidence(self.request.user, campaign) or (
            campaign.status in {Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW}
            and can_review_campaign(self.request.user, campaign)
        )
        if not can_view_history:
            raise PermissionDenied()
        evidence = get_object_or_404(CampaignEvidence, campaign=campaign, pk=self.kwargs["evidence_id"])
        return evidence.review_events.select_related("reviewer").order_by("-created_at")


class CampaignEvidenceFileView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request, slug, evidence_id):
        campaign = get_object_or_404(Campaign, slug=slug)
        evidence = get_object_or_404(CampaignEvidence, campaign=campaign, pk=evidence_id)
        reviewer_access = campaign.status in {Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW} and can_review_campaign(request.user, campaign)
        allowed = can_manage_campaign_evidence(request.user, campaign) or reviewer_access
        if not allowed:
            raise PermissionDenied("You are not allowed to access private campaign evidence.")
        if not evidence.file or not evidence.file.storage.exists(evidence.file.name):
            raise ValidationError("The evidence document is unavailable.")
        response = FileResponse(evidence.file.open("rb"), content_type="application/octet-stream", as_attachment=True)
        safe_name = get_valid_filename(Path(evidence.original_filename).name) or "campaign-evidence"
        response["Content-Disposition"] = f'attachment; filename="{safe_name}"'
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        return response


class CampaignReviewQueueView(generics.ListAPIView):
    serializer_class = CampaignSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get_queryset(self):
        user = self.request.user
        is_admin = bool(user.is_superuser or user_has_staff_role(user, "administrator"))
        if not (is_admin or user_has_staff_role(user, "verification_reviewer")):
            raise PermissionDenied()
        queue = _campaign_queryset().filter(status__in=[Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW])
        if not is_admin:
            latest_assignment = CampaignReviewEvent.objects.filter(
                campaign=OuterRef("pk"), decision=CampaignReviewEvent.Decision.ASSIGNED
            ).order_by("-created_at", "-id").values("reviewer_id")[:1]
            queue = queue.annotate(current_reviewer_id=Subquery(latest_assignment)).filter(
                Q(current_reviewer_id__isnull=True) | Q(current_reviewer_id=user.id)
            )
        return queue.order_by("submitted_at")


class CampaignReviewAssignmentView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request, slug):
        if not (request.user.is_superuser or user_has_staff_role(request.user, "administrator")):
            raise PermissionDenied("Only platform administrators can assign verification cases.")
        serializer = ReviewAssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reviewer = get_object_or_404(User, pk=serializer.validated_data["reviewer_id"], is_active=True)
        if not user_has_staff_role(reviewer, "verification_reviewer"):
            raise ValidationError({"reviewer_id": "Selected user does not have an active verification reviewer role."})
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if campaign.status not in {Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW}:
                raise ValidationError("Only campaigns awaiting review can be assigned.")
            CampaignReviewEvent.objects.create(
                campaign=campaign,
                reviewer=reviewer,
                decision=CampaignReviewEvent.Decision.ASSIGNED,
                note=serializer.validated_data.get("note", "").strip(),
            )
            if campaign.status == Campaign.Status.SUBMITTED:
                campaign.status = Campaign.Status.UNDER_REVIEW
                campaign.save(update_fields=["status", "updated_at"])
        return Response({"campaign": campaign.slug, "assigned_reviewer_id": str(reviewer.pk), "status": campaign.status}, status=status.HTTP_200_OK)


class CampaignReviewHistoryView(generics.ListAPIView):
    serializer_class = CampaignReviewEventSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get_queryset(self):
        campaign = get_object_or_404(Campaign, slug=self.kwargs["slug"])
        if not can_review_campaign(self.request.user, campaign):
            raise PermissionDenied()
        return campaign.review_events.select_related("reviewer").order_by("-created_at")


class CampaignReviewDecisionView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request, slug):
        serializer = ReviewDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_review_campaign(request.user, campaign):
                raise PermissionDenied("You are not assigned to review this campaign.")
            if campaign.status not in {Campaign.Status.SUBMITTED, Campaign.Status.UNDER_REVIEW}:
                raise ValidationError("Campaign is not awaiting review.")
            decision = serializer.validated_data["decision"]
            if decision == "approved" and campaign.beneficiary_verification_status != Campaign.VerificationStatus.VERIFIED:
                raise ValidationError({"beneficiary_verification": "Verify the beneficiary evidence before approving this campaign."})
            campaign.reviewed_by = request.user
            campaign.reviewed_at = timezone.now()
            campaign.review_note = serializer.validated_data.get("note", "")
            if decision == "approved":
                campaign.status = Campaign.Status.APPROVED
                campaign.campaign_verification_status = Campaign.VerificationStatus.VERIFIED
            elif decision == "rejected":
                campaign.status = Campaign.Status.REJECTED
                campaign.campaign_verification_status = Campaign.VerificationStatus.REJECTED
            else:
                campaign.status = Campaign.Status.CHANGES_REQUESTED
                campaign.campaign_verification_status = Campaign.VerificationStatus.CHANGES_REQUESTED
            campaign.save()
            event = CampaignReviewEvent.objects.create(campaign=campaign, reviewer=request.user, decision=decision, note=campaign.review_note)
            publish_if_ready(campaign)
            _notify_review_decision(campaign, event)
        return Response(CampaignSerializer(campaign, context={"request": request}).data)


class CampaignPublishView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request, slug):
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign(request.user, campaign):
                raise PermissionDenied()
            if campaign.status != Campaign.Status.APPROVED:
                raise ValidationError("Only an approved campaign can be published.")
            if not _creator_kyc_ok(campaign):
                raise ValidationError({
                    "creator_verification": "Creator identity verification must be finalized before this project can be published."
                })
            if not campaign.media_items.filter(kind=CampaignMedia.Kind.COVER).exists():
                raise ValidationError("A campaign cover image is required before publication.")
            campaign.status = Campaign.Status.PUBLISHED
            campaign.published_at = timezone.now()
            campaign.payment_eligibility = Campaign.PaymentEligibility.DISABLED
            campaign.save(update_fields=["status", "published_at", "payment_eligibility", "updated_at"])
            campaign.media_items.update(is_public=True)
            campaign.faqs.update(is_public=True)
        return Response(CampaignSerializer(campaign, context={"request": request}).data)


class CampaignTeamView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request, slug):
        campaign = get_object_or_404(Campaign, slug=slug)
        if not (can_manage_campaign_team(request.user, campaign) or can_manage_campaign(request.user, campaign)):
            raise PermissionDenied()
        return Response(CampaignTeamSerializer(campaign.team_memberships.filter(active=True), many=True).data)

    def post(self, request, slug):
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign_team(request.user, campaign):
                raise PermissionDenied("Only the creator or an organization manager can manage campaign team access.")
            # Authorize before resolving an email so this endpoint cannot be used
            # by unrelated verified accounts to enumerate registered users.
            serializer = CampaignTeamSerializer(data=request.data, context={"request": request})
            serializer.is_valid(raise_exception=True)
            user = serializer.validated_data["user"]
            membership, created = CampaignTeamMembership.objects.update_or_create(
                campaign=campaign,
                user=user,
                defaults={"role": serializer.validated_data["role"], "active": True, "invited_by": request.user},
            )
        return Response(CampaignTeamSerializer(membership).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class CampaignTeamMemberDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def patch(self, request, slug, membership_id):
        role = request.data.get("role")
        valid_roles = {value for value, _label in CampaignTeamMembership.Role.choices}
        if role not in valid_roles:
            raise ValidationError({"role": "Choose a valid campaign team role."})
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign_team(request.user, campaign):
                raise PermissionDenied()
            membership = get_object_or_404(CampaignTeamMembership.objects.select_for_update(of=("self",)), campaign=campaign, pk=membership_id)
            membership.role = role
            membership.save(update_fields=["role"])
        return Response(CampaignTeamSerializer(membership).data)

    def delete(self, request, slug, membership_id):
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign_team(request.user, campaign):
                raise PermissionDenied()
            membership = get_object_or_404(CampaignTeamMembership.objects.select_for_update(of=("self",)), campaign=campaign, pk=membership_id)
            if membership.active:
                membership.active = False
                membership.save(update_fields=["active"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class CampaignUpdatesView(generics.ListCreateAPIView):
    serializer_class = CampaignUpdateSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEmailVerified()]

    def get_queryset(self):
        campaign = get_object_or_404(Campaign, slug=self.kwargs["slug"])
        qs = campaign.updates.select_related("author")
        # The Creator Studio uses this endpoint to manage private drafts too.
        # Keep that manager-only view separate from the public listing below;
        # authenticated non-managers must follow the same visibility rules as
        # anonymous visitors.
        if self.request.user.is_authenticated and can_manage_campaign_updates(self.request.user, campaign):
            return qs
        return qs.filter(is_public=True, campaign__status__in=PUBLIC_CAMPAIGN_STATUSES)

    def perform_create(self, serializer):
        # Serialize publication against campaign status changes. A campaign that
        # is being returned to review must not race with a public update create.
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=self.kwargs["slug"])
            if not can_manage_campaign_updates(self.request.user, campaign):
                raise PermissionDenied("You do not have permission to publish campaign updates.")
            publish_publicly = bool(serializer.validated_data.pop("publish_publicly", False))
            if publish_publicly and campaign.status not in PUBLIC_CAMPAIGN_STATUSES:
                raise ValidationError({"publish_publicly": "An update can only be published after the campaign is public."})
            update = serializer.save(
                campaign=campaign,
                author=self.request.user,
                is_public=publish_publicly,
            )
            if update.is_public:
                _notify_campaign_update_followers(campaign, update)


class CampaignUpdateDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def patch(self, request, slug, update_id):
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign_updates(request.user, campaign):
                raise PermissionDenied("You cannot edit updates for this campaign.")
            update = get_object_or_404(CampaignUpdate.objects.select_for_update(of=("self",)), campaign=campaign, pk=update_id)
            serializer = CampaignUpdateSerializer(update, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            validated = serializer.validated_data
            publish_requested = validated.pop("publish_publicly", None)
            was_public = update.is_public
            if publish_requested is True and campaign.status not in PUBLIC_CAMPAIGN_STATUSES:
                raise ValidationError({"publish_publicly": "An update can only be published after the campaign is public."})
            save_kwargs = {}
            if publish_requested is not None:
                save_kwargs["is_public"] = publish_requested
            update = serializer.save(**save_kwargs)
            if update.is_public and not was_public:
                _notify_campaign_update_followers(campaign, update)
        return Response(CampaignUpdateSerializer(update).data)

    def delete(self, request, slug, update_id):
        with transaction.atomic():
            campaign = get_object_or_404(Campaign.objects.select_for_update(of=("self",)), slug=slug)
            if not can_manage_campaign_updates(request.user, campaign):
                raise PermissionDenied("You cannot delete updates for this campaign.")
            update = get_object_or_404(CampaignUpdate.objects.select_for_update(of=("self",)), campaign=campaign, pk=update_id)
            # Preserve the announcement record for audit/history; unpublish instead of hard-delete.
            update.is_public = False
            update.save(update_fields=["is_public", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyCampaignUpdatesView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        from apps.organizations.models import OrganizationMembership
        from django.db.models import Q
        qs = CampaignUpdate.objects.select_related("campaign", "author").filter(
            Q(campaign__creator=request.user)
            | Q(campaign__organization__memberships__user=request.user,
                campaign__organization__memberships__status=OrganizationMembership.Status.ACTIVE,
                campaign__organization__memberships__role__in=(OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN, OrganizationMembership.Role.EDITOR))
            | Q(campaign__team_memberships__user=request.user, campaign__team_memberships__active=True,
                campaign__team_memberships__role__in=(CampaignTeamMembership.Role.STORY_MANAGER, CampaignTeamMembership.Role.UPDATES_MANAGER, CampaignTeamMembership.Role.EDITOR))
        ).distinct().order_by("-created_at")[:200]
        rows = []
        for item in qs:
            row = CampaignUpdateSerializer(item).data
            row.update({"campaign_title": item.campaign.title, "campaign_slug": item.campaign.slug})
            rows.append(row)
        return Response({"results": rows})
