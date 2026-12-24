from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.adminops.services import record_admin_audit

from .models import CmsEntry, CmsRevision
from .permissions import can_edit_content, can_publish_content

S = CmsEntry.Status
ALLOWED = {
    S.DRAFT: {S.IN_REVIEW, S.PUBLISHED, S.ARCHIVED},
    S.IN_REVIEW: {S.DRAFT, S.PUBLISHED},
    S.PUBLISHED: {S.DRAFT, S.ARCHIVED},
    S.ARCHIVED: {S.DRAFT},
}


def require_independent_publish():
    default = getattr(settings, "DJANGO_ENV", "development") == "production"
    return bool(getattr(settings, "CMS_REQUIRE_INDEPENDENT_PUBLISH", default))


def snapshot(entry):
    return {
        "slug": entry.slug, "title": entry.title, "summary": entry.summary, "body": entry.body,
        "blocks": entry.blocks, "category": entry.category, "tags": entry.tags,
        "cover_id": str(entry.cover_id) if entry.cover_id else None,
        "seo_title": entry.seo_title, "seo_description": entry.seo_description, "status": entry.status,
    }


def _revision(entry, actor, note):
    CmsRevision.objects.create(entry=entry, version=entry.version, snapshot=snapshot(entry), note=note[:240], author=actor)


@transaction.atomic
def create_entry(*, kind, data, actor):
    if not can_edit_content(actor):
        raise PermissionDenied("Only content editors can create content.")
    if CmsEntry.objects.filter(kind=kind, slug=data["slug"]).exists():
        raise ValidationError({"slug": "This slug is already used."})
    entry = CmsEntry.objects.create(kind=kind, author=actor, last_editor=actor, **data)
    _revision(entry, actor, "Created")
    record_admin_audit(actor=actor, action="cms.created", target_type=f"cms_{kind}", target_id=entry.pk,
                       metadata={"slug": entry.slug})
    return entry


@transaction.atomic
def update_entry(*, entry_id, data, actor, note=""):
    entry = CmsEntry.objects.select_for_update(of=("self",)).get(pk=entry_id)
    if not can_edit_content(actor):
        raise PermissionDenied("Only content editors can edit content.")
    if entry.status == S.PUBLISHED and not can_publish_content(actor):
        raise PermissionDenied("Only an administrator can edit live content. Move it back to draft first.")
    if entry.status == S.ARCHIVED:
        raise ValidationError("Restore an archived entry to draft before editing it.")
    if "slug" in data and data["slug"] != entry.slug:
        if entry.status == S.PUBLISHED:
            raise ValidationError({"slug": "The slug of a published entry cannot change."})
        if CmsEntry.objects.filter(kind=entry.kind, slug=data["slug"]).exclude(pk=entry.pk).exists():
            raise ValidationError({"slug": "This slug is already used."})
    changed = []
    for field, value in data.items():
        if field == "cover":
            if entry.cover_id != (value.pk if value else None):
                entry.cover = value
                changed.append("cover")
        elif getattr(entry, field) != value:
            setattr(entry, field, value)
            changed.append(field)
    if not changed:
        return entry
    entry.version += 1
    entry.last_editor = actor
    entry.save()
    _revision(entry, actor, note or "Edited: " + ", ".join(sorted(changed)))
    record_admin_audit(actor=actor, action="cms.updated", target_type=f"cms_{entry.kind}", target_id=entry.pk,
                       metadata={"slug": entry.slug, "fields": sorted(changed), "version": entry.version,
                                 "live": entry.status == S.PUBLISHED})
    return entry


@transaction.atomic
def transition_entry(*, entry_id, to, actor, note=""):
    entry = CmsEntry.objects.select_for_update(of=("self",)).get(pk=entry_id)
    if not can_edit_content(actor):
        raise PermissionDenied("Only content editors can change content status.")
    if to == entry.status or to not in ALLOWED.get(entry.status, set()):
        raise ValidationError(f"A {entry.status} entry cannot move to {to}.")
    if to == S.PUBLISHED or entry.status == S.PUBLISHED:
        if not can_publish_content(actor):
            raise PermissionDenied("Only an administrator can publish or unpublish content.")
    if to == S.PUBLISHED:
        if require_independent_publish() and entry.last_editor_id == actor.pk:
            raise PermissionDenied("A different administrator must publish content you last edited.")
        if not entry.title.strip() or (entry.kind == CmsEntry.Kind.PAGE and not entry.blocks) or (
            entry.kind == CmsEntry.Kind.ARTICLE and not entry.body.strip()
        ):
            raise ValidationError("Add content before publishing.")
        entry.published_at = entry.published_at or timezone.now()
    previous = entry.status
    entry.status = to
    entry.version += 1
    entry.save()
    _revision(entry, actor, note or f"Status: {previous} to {to}")
    record_admin_audit(actor=actor, action=f"cms.{to}", target_type=f"cms_{entry.kind}", target_id=entry.pk,
                       reason=note, metadata={"slug": entry.slug, "from": previous, "version": entry.version})
    return entry


@transaction.atomic
def restore_revision(*, entry_id, version, actor):
    entry = CmsEntry.objects.select_for_update(of=("self",)).get(pk=entry_id)
    revision = entry.revisions.filter(version=version).first()
    if revision is None:
        raise ValidationError("Revision not found.")
    snap = revision.snapshot
    data = {key: snap[key] for key in ("title", "summary", "body", "blocks", "category", "tags", "seo_title", "seo_description")}
    from .models import CmsMediaAsset
    data["cover"] = CmsMediaAsset.objects.filter(pk=snap.get("cover_id")).first() if snap.get("cover_id") else None
    return update_entry(entry_id=entry_id, data=data, actor=actor, note=f"Restored version {version}")
