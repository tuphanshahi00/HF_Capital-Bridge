from django.contrib import admin

from .models import (
    CampaignComment,
    CampaignCommentReport,
    CampaignFollow,
    CampaignPoll,
    CampaignPollOption,
    CampaignPollVote,
    Notification,
)


class ReadOnlyCommunityAdmin(admin.ModelAdmin):
    """Community records are inspected here; mutations must use audited APIs."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff)

    def has_delete_permission(self, request, obj=None):
        return False


class CampaignPollOptionInline(admin.TabularInline):
    model = CampaignPollOption
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in CampaignPollOption._meta.fields)

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CampaignFollow)
class CampaignFollowAdmin(ReadOnlyCommunityAdmin):
    list_display = ("campaign", "user", "notifications_enabled", "created_at")
    list_filter = ("notifications_enabled",)
    search_fields = ("campaign__title", "user__email")
    readonly_fields = tuple(field.name for field in CampaignFollow._meta.fields)


@admin.register(CampaignComment)
class CampaignCommentAdmin(ReadOnlyCommunityAdmin):
    list_display = ("campaign", "author", "status", "created_at", "edited_at")
    list_filter = ("status",)
    search_fields = ("campaign__title", "author__email", "body")
    readonly_fields = tuple(field.name for field in CampaignComment._meta.fields)


@admin.register(CampaignCommentReport)
class CampaignCommentReportAdmin(ReadOnlyCommunityAdmin):
    list_display = ("comment", "reporter", "reason", "status", "reviewed_by", "created_at")
    list_filter = ("status", "reason")
    search_fields = ("comment__campaign__title", "reporter__email", "reviewed_by__email")
    readonly_fields = tuple(field.name for field in CampaignCommentReport._meta.fields)


@admin.register(CampaignPoll)
class CampaignPollAdmin(ReadOnlyCommunityAdmin):
    list_display = ("campaign", "question", "status", "closes_at", "created_by", "created_at")
    list_filter = ("status",)
    search_fields = ("campaign__title", "question", "created_by__email")
    readonly_fields = tuple(field.name for field in CampaignPoll._meta.fields)
    inlines = (CampaignPollOptionInline,)


@admin.register(CampaignPollVote)
class CampaignPollVoteAdmin(ReadOnlyCommunityAdmin):
    list_display = ("poll", "option", "voter", "created_at")
    search_fields = ("poll__question", "voter__email")
    readonly_fields = tuple(field.name for field in CampaignPollVote._meta.fields)


@admin.register(Notification)
class NotificationAdmin(ReadOnlyCommunityAdmin):
    list_display = ("recipient", "kind", "title", "read_at", "created_at")
    list_filter = ("kind",)
    search_fields = ("recipient__email", "title", "message")
    readonly_fields = tuple(field.name for field in Notification._meta.fields)
