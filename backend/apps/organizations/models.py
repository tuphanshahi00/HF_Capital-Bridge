import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Organization(models.Model):
    class Type(models.TextChoices):
        NONPROFIT = "nonprofit", "Non-profit / NGO"
        COMPANY = "company", "Company / business"
        COMMUNITY = "community_group", "Community group"
        EDUCATION = "education", "Educational institution"
        INDIVIDUAL = "individual", "Individual project"
        OTHER = "other", "Other"

    class VerificationStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_REVIEW = "pending_review", "Pending review"
        VERIFIED = "verified", "Verified"
        CHANGES_REQUESTED = "changes_requested", "Changes requested"
        REJECTED = "rejected", "Rejected"
        SUSPENDED = "suspended", "Suspended"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True)
    organization_type = models.CharField(max_length=32, choices=Type.choices)
    description = models.TextField(blank=True, max_length=5000)
    website = models.URLField(blank=True, max_length=500)
    verification_status = models.CharField(
        max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.DRAFT
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organizations_created"
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "organizations_organization"
        ordering = ("name",)
        indexes = [models.Index(fields=("verification_status", "created_at"), name="org_status_created_idx")]

    def __str__(self):
        return self.name


class OrganizationMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        ADMIN = "admin", "Admin"
        EDITOR = "editor", "Editor"
        MEMBER = "member", "Member"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        SUSPENDED = "suspended", "Suspended"
        REMOVED = "removed", "Removed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="memberships"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organization_memberships"
    )
    role = models.CharField(max_length=16, choices=Role.choices)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="organization_memberships_invited",
    )
    joined_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "organizations_membership"
        ordering = ("joined_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("organization", "user"), name="uniq_org_membership_user"
            )
        ]
        indexes = [models.Index(fields=("organization", "status", "role"), name="org_member_access_idx")]

    @property
    def is_manager(self):
        return self.status == self.Status.ACTIVE and self.role in {self.Role.OWNER, self.Role.ADMIN}

    def __str__(self):
        return f"{self.user.email} · {self.organization.name} · {self.role}"


class OrganizationInvitation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="invitations"
    )
    email = models.EmailField(max_length=254)
    role = models.CharField(
        max_length=16,
        choices=(
            (OrganizationMembership.Role.ADMIN, "Admin"),
            (OrganizationMembership.Role.EDITOR, "Editor"),
            (OrganizationMembership.Role.MEMBER, "Member"),
        ),
    )
    token_hash = models.CharField(max_length=64, unique=True)
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organization_invitations_sent"
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "organizations_invitation"
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("organization", "email"),
                condition=models.Q(accepted_at__isnull=True, revoked_at__isnull=True),
                name="uniq_open_org_invite_email",
            )
        ]
        indexes = [models.Index(fields=("organization", "expires_at"), name="org_invite_expiry_idx")]

    def __str__(self):
        return f"Invitation for {self.email} to {self.organization.name}"


class OrganizationAuditEvent(models.Model):
    class Action(models.TextChoices):
        CREATED = "created", "Organization created"
        INVITED = "invited", "Member invited"
        INVITATION_ACCEPTED = "invitation_accepted", "Invitation accepted"
        ROLE_CHANGED = "role_changed", "Member role changed"
        MEMBER_REMOVED = "member_removed", "Member removed"
        OWNERSHIP_TRANSFERRED = "ownership_transferred", "Ownership transferred"
        PROFILE_UPDATED = "profile_updated", "Organization profile updated"
        VERIFICATION_SUBMITTED = "verification_submitted", "Verification evidence submitted"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        Organization, on_delete=models.PROTECT, related_name="audit_events"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organization_audit_actions"
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    subject_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="organization_audit_subject_events",
    )
    previous_role = models.CharField(max_length=16, blank=True)
    new_role = models.CharField(max_length=16, blank=True)
    reason = models.CharField(max_length=500, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "organizations_audit_event"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("organization", "created_at"), name="org_audit_created_idx")]

    def __str__(self):
        return f"{self.organization.name}: {self.action}"



def organization_evidence_upload_path(instance, filename):
    """Opaque path for private organization verification evidence."""
    from pathlib import Path
    extension = Path(filename or "").suffix.lower()
    allowed = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
    if extension not in allowed:
        extension = ".bin"
    return f"private/organization-evidence/{instance.organization_id}/{uuid.uuid4().hex}{extension}"


class OrganizationEvidence(models.Model):
    class EvidenceType(models.TextChoices):
        IDENTITY = "identity_document", "Owner identity document"
        REGISTRATION = "registration_document", "Organization registration document"
        AUTHORITY = "authority_document", "Authority to represent organization"
        ADDRESS = "address_document", "Organization address document"
        OTHER = "other", "Other supporting document"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft upload"
        PENDING = "pending", "Pending review"
        VERIFIED = "verified", "Verified"
        CHANGES_REQUESTED = "changes_requested", "Changes requested"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="evidence_documents")
    evidence_type = models.CharField(max_length=32, choices=EvidenceType.choices)
    file = models.FileField(upload_to=organization_evidence_upload_path)
    original_filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    file_size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organization_evidence_uploads")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="organization_evidence_reviews")
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    review_note = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "organizations_evidence"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("organization", "evidence_type", "status"), name="org_evidence_status_idx")]


class OrganizationEvidenceReviewEvent(models.Model):
    class Decision(models.TextChoices):
        VERIFIED = "verified", "Verified"
        CHANGES_REQUESTED = "changes_requested", "Changes requested"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evidence = models.ForeignKey(OrganizationEvidence, on_delete=models.PROTECT, related_name="review_events")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="organization_evidence_review_events")
    decision = models.CharField(max_length=24, choices=Decision.choices)
    note = models.TextField(blank=True, max_length=2000)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "organizations_evidence_review_event"
        ordering = ("-created_at",)

    def save(self, *args, **kwargs):
        if self.pk and OrganizationEvidenceReviewEvent.objects.filter(pk=self.pk).exists():
            raise ValidationError("Organization evidence review events are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Organization evidence review events cannot be deleted.")
