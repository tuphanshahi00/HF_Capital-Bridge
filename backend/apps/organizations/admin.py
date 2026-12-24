from django.contrib import admin

from .models import Organization, OrganizationAuditEvent, OrganizationInvitation, OrganizationMembership


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "organization_type", "verification_status", "created_by", "created_at")
    list_filter = ("organization_type", "verification_status")
    search_fields = ("name", "slug", "created_by__email")
    readonly_fields = ("id", "slug", "verification_status", "created_by", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        # Route audited profile and verification changes through reviewed APIs.
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrganizationMembership)
class OrganizationMembershipAdmin(admin.ModelAdmin):
    list_display = ("organization", "user", "role", "status", "joined_at")
    list_filter = ("role", "status")
    search_fields = ("organization__name", "user__email")
    readonly_fields = ("organization", "user", "role", "status", "invited_by", "joined_at", "updated_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrganizationInvitation)
class OrganizationInvitationAdmin(admin.ModelAdmin):
    list_display = ("organization", "email", "role", "created_at", "expires_at", "accepted_at", "revoked_at")
    list_filter = ("role",)
    search_fields = ("organization__name", "email")
    readonly_fields = ("organization", "email", "role", "token_hash", "invited_by", "created_at", "expires_at", "accepted_at", "revoked_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OrganizationAuditEvent)
class OrganizationAuditEventAdmin(admin.ModelAdmin):
    list_display = ("organization", "action", "actor", "subject_user", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("organization__name", "actor__email", "subject_user__email", "reason")
    readonly_fields = tuple(field.name for field in OrganizationAuditEvent._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
