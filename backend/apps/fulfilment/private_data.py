"""Authenticated field-level encryption for reward shipping/survey data."""
import json

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError


def _fernet():
    key = str(getattr(settings, "PRIVATE_DATA_ENCRYPTION_KEY", "") or "").strip()
    if not key:
        raise ImproperlyConfigured(
            "PRIVATE_DATA_ENCRYPTION_KEY is required before storing or reading shipping/survey data. "
            "Generate a Fernet key and store it only in the backend environment."
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        raise ImproperlyConfigured("PRIVATE_DATA_ENCRYPTION_KEY is not a valid Fernet key.")


def encrypt_private_payload(payload):
    try:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError):
        raise ValidationError("Private data must be valid JSON-compatible content.")
    return _fernet().encrypt(raw)


def decrypt_private_payload(ciphertext):
    if not ciphertext:
        return None
    try:
        raw = _fernet().decrypt(bytes(ciphertext))
        return json.loads(raw.decode("utf-8"))
    except InvalidToken:
        raise ImproperlyConfigured("Stored private fulfilment data could not be decrypted with the configured key.")
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ImproperlyConfigured("Stored private fulfilment data is invalid.")
