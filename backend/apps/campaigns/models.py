import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone


def campaign_media_upload_path(instance, filename):
    """Store media under an opaque path; public access is always via the API view."""
    extension = Path(filename or "").suffix.lower()
    allowed = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".webm", ".mov"}
    if extension not in allowed:
        extension = ".bin"
    return f"campaigns/{instance.campaign_id}/media/{instance.kind}/{uuid.uuid4().hex}{extension}"


def campaign_evidence_upload_path(instance, filename):
    """Private evidence path. Never expose this path as a public media URL."""
    extension = Path(filename or "").suffix.lower()
    allowed = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
    if extension not in allowed:
        extension = ".bin"
    return f"private/campaign-evidence/{instance.campaign_id}/{uuid.uuid4().hex}{extension}"


class Campaign(models.Model):
    class Model(models.TextChoices):
        DONATION = "donation", "Donation"
        REWARD = "reward", "Reward"
        LENDING = "lending", "Lending (disabled pending legal review)"
        EQUITY = "equity", "Equity / investment (disabled pending legal review)"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        CHANGES_REQUESTED = "changes_requested", "Changes requested"
        REJECTED = "rejected", "Rejected"
        APPROVED = "approved", "Approved"
        PUBLISHED = "published", "Published"
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        COMPLETED = "completed", "Completed"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"

    class VerificationStatus(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        PENDING = "pending", "Pending review"
        VERIFIED = "verified", "Verified"
        CHANGES_REQUESTED = "changes_requested", "Changes requested"
        REJECTED = "rejected", "Rejected"

    class PaymentEligibility(models.TextChoices):
        DISABLED = "disabled", "Disabled"
        PENDING = "pending", "Pending provider/legal checks"
        ENABLED = "enabled", "Enabled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaigns_created")
    organization = models.ForeignKey("organizations.Organization", on_delete=models.PROTECT, null=True, blank=True, related_name="campaigns")
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=210, unique=True)
    short_description = models.CharField(max_length=300)
    story = models.TextField(max_length=30000)
    campaign_model = models.CharField(max_length=16, choices=Model.choices, default=Model.DONATION)
    category = models.CharField(max_length=60)
    country = models.CharField(max_length=2, default="NP")
    location = models.CharField(max_length=180, blank=True)
    beneficiary_name = models.CharField(max_length=180)
    beneficiary_relationship = models.CharField(max_length=120, blank=True)
    beneficiary_consent = models.BooleanField(default=False)
    beneficiary_consent_confirmed_at = models.DateTimeField(null=True, blank=True)
    goal_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="NPR")
    deadline = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    identity_verification_status = models.CharField(max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.NOT_STARTED)
    beneficiary_verification_status = models.CharField(max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.NOT_STARTED)
    campaign_verification_status = models.CharField(max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.NOT_STARTED)
    payment_eligibility = models.CharField(max_length=16, choices=PaymentEligibility.choices, default=PaymentEligibility.DISABLED)
    featured = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="campaigns_reviewed")
    review_note = models.TextField(blank=True, max_length=3000)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "campaigns_campaign"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("status", "created_at"), name="camp_status_created_idx"),
            models.Index(fields=("category", "status"), name="camp_category_status_idx"),
            models.Index(fields=("country", "status"), name="camp_country_status_idx"),
        ]

    def __str__(self):
        return self.title


class CampaignBudgetItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="budget_items")
    label = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    details = models.CharField(max_length=500, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_budget_item"
        ordering = ("sort_order", "created_at")
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="camp_budget_amount_positive")]


class CampaignMilestone(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=180)
    due_date = models.DateField(null=True, blank=True)
    description = models.TextField(max_length=2000)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_milestone"
        ordering = ("sort_order", "created_at")


class CampaignFAQ(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="faqs")
    question = models.CharField(max_length=240)
    answer = models.TextField(max_length=3000)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_faq"
        ordering = ("sort_order", "created_at")


class CampaignRewardTier(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="reward_tiers")
    title = models.CharField(max_length=180)
    description = models.TextField(max_length=2000, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    quantity_limit = models.PositiveIntegerField(null=True, blank=True)
    estimated_delivery = models.CharField(max_length=7, blank=True, help_text="Expected delivery month in YYYY-MM format.")
    requires_shipping = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_reward_tier"
        ordering = ("sort_order", "created_at")
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="camp_reward_amount_positive")]


