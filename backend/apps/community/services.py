from django.utils import timezone

from .models import Notification


def notify_user(*, recipient, kind, title, message, target_path="", dedupe_key):
    """Create an idempotent in-app notification without sending external mail."""
    if recipient is None or not getattr(recipient, "is_active", False):
        return None, False
    if not dedupe_key or len(dedupe_key) > 180:
        raise ValueError("A notification dedupe key of 1–180 characters is required.")
    safe_path = str(target_path or "")
    if safe_path and (
        not safe_path.startswith("/")
        or safe_path.startswith("//")
        or "\\" in safe_path
        or any(ord(char) < 32 for char in safe_path)
    ):
        raise ValueError("Notification targets must be safe, same-site relative paths.")
    notification, created = Notification.objects.get_or_create(
        recipient=recipient,
        dedupe_key=dedupe_key,
        defaults={
            "kind": kind,
            "title": str(title or "Capital Bridge update")[:180],
            "message": str(message or "")[:500],
            "target_path": safe_path[:500],
        },
    )
    if created:
        from django.db import transaction

        from .push import send_push_async

        transaction.on_commit(lambda: send_push_async(notification))
    return notification, created


def notify_campaign_followers(*, campaign, kind, title, message, target_path, event_key):
    from .models import CampaignFollow

    follows = CampaignFollow.objects.filter(
        campaign=campaign,
        notifications_enabled=True,
        user__is_active=True,
    ).select_related("user")
    created = 0
    for follow in follows.iterator():
        _, was_created = notify_user(
            recipient=follow.user,
            kind=kind,
            title=title,
            message=message,
            target_path=target_path,
            dedupe_key=f"{event_key}:{follow.user_id}",
        )
        created += int(was_created)
    return created


def mark_notification_read(notification, *, at=None):
    if notification.read_at is None:
        notification.read_at = at or timezone.now()
        notification.save(update_fields=["read_at"])
    return notification
