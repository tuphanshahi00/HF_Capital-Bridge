"""Best-effort mobile push through the Expo push service. Never raises into the request."""
import json
import logging
import threading
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)
EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


def _send(tokens, title, body, data):
    messages = [
        {"to": t, "title": title, "body": body, "sound": "default", "channelId": "default", "priority": "high", "data": data}
        for t in tokens
    ]
    req = urllib.request.Request(
        EXPO_PUSH_URL,
        data=json.dumps(messages).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:  # noqa: S310 - fixed https URL
            payload = json.loads(resp.read().decode() or "{}")
    except Exception:  # network, HTTP or JSON errors must never break the caller
        logger.warning("Expo push request failed", exc_info=True)
        return
    from .models import DeviceToken

    for token, item in zip(tokens, payload.get("data", [])):
        if item.get("status") == "error" and (item.get("details") or {}).get("error") == "DeviceNotRegistered":
            DeviceToken.objects.filter(token=token).delete()


def send_push_async(notification):
    if not getattr(settings, "PUSH_ENABLED", True):
        return
    from .models import DeviceToken

    tokens = list(DeviceToken.objects.filter(user_id=notification.recipient_id).values_list("token", flat=True)[:10])
    if not tokens:
        return
    data = {"notification_id": str(notification.id), "target_path": notification.target_path}
    threading.Thread(target=_send, args=(tokens, notification.title, notification.message, data), daemon=True).start()