class CampaignRewardAddOn(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reward_tier = models.ForeignKey(CampaignRewardTier, on_delete=models.CASCADE, related_name="add_ons")
    title = models.CharField(max_length=180)
    description = models.CharField(max_length=500, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_reward_add_on"
        ordering = ("sort_order", "created_at")
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="camp_addon_amount_positive")]


class CampaignMedia(models.Model):
    class Kind(models.TextChoices):
        COVER = "cover", "Cover image"
        GALLERY = "gallery", "Gallery image"
        VIDEO = "video", "Campaign video"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="media_items")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    file = models.FileField(upload_to=campaign_media_upload_path)
    original_filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    file_size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    alt_text = models.CharField(max_length=300, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_public = models.BooleanField(default=False)
    client_upload_id = models.UUIDField(null=True, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_media_uploads")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_media"
        ordering = ("sort_order", "created_at")
        constraints = [models.UniqueConstraint(fields=("campaign", "client_upload_id"), condition=models.Q(client_upload_id__isnull=False), name="uniq_campaign_client_upload")]
        indexes = [models.Index(fields=("campaign", "kind", "sort_order"), name="camp_media_order_idx")]


class CampaignEvidence(models.Model):
    class EvidenceType(models.TextChoices):
        BENEFICIARY_AUTHORITY = "beneficiary_authority", "Beneficiary authority"
        BENEFICIARY_CONSENT = "beneficiary_consent", "Beneficiary consent"
        BUDGET_SUPPORT = "budget_support", "Budget supporting document"
        OTHER = "other", "Other supporting document"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        VERIFIED = "verified", "Verified"
        CHANGES_REQUESTED = "changes_requested", "Changes requested"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="evidence_documents")
    evidence_type = models.CharField(max_length=32, choices=EvidenceType.choices)
    file = models.FileField(upload_to=campaign_evidence_upload_path)
    original_filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    file_size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    client_upload_id = models.UUIDField(null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PENDING)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_evidence_uploads")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="campaign_evidence_reviews")
    review_note = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_evidence"
        ordering = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=("campaign", "client_upload_id"), condition=models.Q(client_upload_id__isnull=False), name="uniq_campaign_evidence_upload")]


class CampaignEvidenceReviewEvent(models.Model):
    """Append-only record of each reviewer decision on a private evidence file."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evidence = models.ForeignKey(CampaignEvidence, on_delete=models.PROTECT, related_name="review_events")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_evidence_review_events")
    decision = models.CharField(max_length=24, choices=CampaignEvidence.Status.choices)
    note = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_evidence_review_event"
        ordering = ("-created_at",)


class CampaignTeamMembership(models.Model):
    class Role(models.TextChoices):
        EDITOR = "editor", "Editor"
        STORY_MANAGER = "story_manager", "Story manager"  # legacy value retained
        ANALYST = "analyst", "Analyst"  # legacy value retained
        UPDATES_MANAGER = "updates_manager", "Updates manager"
        FULFILMENT_MANAGER = "fulfilment_manager", "Fulfilment manager"
        VIEWER = "viewer", "Viewer"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="team_memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_team_memberships")
    role = models.CharField(max_length=24, choices=Role.choices)
    active = models.BooleanField(default=True)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_team_invitations")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_team_membership"
        constraints = [models.UniqueConstraint(fields=("campaign", "user"), name="uniq_campaign_team_user")]
        indexes = [models.Index(fields=("campaign", "active"), name="camp_team_active_idx")]


class CampaignReviewEvent(models.Model):
    class Decision(models.TextChoices):
        ASSIGNED = "assigned", "Assigned"
        STARTED = "started", "Review started"
        CHANGES_REQUESTED = "changes_requested", "Changes requested"
        REJECTED = "rejected", "Rejected"
        APPROVED = "approved", "Approved"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.PROTECT, related_name="review_events")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_review_events")
    decision = models.CharField(max_length=24, choices=Decision.choices)
    note = models.TextField(blank=True, max_length=3000)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "campaigns_review_event"
        ordering = ("-created_at",)


class CampaignUpdate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="updates")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_updates")
    title = models.CharField(max_length=180)
    body = models.TextField(max_length=12000)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "campaigns_update"
        ordering = ("-created_at",)
