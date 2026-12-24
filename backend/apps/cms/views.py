from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.adminops.services import record_admin_audit
from apps.campaigns.uploads import inspect_campaign_upload

from .models import CmsEntry, CmsMediaAsset
from .permissions import IsContentEditor, can_edit_content, can_publish_content
from .serializers import (
    ManageEntrySerializer, MediaAssetSerializer, PublicEntryListSerializer, PublicEntrySerializer,
    RevisionSerializer, TransitionSerializer,
)
from .services import create_entry, restore_revision, transition_entry, update_entry

KINDS = {"pages": CmsEntry.Kind.PAGE, "articles": CmsEntry.Kind.ARTICLE}


def _django_errors(exc):
    if isinstance(exc, DjangoPermissionDenied):
        raise PermissionDenied(str(exc))
    detail = exc.message_dict if hasattr(exc, "error_dict") else exc.messages
    raise ValidationError(detail)


def _published():
    return CmsEntry.objects.filter(status=CmsEntry.Status.PUBLISHED).select_related("cover", "author")


class PublicPageView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, slug):
        entry = get_object_or_404(_published(), kind=CmsEntry.Kind.PAGE, slug=slug)
        return Response(PublicEntrySerializer(entry).data)


class PublicArticleListView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        qs = _published().filter(kind=CmsEntry.Kind.ARTICLE).order_by("-published_at")
        category = request.query_params.get("category")
        if category:
            qs = qs.filter(category=category)
        query = str(request.query_params.get("q") or "").strip()
        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(summary__icontains=query))
        return Response({"results": PublicEntryListSerializer(qs[:60], many=True).data})


class PublicArticleDetailView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, slug):
        entry = get_object_or_404(_published(), kind=CmsEntry.Kind.ARTICLE, slug=slug)
        return Response(PublicEntrySerializer(entry).data)


class PublicMediaFileView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, asset_id):
        asset = get_object_or_404(CmsMediaAsset, pk=asset_id)
        try:
            handle = asset.file.open("rb")
        except FileNotFoundError:
            raise NotFound()
        response = FileResponse(handle, content_type=asset.mime_type)
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "public, max-age=3600"
        response["Content-Security-Policy"] = "default-src 'none'; img-src 'self'; sandbox"
        return response


class ManageMeView(APIView):
    permission_classes = [IsContentEditor]

    def get(self, request):
        return Response({"can_edit": can_edit_content(request.user), "can_publish": can_publish_content(request.user)})


