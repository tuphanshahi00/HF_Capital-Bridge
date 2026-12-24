import hashlib
import logging
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from .models import OrganizationInvitation


logger = logging.getLogger("apps.organizations.email")


def _send_invitation_email(*, subject: str, message: str, recipient: str) -> None:
    """Send an invitation without logging its one-time acceptance token."""
    try:
        sent_count = send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        if sent_count != 1:
            logger.error("Email backend did not accept the invitation for recipient %s.", recipient)
    except Exception:
        logger.exception("Organization invitation email delivery failed for recipient %s.", recipient)


def digest_invitation_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_organization_invitation(*, organization, email, role, invited_by):
    raw_token = secrets.token_urlsafe(32)
    now = timezone.now()
    OrganizationInvitation.objects.filter(
        organization=organization,
        email=email,
        accepted_at__isnull=True,
        revoked_at__isnull=True,
    ).update(revoked_at=now)
    invitation = OrganizationInvitation.objects.create(
        organization=organization,
        email=email,
        role=role,
        token_hash=digest_invitation_token(raw_token),
        invited_by=invited_by,
        expires_at=now + timedelta(days=7),
    )
    invite_query = urlencode({"token": raw_token})
    accept_url = f"{settings.FRONTEND_BASE_URL.rstrip('/')}/invitations/accept?{invite_query}"
    message = (
        f"{invited_by.display_name or invited_by.email} invited you to join "
        f"{organization.name} as {role}.\n\n"
        "Sign in or create a Capital Bridge account using this email address, "
        "verify the address, and accept the invitation within 7 days:\n\n"
        f"{accept_url}\n\n"
        "If you were not expecting this invitation, ignore this email."
    )
    transaction.on_commit(
        lambda: _send_invitation_email(
            subject=f"Invitation to join {organization.name} on Capital Bridge",
            message=message,
            recipient=email,
        )
    )
    return invitation
