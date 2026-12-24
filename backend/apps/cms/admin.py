from django.contrib import admin

from .models import CmsEntry, CmsMediaAsset, CmsRevision


class ReadOnlyAdmin(admin.ModelAdmin):
    """Content changes go through the audited API so every edit has a revision and audit event."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(CmsEntry)
class CmsEntryAdmin(ReadOnlyAdmin):
    list_display = ("title", "kind", "slug", "status", "version", "updated_at")
    list_filter = ("kind", "status")
    search_fields = ("title", "slug")


@admin.register(CmsMediaAsset)
class CmsMediaAssetAdmin(ReadOnlyAdmin):
    list_display = ("title", "mime_type", "file_size", "created_at")


@admin.register(CmsRevision)
class CmsRevisionAdmin(ReadOnlyAdmin):
    list_display = ("entry", "version", "author", "created_at")
