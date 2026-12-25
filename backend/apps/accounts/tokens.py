from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .emails import password_reset_email, verification_email
from .models import EmailVerificationToken, User


logger = logging.getLogger("apps.accounts.email")


class EmailDeliveryError(Exception):
    """Raised when the mail server did not accept a message. `reason` is safe to show to the user."""

    def __init__(self, reason: str, *, technical: str = ""):
        super().__init__(reason)
        self.reason = reason
        self.technical = technical


def mask_email(address: str) -> str:
    local, _, domain = address.partition("@")
    return f"{local[:1]}{'*' * max(1, min(len(local) - 1, 6))}@{domain}"


def delivery_channel() -> str:
    """`smtp` when messages leave the server, `console` when they are only printed to the backend log."""
    return "smtp" if settings.EMAIL_BACKEND.endswith("smtp.EmailBackend") else "console"


def send_account_email(*, subject: str, text: str, html: str, recipient: str) -> dict:
    """Send one message and report what really happened. Raises EmailDeliveryError on failure.

    A successful SMTP hand-off means the mail server accepted the message; it cannot prove inbox placement.
    """
    import smtplib
    import socket

    from django.core.mail import EmailMultiAlternatives

    message = EmailMultiAlternatives(subject=subject, body=text, from_email=settings.DEFAULT_FROM_EMAIL, to=[recipient])
    message.attach_alternative(html, "text/html")
    try:
        accepted = message.send(fail_silently=False)
    except smtplib.SMTPRecipientsRefused as exc:
        logger.warning("Mail server refused recipient %s: %s", recipient, exc)
        raise EmailDeliveryError("The mail server rejected this address. Check it for typos.", technical=str(exc)) from exc
    except smtplib.SMTPAuthenticationError as exc:
        logger.error("SMTP login failed: the sender credentials in .env are wrong or revoked.")
        raise EmailDeliveryError("Our email service is misconfigured right now. Please try again later.", technical="SMTP authentication failed") from exc
    except (smtplib.SMTPException, socket.timeout, TimeoutError, ConnectionError, OSError) as exc:
        logger.error("Account email delivery failed (%s).", type(exc).__name__)
        raise EmailDeliveryError("We couldn't reach the email service. Please try again in a minute.", technical=f"{type(exc).__name__}: {exc}") from exc
    if accepted != 1:
        logger.error("Email backend accepted %s of 1 messages.", accepted)
        raise EmailDeliveryError("The email service did not accept the message. Please try again.")
    return {"channel": delivery_channel(), "to": mask_email(recipient)}


def _digest(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@transaction.atomic
def issue_email_verification(user: User) -> dict:
    """Create a fresh 10-minute code, email it, and return the delivery report. Raises EmailDeliveryError (rolling everything back) if the mail server does not accept it."""
    # Serialize resends for this account so concurrent requests cannot leave
    # multiple unconsumed verification tokens valid at the same time.
    user = User.objects.select_for_update(of=("self",)).get(pk=user.pk)
    raw_token = f"{secrets.randbelow(900000) + 100000:06d}"
    EmailVerificationToken.objects.filter(user=user, consumed_at__isnull=True).delete()
    EmailVerificationToken.objects.create(
        user=user,
        token_hash=_digest(raw_token),
        expires_at=timezone.now() + timedelta(minutes=10),
    )
    subject, text, html = verification_email(code=raw_token, name=user.display_name)
    report = send_account_email(subject=subject, text=text, html=html, recipient=user.email)
    return report


MAX_VERIFY_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 60


@transaction.atomic
def consume_email_verification(email: str, raw_token: str) -> tuple[User | None, str]:
    """Return (user, status). Status is ok, invalid or locked. Five wrong codes lock the code out and force a resend."""
    from django.core.cache import cache

    user = User.objects.select_for_update(of=("self",)).filter(email=email, is_active=True).first()
    if user is None or user.email_verified_at is not None:
        return None, "invalid"
    key = f"verify-attempts:{user.pk}"
    if (cache.get(key) or 0) >= MAX_VERIFY_ATTEMPTS:
        return None, "locked"
    now = timezone.now()
    token = (
        EmailVerificationToken.objects.select_for_update(of=("self",))
        .filter(user=user, token_hash=_digest(raw_token), consumed_at__isnull=True, expires_at__gt=now)
        .first()
    )
    if token is None:
        tries = (cache.get(key) or 0) + 1
        cache.set(key, tries, timeout=900)
        if tries >= MAX_VERIFY_ATTEMPTS:
            EmailVerificationToken.objects.filter(user=user, consumed_at__isnull=True).delete()
            return None, "locked"
        return None, "invalid"
    token.consumed_at = now
    token.save(update_fields=["consumed_at"])
    user.email_verified_at = now
    user.save(update_fields=["email_verified_at"])
    EmailVerificationToken.objects.filter(user=user, consumed_at__isnull=True).delete()
    cache.delete(key)
    return user, "ok"


def reset_verify_attempts(user: User) -> None:
    from django.core.cache import cache

    cache.delete(f"verify-attempts:{user.pk}")


def issue_password_reset(user: User) -> dict:
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    reset_url = (
        f"{settings.FRONTEND_BASE_URL.rstrip('/')}{settings.PASSWORD_RESET_FRONTEND_PATH}"
        f"?{urlencode({'uid': uid, 'token': token})}"
    )
    subject, text, html = password_reset_email(url=reset_url, minutes=settings.PASSWORD_RESET_TIMEOUT // 60)
    return send_account_email(subject=subject, text=text, html=html, recipient=user.email)
