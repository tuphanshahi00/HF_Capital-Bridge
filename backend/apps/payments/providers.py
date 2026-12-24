import hashlib
import hmac
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


class ProviderNotConfigured(Exception):
    pass


class MockSandboxAdapter:
    """Local test adapter only. It never contacts a payment provider or moves money."""
    name = "mock"

    @staticmethod
    def sign(raw_body: bytes) -> str:
        secret = getattr(settings, "PAYMENT_MOCK_WEBHOOK_SECRET", "")
        if not secret:
            raise ImproperlyConfigured("PAYMENT_MOCK_WEBHOOK_SECRET must be set for mock event tests.")
        return hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()

    @classmethod
    def verify(cls, raw_body: bytes, signature: str) -> bool:
        if not signature:
            return False
        try:
            expected = cls.sign(raw_body)
        except ImproperlyConfigured:
            return False
        return hmac.compare_digest(expected, signature)


class ProviderRegistry:
    @staticmethod
    def get(provider: str):
        if provider == "mock":
            if getattr(settings, "DJANGO_ENV", "development") == "production":
                raise ProviderNotConfigured("The mock provider is disabled in production.")
            return MockSandboxAdapter()
        # Never silently fall back to mock for a real provider selection.
        raise ProviderNotConfigured(
            f"{provider!r} is not configured. Official merchant approval, sandbox credentials, "
            "provider-specific callback contracts and settlement documentation are required."
        )
