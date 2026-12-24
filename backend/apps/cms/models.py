"""Content management models: editorial pages, articles, media and revision history.

Content is stored as plain text and structured JSON blocks only. The API never
accepts or returns HTML, so the frontend can render it without sanitising markup.
"""
import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone


def cms_media_upload_path(instance, filename):
    extension = Path(filename or "").suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        extension = ".bin"
    return f"cms/media/{uuid.uuid4().hex}{extension}"


class CmsMediaAsset(models.Model):
    """An editorial image. Files are served through the API, never from a public URL."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=160)
    alt_text = models.CharField(max_length=300, blank=True)
    file = models.FileField(upload_to=cms_media_upload_path)
    original_filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    file_size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cms_media_uploads")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "cms_media_asset"
        ordering = ("-created_at",)


class CmsEntry(models.Model):
    """A page (structured blocks) or an article (long-form body)."""

    class Kind(models.TextChoices):
        PAGE = "page", "Page"
        ARTICLE = "article", "Article"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        IN_REVIEW = "in_review", "In review"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=8, choices=Kind.choices)
    slug = models.SlugField(max_length=120)
    title = models.CharField(max_length=180)
    summary = models.CharField(max_length=400, blank=True)
    body = models.TextField(blank=True, max_length=60000)
    blocks = models.JSONField(default=list, blank=True)
    category = models.CharField(max_length=60, blank=True)
    tags = models.JSONField(default=list, blank=True)
    cover = models.ForeignKey(CmsMediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="entries")
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=170, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    version = models.PositiveIntegerField(default=1)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cms_entries_created")
    last_editor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cms_entries_edited")
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cms_entry"
        ordering = ("-updated_at",)
        constraints = [models.UniqueConstraint(fields=("kind", "slug"), name="uniq_cms_kind_slug")]
        indexes = [models.Index(fields=("kind", "status", "published_at"), name="cms_kind_status_pub_idx")]

    @property
    def reading_minutes(self):
        words = len((self.body or "").split())
        return max(1, round(words / 200)) if words else 0


class CmsRevision(models.Model):
    """Append-only snapshot taken on every content save or status change."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    entry = models.ForeignKey(CmsEntry, on_delete=models.CASCADE, related_name="revisions")
    version = models.PositiveIntegerField()
    snapshot = models.JSONField()
    note = models.CharField(max_length=240, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cms_revisions")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "cms_revision"
        ordering = ("-version",)
        constraints = [models.UniqueConstraint(fields=("entry", "version"), name="uniq_cms_revision_version")]
