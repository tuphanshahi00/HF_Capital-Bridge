from rest_framework import serializers

from apps.accounts.models import StaffRoleAssignment
from .models import (
    AdminAuditEvent,
    FeedbackEntry,
    PenetrationTestAssessment,
    SecurityControlEvidence,
    StaffRoleChangeRequest,
    SupportTicket,
)


class AdminUserSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    email = serializers.EmailField(read_only=True)
    display_name = serializers.CharField(read_only=True)
    status = serializers.SerializerMethodField()
    email_verified = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(source="date_joined", read_only=True)
    is_staff = serializers.BooleanField(read_only=True)
    is_superuser = serializers.BooleanField(read_only=True)
    roles = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()

    def get_status(self, obj):
        return "active" if obj.is_active else "inactive"

    def get_email_verified(self, obj):
        return obj.email_verified_at is not None

    def get_roles(self, obj):
        rows = getattr(obj, "active_role_rows", None)
        if rows is None:
            rows = obj.staff_role_assignments.filter(revoked_at__isnull=True)
        return [row.role for row in rows]

    def get_role(self, obj):
        return ", ".join(self.get_roles(obj)) or ("staff" if obj.is_staff else "user")


class StaffRoleChangeRequestSerializer(serializers.ModelSerializer):
    target_email = serializers.EmailField(source="target_user.email", read_only=True)
    requester_email = serializers.EmailField(source="requested_by.email", read_only=True)
    reviewer_email = serializers.EmailField(source="reviewed_by.email", read_only=True, allow_null=True)

    class Meta:
        model = StaffRoleChangeRequest
        fields = (
            "id", "target_user", "target_email", "role", "action", "requested_by",
            "requester_email", "reviewed_by", "reviewer_email", "reason", "review_note",
            "status", "requested_at", "reviewed_at",
        )
        read_only_fields = fields


class AdminAuditEventSerializer(serializers.ModelSerializer):
    actor = serializers.SerializerMethodField()

    class Meta:
        model = AdminAuditEvent
        fields = ("id", "actor", "action", "target_type", "target_id", "reason", "outcome", "metadata", "created_at")
        read_only_fields = fields

    def get_actor(self, obj):
        return obj.actor.display_name or obj.actor.email


class SupportTicketSerializer(serializers.ModelSerializer):
    reference = serializers.CharField(source="pk", read_only=True)
    requester_email = serializers.EmailField(source="requester.email", read_only=True)

    class Meta:
        model = SupportTicket
        fields = (
            "id", "reference", "requester", "requester_email", "assigned_to", "subject",
            "category", "message", "priority", "status", "resolution_note", "created_at",
            "updated_at", "resolved_at",
        )
        read_only_fields = ("id", "reference", "requester", "requester_email", "assigned_to", "status", "resolution_note", "created_at", "updated_at", "resolved_at")

    def validate_subject(self, value):
        value = value.strip()
        if len(value) < 4:
            raise serializers.ValidationError("Subject must contain at least 4 characters.")
        return value

    def validate_message(self, value):
        value = value.strip()
        if len(value) < 10:
            raise serializers.ValidationError("Message must contain at least 10 characters.")
        return value


class FeedbackEntrySerializer(serializers.ModelSerializer):
    reference = serializers.CharField(source="pk", read_only=True)

    class Meta:
        model = FeedbackEntry
        fields = ("id", "reference", "user", "topic", "rating", "message", "status", "staff_response", "reviewed_by", "created_at", "reviewed_at")
        read_only_fields = ("id", "reference", "user", "status", "staff_response", "reviewed_by", "created_at", "reviewed_at")

    def validate_rating(self, value):
        if value is not None and not 1 <= value <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value

    def validate_message(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError("Feedback must contain at least 5 characters.")
        return value


class SecurityControlEvidenceSerializer(serializers.ModelSerializer):
    evidence_ref = serializers.CharField(source="evidence_reference", read_only=True)
    verified_by = serializers.SerializerMethodField()
    verified_at = serializers.DateTimeField(source="reviewed_at", read_only=True)

    class Meta:
        model = SecurityControlEvidence
        fields = ("id", "document_key", "check_key", "evidence_reference", "evidence_ref", "note", "submitted_by", "reviewed_by", "verified_by", "status", "review_note", "valid_until", "submitted_at", "reviewed_at", "verified_at")
        read_only_fields = fields

    def get_verified_by(self, obj):
        if obj.status != SecurityControlEvidence.Status.VERIFIED or not obj.reviewed_by_id:
            return ""
        return obj.reviewed_by.display_name or obj.reviewed_by.email


class PenetrationTestAssessmentSerializer(serializers.ModelSerializer):
    verified_by = serializers.SerializerMethodField()

    class Meta:
        model = PenetrationTestAssessment
        fields = ("id", "assessor", "scope", "report_reference", "test_completed_at", "open_findings", "submitted_by", "reviewed_by", "verified_by", "status", "review_note", "submitted_at", "reviewed_at")
        read_only_fields = fields

    def get_verified_by(self, obj):
        if obj.status != PenetrationTestAssessment.Status.PASSED or not obj.reviewed_by_id:
            return ""
        return obj.reviewed_by.display_name or obj.reviewed_by.email
