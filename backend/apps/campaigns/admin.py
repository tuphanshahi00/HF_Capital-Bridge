from django.contrib import admin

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


class ReadOnlyAdmin(admin.ModelAdmin):
    """Django Admin is for inspection; privileged campaign actions use audited APIs."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return False


class ReadOnlyInlineMixin:
    """Nested campaign records are inspected in Django Admin, not edited there."""
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return False


class CampaignBudgetItemInline(ReadOnlyInlineMixin, admin.TabularInline):
    model = CampaignBudgetItem
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in CampaignBudgetItem._meta.fields)
    fields = ("label", "amount", "details", "sort_order", "created_at")


class CampaignMilestoneInline(ReadOnlyInlineMixin, admin.TabularInline):
    model = CampaignMilestone
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in CampaignMilestone._meta.fields)


class CampaignFAQInline(ReadOnlyInlineMixin, admin.TabularInline):
    model = CampaignFAQ
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in CampaignFAQ._meta.fields)


class CampaignRewardTierInline(ReadOnlyInlineMixin, admin.TabularInline):
    model = CampaignRewardTier
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in CampaignRewardTier._meta.fields)


@admin.register(Campaign)
class CampaignAdmin(ReadOnlyAdmin):
    list_display = (
        "title", "creator", "campaign_model", "status",
        "campaign_verification_status", "payment_eligibility", "created_at",
    )
    list_filter = ("status", "campaign_model", "category", "country", "payment_eligibility")
    search_fields = ("title", "slug", "creator__email", "beneficiary_name")
    readonly_fields = tuple(field.name for field in Campaign._meta.fields)
    inlines = (CampaignBudgetItemInline, CampaignMilestoneInline, CampaignFAQInline, CampaignRewardTierInline)


@admin.register(CampaignEvidence)
class CampaignEvidenceAdmin(ReadOnlyAdmin):
    list_display = ("campaign", "evidence_type", "status", "uploaded_by", "reviewed_by", "created_at")
    list_filter = ("evidence_type", "status")
    search_fields = ("campaign__title", "original_filename", "uploaded_by__email")
    # The private FileField/path is deliberately excluded from the admin form.
    fields = (
        "id", "campaign", "evidence_type", "original_filename", "mime_type", "file_size",
        "sha256", "status", "review_note", "uploaded_by", "reviewed_by", "created_at",
    )
    readonly_fields = fields


@admin.register(CampaignMedia)
class CampaignMediaAdmin(ReadOnlyAdmin):
    list_display = ("campaign", "kind", "mime_type", "file_size", "is_public", "created_at")
    list_filter = ("kind", "is_public")
    search_fields = ("campaign__title", "original_filename")
    fields = ("id", "campaign", "kind", "original_filename", "mime_type", "file_size", "sha256", "alt_text", "sort_order", "is_public", "uploaded_by", "created_at")
    readonly_fields = fields


@admin.register(CampaignReviewEvent)
class CampaignReviewEventAdmin(ReadOnlyAdmin):
    list_display = ("campaign", "reviewer", "decision", "created_at")
    readonly_fields = tuple(field.name for field in CampaignReviewEvent._meta.fields)


@admin.register(CampaignEvidenceReviewEvent)
class CampaignEvidenceReviewEventAdmin(ReadOnlyAdmin):
    list_display = ("evidence", "reviewer", "decision", "created_at")
    readonly_fields = tuple(field.name for field in CampaignEvidenceReviewEvent._meta.fields)


@admin.register(CampaignTeamMembership)
class CampaignTeamMembershipAdmin(ReadOnlyAdmin):
    list_display = ("campaign", "user", "role", "active", "created_at")
    list_filter = ("role", "active")


@admin.register(CampaignUpdate)
class CampaignUpdateAdmin(ReadOnlyAdmin):
    list_display = ("campaign", "title", "author", "is_public", "created_at")
    list_filter = ("is_public",)
