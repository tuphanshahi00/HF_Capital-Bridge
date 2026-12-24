import uuid
from pathlib import Path

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from .managers import UserManager


def avatar_upload_path(instance, filename):
    extension = Path(filename or "").suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        extension = ".bin"
    return f"avatars/{uuid.uuid4().hex}{extension}"


class User(AbstractBaseUser, PermissionsMixin):
    """One human identity; supporter/creator capability is contextual, not exclusive."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    display_name = models.CharField(max_length=150, blank=True)
    bio = models.CharField(max_length=300, blank=True)
    location = models.CharField(max_length=80, blank=True)
    website = models.URLField(max_length=200, blank=True)
    avatar = models.FileField(upload_to=avatar_upload_path, blank=True)
    avatar_mime_type = models.CharField(max_length=40, blank=True)
    avatar_updated_at = models.DateTimeField(null=True, blank=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now, editable=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        db_table = "accounts_user"
        ordering = ("date_joined",)

    @property
    def email_is_verified(self) -> bool:
        return self.email_verified_at is not None

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.email


class EmailVerificationToken(models.Model):
    """Only a SHA-256 digest is stored; the raw, one-time verification code is emailed once."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_verification_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_email_verification_token"
        indexes = [models.Index(fields=("user", "expires_at"), name="acct_email_token_user_exp")]

    def __str__(self) -> str:
        return f"Email verification for {self.user_id}"


class StaffRoleAssignment(models.Model):
    """An audited platform staff capability; it does not bypass record-level scoping."""

    class Role(models.TextChoices):
        VERIFICATION_REVIEWER = "verification_reviewer", "Verification reviewer"
        FINANCE_REVIEWER = "finance_reviewer", "Finance reviewer"
        MODERATOR = "moderator", "Moderator"
        SUPPORT = "support", "Support"
        SECURITY_ADMIN = "security_admin", "Security administrator"
        ADMINISTRATOR = "administrator", "Administrator"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="staff_role_assignments")
    role = models.CharField(max_length=32, choices=Role.choices)
    granted_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="staff_roles_granted"
    )
    reason = models.CharField(max_length=500)
    granted_at = models.DateTimeField(default=timezone.now, editable=False)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        User, on_delete=models.PROTECT, null=True, blank=True, related_name="staff_roles_revoked"
    )

    class Meta:
        db_table = "accounts_staff_role_assignment"
        indexes = [models.Index(fields=("user", "role", "revoked_at"), name="acct_staff_role_active_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=("user", "role"),
                condition=models.Q(revoked_at__isnull=True),
                name="uniq_active_staff_role_per_user",
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.email}: {self.role}"
