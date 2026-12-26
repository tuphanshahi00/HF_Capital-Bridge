"""Isolated test settings: tests never write to the configured Neon database."""
from .development import *  # noqa: F403,F401

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Keep tests quick while still exercising Django's password-hashing API.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.PBKDF2PasswordHasher"]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Rate-limit state is held in cache. Give the test suite its own cache so
# registration attempts in one test cannot consume another test's allowance.
# High test-only limits still exercise ScopedRateThrottle without weakening
# the real development or production limits configured in base.py.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "capital-bridge-isolated-tests",
    }
}

REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_THROTTLE_RATES": {
        **REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],  # noqa: F405
        "login": "1000/min",
        "register": "1000/min",
        "email_verification": "1000/min",
        "password_reset": "1000/min",
        "organization_invite": "1000/min",
    },
}

ADMIN_CACHE_SECONDS = 0  # tests expect live counts

CAMPAIGN_REQUIRE_CREATOR_KYC = True
CAMPAIGN_INSTANT_PUBLISH = False  # instant publishing has its own tests
