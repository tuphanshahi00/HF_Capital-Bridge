"""Safe management of database-backed Django authentication sessions.

Public session identifiers are HMACs of Django session keys. Raw session keys
are bearer credentials and must never be returned to the browser.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from typing import Any

from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.utils.module_loading import import_string

_SESSION_ID_RE = re.compile(r"^[a-f0-9]{64}$")
_SUPPORTED_ENGINES = {
    "django.contrib.sessions.backends.db",
    "django.contrib.sessions.backends.cached_db",
}


class SessionManagementUnavailable(Exception):
    """Raised when the configured session backend cannot be enumerated safely."""


def ensure_supported_session_backend() -> None:
    engine = getattr(settings, "SESSION_ENGINE", "django.contrib.sessions.backends.db")
    if engine not in _SUPPORTED_ENGINES:
        raise SessionManagementUnavailable(
            "Active session management requires Django's database-backed session engine."
        )


def public_session_id(session_key: str) -> str:
    """Return an opaque, non-bearer identifier for a session key."""
    secret = str(settings.SECRET_KEY).encode("utf-8")
    message = b"capital-bridge:account-session:v1:" + str(session_key).encode("utf-8")
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def _session_auth_hashes(user) -> tuple[str, ...]:
    hashes = [user.get_session_auth_hash()]
    fallback_getter = getattr(user, "get_session_auth_fallback_hash", None)
    if callable(fallback_getter):
        hashes.extend(list(fallback_getter()))
    return tuple(value for value in hashes if value)


def _belongs_to_active_user(session: Session, user) -> bool:
    try:
        data: dict[str, Any] = session.get_decoded()
    except Exception:
        # Ignore expired/corrupt session payloads rather than failing the list.
        return False
    if not isinstance(data, dict) or str(data.get("_auth_user_id", "")) != str(user.pk):
        return False
    stored_hash = data.get("_auth_user_hash")
    if not isinstance(stored_hash, str) or not stored_hash:
        return False
    return any(constant_time_compare(stored_hash, expected) for expected in _session_auth_hashes(user))


def list_active_user_sessions(user, current_session_key: str | None = None) -> list[dict[str, Any]]:
    """List valid, unexpired sessions belonging to one user only."""
    ensure_supported_session_backend()
    now = timezone.now()
    current_key = current_session_key or ""
    result: list[dict[str, Any]] = []
    queryset = Session.objects.filter(expire_date__gt=now).only(
        "session_key", "session_data", "expire_date"
    )
    for session in queryset.iterator(chunk_size=200):
        if not _belongs_to_active_user(session, user):
            continue
        is_current = bool(current_key) and constant_time_compare(session.session_key, current_key)
        result.append({
            "id": public_session_id(session.session_key),
            "device_name": "This device" if is_current else "Signed-in session",
            "is_current": is_current,
            "expires_at": session.expire_date.isoformat(),
        })
    result.sort(key=lambda item: (not item["is_current"], item["expires_at"]))
    return result


def revoke_user_session(user, opaque_session_id: str, current_session_key: str | None = None) -> str:
    """Revoke one of the caller's sessions; return 'revoked', 'current' or 'not_found'."""
    ensure_supported_session_backend()
    if not isinstance(opaque_session_id, str) or not _SESSION_ID_RE.fullmatch(opaque_session_id):
        return "not_found"
    now = timezone.now()
    queryset = Session.objects.filter(expire_date__gt=now).only(
        "session_key", "session_data", "expire_date"
    )
    for session in queryset.iterator(chunk_size=200):
        if not constant_time_compare(public_session_id(session.session_key), opaque_session_id):
            continue
        if not _belongs_to_active_user(session, user):
            return "not_found"
        if current_session_key and constant_time_compare(session.session_key, current_session_key):
            return "current"
        # Lock only the matching row, then re-check ownership before deletion.
        with transaction.atomic():
            locked = Session.objects.select_for_update(of=("self",)).filter(
                session_key=session.session_key, expire_date__gt=timezone.now()
            ).first()
            if locked is None or not _belongs_to_active_user(locked, user):
                return "not_found"
            store_class = import_string(f"{settings.SESSION_ENGINE}.SessionStore")
            store_class(session_key=locked.session_key).delete(locked.session_key)
        return "revoked"
    return "not_found"
