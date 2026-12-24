import re

from rest_framework import serializers

from .blocks import validate_blocks
from .models import CmsEntry, CmsMediaAsset, CmsRevision

_TAG_RE = re.compile(r"^[\w\- ]{1,30}$", re.UNICODE)


def media_url(asset_id):
    return f"/api/v1/cms/media/{asset_id}/file/" if asset_id else None


class MediaAssetSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    uploaded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = CmsMediaAsset
        fields = ("id", "title", "alt_text", "original_filename", "mime_type", "file_size", "url", "uploaded_by_name", "created_at")
        read_only_fields = ("id", "original_filename", "mime_type", "file_size", "url", "uploaded_by_name", "created_at")

    def get_url(self, obj):
        return media_url(obj.pk)

    def get_uploaded_by_name(self, obj):
        return obj.uploaded_by.display_name or obj.uploaded_by.email


class PublicEntrySerializer(serializers.ModelSerializer):
    cover_url = serializers.SerializerMethodField()
    cover_alt = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    reading_minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = CmsEntry
        fields = ("id", "kind", "slug", "title", "summary", "body", "blocks", "category", "tags", "cover_url", "cover_alt",
                  "seo_title", "seo_description", "author_name", "reading_minutes", "published_at", "updated_at")
        read_only_fields = fields

    def get_cover_url(self, obj):
        return media_url(obj.cover_id)

    def get_cover_alt(self, obj):
        return obj.cover.alt_text if obj.cover_id else ""

    def get_author_name(self, obj):
        return obj.author.display_name or "Capital Bridge editorial"


class PublicEntryListSerializer(PublicEntrySerializer):
    class Meta(PublicEntrySerializer.Meta):
        fields = tuple(f for f in PublicEntrySerializer.Meta.fields if f not in {"body", "blocks"})
        read_only_fields = fields


class ManageEntrySerializer(serializers.ModelSerializer):
    cover_id = serializers.PrimaryKeyRelatedField(
        source="cover", queryset=CmsMediaAsset.objects.all(), required=False, allow_null=True,
    )
    cover_url = serializers.SerializerMethodField()
    author_name = serializers.SerializerMethodField()
    last_editor_name = serializers.SerializerMethodField()
    reading_minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = CmsEntry
        fields = ("id", "kind", "slug", "title", "summary", "body", "blocks", "category", "tags", "cover_id", "cover_url",
                  "seo_title", "seo_description", "status", "version", "author_name", "last_editor_name",
                  "reading_minutes", "published_at", "created_at", "updated_at")
        read_only_fields = ("id", "kind", "status", "version", "cover_url", "author_name", "last_editor_name",
                            "reading_minutes", "published_at", "created_at", "updated_at")

    def get_cover_url(self, obj):
        return media_url(obj.cover_id)

    def get_author_name(self, obj):
        return obj.author.display_name or obj.author.email

    def get_last_editor_name(self, obj):
        return obj.last_editor.display_name or obj.last_editor.email

    def validate_title(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError("Title must be at least 3 characters.")
        return value

    def validate_blocks(self, value):
        return validate_blocks(value)

    def validate_tags(self, value):
        if not isinstance(value, list) or len(value) > 12:
            raise serializers.ValidationError("Tags must be a list of at most 12 items.")
        clean = []
        for tag in value:
            if not isinstance(tag, str) or not _TAG_RE.match(tag.strip()):
                raise serializers.ValidationError("Tags may contain letters, numbers, spaces and hyphens (max 30 characters).")
            clean.append(tag.strip().lower())
        return sorted(set(clean))

    def validate(self, attrs):
        kind = self.context.get("kind") or (self.instance.kind if self.instance else None)
        if kind == CmsEntry.Kind.PAGE and attrs.get("body"):
            raise serializers.ValidationError({"body": "Pages are built from blocks; use an article for long-form text."})
        if kind == CmsEntry.Kind.ARTICLE and attrs.get("blocks"):
            raise serializers.ValidationError({"blocks": "Articles use the body field, not blocks."})
        return attrs


class RevisionSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = CmsRevision
        fields = ("version", "note", "author_name", "created_at", "snapshot")
        read_only_fields = fields

    def get_author_name(self, obj):
        return obj.author.display_name or obj.author.email


class TransitionSerializer(serializers.Serializer):
    to = serializers.ChoiceField(choices=CmsEntry.Status.values)
    note = serializers.CharField(required=False, allow_blank=True, max_length=240)
