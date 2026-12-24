import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class ImmutableAuditQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Admin audit events are append-only.")

    def delete(self):
        raise ValidationError("Admin audit events cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Admin audit events are append-only.")


class AdminAuditEvent(models.Model):
    class Outcome(models.TextChoices):
        SUCCESS = "success", "Success"
        DENIED = "denied", "Denied"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="admin_audit_events")
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=80, blank=True)
    target_id = models.CharField(max_length=80, blank=True)
    reason = models.CharField(max_length=500, blank=True)
    outcome = models.CharField(max_length=12, choices=Outcome.choices, default=Outcome.SUCCESS)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    objects = ImmutableAuditQuerySet.as_manager()

    class Meta:
        db_table = "adminops_audit_event"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("created_at", "action"), name="adm_audit_created_action_idx"),
            models.Index(fields=("actor", "created_at"), name="adm_audit_actor_date_idx"),
        ]

    def save(self, *args, **kwargs):
        if self.pk and AdminAuditEvent.objects.filter(pk=self.pk).exists():
            raise ValidationError("Admin audit events are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Admin audit events cannot be deleted.")

    def __str__(self):
        return f"{self.action} · {self.created_at:%Y-%m-%d %H:%M}"


class StaffRoleChangeRequest(models.Model):
    class Action(models.TextChoices):
        GRANT = "grant", "Grant role"
        REVOKE = "revoke", "Revoke role"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending second-person approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    target_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="staff_role_change_requests")
    role = models.CharField(max_length=32, choices=(
        ("verification_reviewer", "Verification reviewer"),
        ("finance_reviewer", "Finance reviewer"),
        ("moderator", "Moderator"),
        ("support", "Support"),
        ("security_admin", "Security administrator"),
        ("administrator", "Administrator"),
    ))
    action = models.CharField(max_length=8, choices=Action.choices)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="staff_role_changes_requested")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="staff_role_changes_reviewed")
    reason = models.CharField(max_length=500)
    review_note = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    requested_at = models.DateTimeField(default=timezone.now, editable=False)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "adminops_staff_role_change_request"
        ordering = ("-requested_at",)
        indexes = [models.Index(fields=("status", "requested_at"), name="adm_role_req_status_idx")]


class SupportTicket(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        WAITING = "waiting", "Waiting for user"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="support_tickets")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="support_tickets_assigned")
    subject = models.CharField(max_length=180)
    category = models.CharField(max_length=40, default="general")
    message = models.TextField(max_length=5000)
    priority = models.CharField(max_length=12, choices=Priority.choices, default=Priority.NORMAL)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    resolution_note = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "adminops_support_ticket"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("status", "priority", "created_at"), name="adm_support_queue_idx")]


class FeedbackEntry(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        REVIEWING = "reviewing", "Reviewing"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="capital_bridge_feedback")
    topic = models.CharField(max_length=80, default="general")
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    message = models.TextField(max_length=3000)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    staff_response = models.CharField(max_length=1000, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="feedback_reviewed")
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "adminops_feedback_entry"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("status", "created_at"), name="adm_feedback_queue_idx")]


class SecurityControlEvidence(models.Model):
    class Document(models.TextChoices):
        SECURITY_RULES = "securityRules", "Security rules"
        LOGIN_RULES = "loginRules", "Login rules"
        DATA_RULES = "dataRules", "Data rules"
        THREAT_MAP = "threatMap", "Threat map"
        LAUNCH_CHECKLIST = "launchChecklist", "Launch checklist"

    class Status(models.TextChoices):
        PENDING_REVIEW = "pending_review", "Pending review"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document_key = models.CharField(max_length=32, choices=Document.choices)
    check_key = models.CharField(max_length=80)
    evidence_reference = models.CharField(max_length=240)
    note = models.CharField(max_length=1000, blank=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="security_evidence_submitted")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="security_evidence_reviewed")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING_REVIEW)
    review_note = models.CharField(max_length=1000, blank=True)
    valid_until = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(default=timezone.now, editable=False)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "adminops_security_control_evidence"
        ordering = ("-submitted_at",)
        indexes = [models.Index(fields=("document_key", "check_key", "status"), name="adm_security_evidence_idx")]


class PenetrationTestAssessment(models.Model):
    class Status(models.TextChoices):
        PENDING_REVIEW = "pending_review", "Pending independent review"
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessor = models.CharField(max_length=180)
    scope = models.CharField(max_length=1000)
    report_reference = models.CharField(max_length=240)
    test_completed_at = models.DateTimeField()
    open_findings = models.PositiveIntegerField(default=0)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="penetration_tests_submitted")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="penetration_tests_reviewed")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING_REVIEW)
    review_note = models.CharField(max_length=1000, blank=True)
    submitted_at = models.DateTimeField(default=timezone.now, editable=False)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "adminops_penetration_test_assessment"
        ordering = ("-test_completed_at",)
        indexes = [models.Index(fields=("status", "test_completed_at"), name="adm_pentest_status_idx")]
