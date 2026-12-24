from django.contrib import admin

from .models import (
    AdminAuditEvent, FeedbackEntry, PenetrationTestAssessment,
    SecurityControlEvidence, StaffRoleChangeRequest, SupportTicket,
)


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AdminAuditEvent)
class AdminAuditEventAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "actor", "action", "target_type", "target_id", "outcome")
    list_filter = ("outcome", "action", "created_at")
    search_fields = ("actor__email", "action", "target_type", "target_id", "reason")
    readonly_fields = tuple(field.name for field in AdminAuditEvent._meta.fields)


@admin.register(StaffRoleChangeRequest)
class StaffRoleChangeRequestAdmin(ReadOnlyAdmin):
    list_display = ("requested_at", "target_user", "role", "action", "status", "requested_by", "reviewed_by")
    list_filter = ("status", "role", "action")
    search_fields = ("target_user__email", "requested_by__email", "reason")
    readonly_fields = tuple(field.name for field in StaffRoleChangeRequest._meta.fields)


@admin.register(SupportTicket)
class SupportTicketAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "subject", "requester", "priority", "status", "assigned_to")
    list_filter = ("status", "priority", "category")
    search_fields = ("subject", "requester__email", "message")
    readonly_fields = tuple(field.name for field in SupportTicket._meta.fields)


@admin.register(FeedbackEntry)
class FeedbackEntryAdmin(ReadOnlyAdmin):
    list_display = ("created_at", "topic", "rating", "status", "user")
    list_filter = ("status", "topic", "rating")
    search_fields = ("message", "user__email")
    readonly_fields = tuple(field.name for field in FeedbackEntry._meta.fields)


@admin.register(SecurityControlEvidence)
class SecurityControlEvidenceAdmin(ReadOnlyAdmin):
    list_display = ("submitted_at", "document_key", "check_key", "status", "submitted_by", "reviewed_by")
    list_filter = ("document_key", "status")
    search_fields = ("check_key", "evidence_reference", "submitted_by__email")
    readonly_fields = tuple(field.name for field in SecurityControlEvidence._meta.fields)


@admin.register(PenetrationTestAssessment)
class PenetrationTestAssessmentAdmin(ReadOnlyAdmin):
    list_display = ("test_completed_at", "assessor", "status", "open_findings", "submitted_by", "reviewed_by")
    list_filter = ("status", "test_completed_at")
    search_fields = ("assessor", "scope", "report_reference")
    readonly_fields = tuple(field.name for field in PenetrationTestAssessment._meta.fields)
