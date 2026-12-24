"""Strict file inspection helpers for campaign media and private evidence uploads."""
from __future__ import annotations

import hashlib
from pathlib import PurePath

from django.utils.text import get_valid_filename
from rest_framework import serializers

IMAGE_SIGNATURES = {
    "image/jpeg": lambda head: head.startswith(b"\xff\xd8\xff"),
    "image/png": lambda head: head.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/webp": lambda head: head.startswith(b"RIFF") and head[8:12] == b"WEBP",
}
VIDEO_SIGNATURES = {
    "video/mp4": lambda head: len(head) >= 12 and head[4:8] == b"ftyp" and head[8:12] != b"qt  ",
    "video/quicktime": lambda head: len(head) >= 12 and head[4:8] == b"ftyp" and head[8:12] == b"qt  ",
    "video/webm": lambda head: head.startswith(b"\x1a\x45\xdf\xa3"),
}
EVIDENCE_SIGNATURES = {
    **IMAGE_SIGNATURES,
    "application/pdf": lambda head: head.startswith(b"%PDF-"),
}


def inspect_campaign_upload(uploaded_file, *, purpose: str):
    """Validate magic bytes, declared MIME, size and hash; reset stream for storage."""
    if uploaded_file is None:
        raise serializers.ValidationError("Choose a file to upload.")

    max_size = 100 * 1024 * 1024 if purpose == "video" else (15 * 1024 * 1024 if purpose == "evidence" else 10 * 1024 * 1024)
    if uploaded_file.size <= 0:
        raise serializers.ValidationError("The uploaded file is empty.")
    if uploaded_file.size > max_size:
        raise serializers.ValidationError(f"File exceeds the {max_size // (1024 * 1024)} MB upload limit.")

    declared_type = (getattr(uploaded_file, "content_type", "") or "").lower().split(";", 1)[0].strip()
    signatures = VIDEO_SIGNATURES if purpose == "video" else EVIDENCE_SIGNATURES if purpose == "evidence" else IMAGE_SIGNATURES
    try:
        uploaded_file.seek(0)
        head = uploaded_file.read(32)
        uploaded_file.seek(0)
    except (AttributeError, OSError):
        raise serializers.ValidationError("The uploaded file could not be inspected.")

    detected_type = next((mime for mime, check in signatures.items() if check(head)), None)
    if not detected_type:
        raise serializers.ValidationError("The file contents do not match an allowed image, video or document format.")
    if declared_type and declared_type not in {detected_type, "application/octet-stream"}:
        raise serializers.ValidationError("The declared file type does not match the file contents.")

    extension = PurePath(getattr(uploaded_file, "name", "upload")).suffix.lower()
    allowed_extensions = {
        "image/jpeg": {".jpg", ".jpeg"},
        "image/png": {".png"},
        "image/webp": {".webp"},
        "video/mp4": {".mp4"},
        "video/quicktime": {".mov"},
        "video/webm": {".webm"},
        "application/pdf": {".pdf"},
    }
    if extension not in allowed_extensions.get(detected_type, set()):
        raise serializers.ValidationError("The file extension does not match the detected file type.")

    digest = hashlib.sha256()
    uploaded_file.seek(0)
    for chunk in uploaded_file.chunks():
        digest.update(chunk)
    uploaded_file.seek(0)

    safe_name = get_valid_filename(PurePath(getattr(uploaded_file, "name", "upload")).name)[:255] or "upload"
    return {
        "mime_type": detected_type,
        "file_size": uploaded_file.size,
        "sha256": digest.hexdigest(),
        "original_filename": safe_name,
    }