class ManageEntryListCreateView(APIView):
    permission_classes = [IsContentEditor]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "cms_write"

    def get_throttles(self):
        return super().get_throttles() if self.request.method != "GET" else []

    def get(self, request, kind):
        qs = CmsEntry.objects.filter(kind=KINDS[kind]).select_related("author", "last_editor", "cover")
        state = request.query_params.get("status")
        if state in CmsEntry.Status.values:
            qs = qs.filter(status=state)
        query = str(request.query_params.get("q") or "").strip()
        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(slug__icontains=query))
        return Response({"results": ManageEntrySerializer(qs[:200], many=True, context={"kind": KINDS[kind]}).data})

    def post(self, request, kind):
        serializer = ManageEntrySerializer(data=request.data, context={"kind": KINDS[kind]})
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        if "slug" not in data:
            raise ValidationError({"slug": "A slug is required."})
        try:
            entry = create_entry(kind=KINDS[kind], data=data, actor=request.user)
        except (DjangoValidationError, DjangoPermissionDenied) as exc:
            _django_errors(exc)
        return Response(ManageEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class ManageEntryDetailView(APIView):
    permission_classes = [IsContentEditor]

    def get_throttles(self):
        if self.request.method == "GET":
            return []
        throttle = ScopedRateThrottle()
        self.throttle_scope = "cms_write"
        return [throttle]

    def _entry(self, kind, entry_id):
        return get_object_or_404(CmsEntry.objects.select_related("author", "last_editor", "cover"), pk=entry_id, kind=KINDS[kind])

    def get(self, request, kind, entry_id):
        return Response(ManageEntrySerializer(self._entry(kind, entry_id)).data)

    def patch(self, request, kind, entry_id):
        entry = self._entry(kind, entry_id)
        serializer = ManageEntrySerializer(entry, data=request.data, partial=True, context={"kind": entry.kind})
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        note = str(request.data.get("revision_note") or "")[:240] if hasattr(request.data, "get") else ""
        try:
            updated = update_entry(entry_id=entry.pk, data=data, actor=request.user, note=note)
        except (DjangoValidationError, DjangoPermissionDenied) as exc:
            _django_errors(exc)
        return Response(ManageEntrySerializer(updated).data)

    def delete(self, request, kind, entry_id):
        entry = self._entry(kind, entry_id)
        if not can_publish_content(request.user):
            raise PermissionDenied("Only an administrator can delete content.")
        if entry.status not in {CmsEntry.Status.DRAFT, CmsEntry.Status.ARCHIVED}:
            raise ValidationError("Only draft or archived entries can be deleted.")
        with transaction.atomic():
            record_admin_audit(actor=request.user, action="cms.deleted", target_type=f"cms_{entry.kind}",
                               target_id=entry.pk, metadata={"slug": entry.slug, "title": entry.title})
            entry.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ManageEntryTransitionView(APIView):
    permission_classes = [IsContentEditor]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "cms_write"

    def post(self, request, kind, entry_id):
        get_object_or_404(CmsEntry, pk=entry_id, kind=KINDS[kind])
        serializer = TransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            entry = transition_entry(entry_id=entry_id, to=serializer.validated_data["to"], actor=request.user,
                                     note=serializer.validated_data.get("note", ""))
        except (DjangoValidationError, DjangoPermissionDenied) as exc:
            _django_errors(exc)
        return Response(ManageEntrySerializer(entry).data)


class ManageRevisionListView(APIView):
    permission_classes = [IsContentEditor]

    def get(self, request, kind, entry_id):
        entry = get_object_or_404(CmsEntry, pk=entry_id, kind=KINDS[kind])
        revisions = entry.revisions.select_related("author")[:100]
        return Response({"results": RevisionSerializer(revisions, many=True).data})


class ManageRevisionRestoreView(APIView):
    permission_classes = [IsContentEditor]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "cms_write"

    def post(self, request, kind, entry_id, version):
        get_object_or_404(CmsEntry, pk=entry_id, kind=KINDS[kind])
        try:
            entry = restore_revision(entry_id=entry_id, version=version, actor=request.user)
        except (DjangoValidationError, DjangoPermissionDenied) as exc:
            _django_errors(exc)
        return Response(ManageEntrySerializer(entry).data)


class ManageMediaListCreateView(APIView):
    permission_classes = [IsContentEditor]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_throttles(self):
        if self.request.method == "GET":
            return []
        self.throttle_scope = "cms_media_upload"
        return [ScopedRateThrottle()]

    def get(self, request):
        qs = CmsMediaAsset.objects.select_related("uploaded_by")[:200]
        return Response({"results": MediaAssetSerializer(qs, many=True).data})

    def post(self, request):
        upload = request.FILES.get("file")
        info = inspect_campaign_upload(upload, purpose="image")
        title = str(request.data.get("title") or "").strip()[:160] or info["original_filename"]
        asset = CmsMediaAsset.objects.create(
            title=title, alt_text=str(request.data.get("alt_text") or "").strip()[:300], file=upload,
            original_filename=info["original_filename"], mime_type=info["mime_type"],
            file_size=info["file_size"], sha256=info["sha256"], uploaded_by=request.user,
        )
        record_admin_audit(actor=request.user, action="cms.media_uploaded", target_type="cms_media",
                           target_id=asset.pk, metadata={"sha256": asset.sha256, "size": asset.file_size})
        return Response(MediaAssetSerializer(asset).data, status=status.HTTP_201_CREATED)


class ManageMediaDetailView(APIView):
    permission_classes = [IsContentEditor]

    def patch(self, request, asset_id):
        asset = get_object_or_404(CmsMediaAsset, pk=asset_id)
        if "title" in request.data:
            asset.title = str(request.data["title"]).strip()[:160] or asset.title
        if "alt_text" in request.data:
            asset.alt_text = str(request.data["alt_text"]).strip()[:300]
        asset.save(update_fields=["title", "alt_text"])
        return Response(MediaAssetSerializer(asset).data)

    def delete(self, request, asset_id):
        asset = get_object_or_404(CmsMediaAsset, pk=asset_id)
        if not can_publish_content(request.user):
            raise PermissionDenied("Only an administrator can delete media.")
        if asset.entries.exists() or CmsEntry.objects.filter(blocks__icontains=str(asset.pk)).exists():
            raise ValidationError("This image is still used by content. Remove it there first.")
        file = asset.file
        with transaction.atomic():
            record_admin_audit(actor=request.user, action="cms.media_deleted", target_type="cms_media", target_id=asset.pk)
            asset.delete()
            transaction.on_commit(lambda: file.delete(save=False))
        return Response(status=status.HTTP_204_NO_CONTENT)
