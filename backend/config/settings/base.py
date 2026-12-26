"""Shared Django settings. Environment-specific settings import this module."""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

import dj_database_url
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = BASE_DIR.parent
load_dotenv(REPOSITORY_ROOT / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def env_csv(name: str, default: str = "") -> list[str]:
    return [part.strip() for part in os.getenv(name, default).split(",") if part.strip()]


DJANGO_ENV = os.getenv("DJANGO_ENV", "development").strip().lower()
KYC_PROVIDER_ENABLED = os.getenv("KYC_PROVIDER_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
DEBUG = env_bool("DEBUG", default=False)
SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY or SECRET_KEY.startswith("replace-this"):
    raise ImproperlyConfigured(
        "Set SECRET_KEY in the environment or .env. Generate one with "
        "django.core.management.utils.get_random_secret_key()."
    )

ALLOWED_HOSTS = env_csv("ALLOWED_HOSTS", "127.0.0.1,localhost")
CSRF_TRUSTED_ORIGINS = env_csv("CSRF_TRUSTED_ORIGINS")
CORS_ALLOWED_ORIGINS = env_csv("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "apps.core",
    "apps.accounts",
    "apps.organizations",
    "apps.campaigns",
    "apps.finance",
    "apps.payments",
    "apps.community",
    "apps.fulfilment",
    "apps.adminops",
    "apps.cms",
    "apps.messaging",
]

MIDDLEWARE = [
    "apps.core.middleware.ResponseTimingMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Neon/PostgreSQL is the intended shared and production database.
# DATABASE_URL is the app runtime endpoint (pooled recommended for web traffic).
# DATABASE_MIGRATION_URL is the direct endpoint used for schema changes.
# SQLite is only a local convenience fallback when DATABASE_URL is absent.
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DATABASE_MIGRATION_URL = os.getenv("DATABASE_MIGRATION_URL", "").strip()
MIGRATION_DATABASE_CONFIGURATION_ERROR = ""
raw_neon_connection_mode = os.getenv("NEON_CONNECTION_MODE", "").strip().lower()
if raw_neon_connection_mode:
    NEON_CONNECTION_MODE = raw_neon_connection_mode
elif DATABASE_URL:
    # Backward-compatible auto-detection for existing .env files.
    NEON_CONNECTION_MODE = "pooled" if "-pooler" in (urlparse(DATABASE_URL).hostname or "") else "direct"
else:
    NEON_CONNECTION_MODE = "pooled"
if NEON_CONNECTION_MODE not in {"direct", "pooled"}:
    raise ImproperlyConfigured("NEON_CONNECTION_MODE must be either 'direct' or 'pooled'.")

def parse_postgres_database(url: str, setting_name: str, *, pooled: bool) -> dict:
    parsed_host = urlparse(url).hostname or ""
    host_is_pooled = "-pooler" in parsed_host
    if host_is_pooled != pooled:
        required_kind = "pooled (-pooler hostname)" if pooled else "direct (no -pooler hostname)"
        raise ImproperlyConfigured(f"{setting_name} must use a {required_kind} Neon URL matching its configuration.")
    database = dj_database_url.parse(
        url,
        conn_max_age=int(os.getenv("DB_CONN_MAX_AGE", "60")),  # reuse connections: a fresh TLS handshake to a remote DB costs 100-300 ms per request
        conn_health_checks=True,
        ssl_require=True,
    )
    if database.get("ENGINE") != "django.db.backends.postgresql":
        raise ImproperlyConfigured(f"{setting_name} must use PostgreSQL (postgresql:// or postgres://).")
    database["DISABLE_SERVER_SIDE_CURSORS"] = pooled
    return database

if DATABASE_URL:
    try:
        DATABASES = {
            "default": parse_postgres_database(
                DATABASE_URL, "DATABASE_URL", pooled=(NEON_CONNECTION_MODE == "pooled")
            )
        }
        # Migration connectivity is deliberately independent from the app
        # runtime connection. A bad/missing migration URL must not prevent the
        # web app or local setup checks from starting. The Neon helper command
        # validates this alias before it ever plans/applies schema changes.
        if DATABASE_MIGRATION_URL:
            try:
                DATABASES["migrations"] = parse_postgres_database(
                    DATABASE_MIGRATION_URL, "DATABASE_MIGRATION_URL", pooled=False
                )
            except ImproperlyConfigured as exc:
                MIGRATION_DATABASE_CONFIGURATION_ERROR = str(exc)
        elif NEON_CONNECTION_MODE == "direct":
            # A single direct URL can serve both app queries and migrations in
            # low-volume development. Prefer two URLs for a deployed web app.
            DATABASES["migrations"] = DATABASES["default"].copy()
        # In pooled mode, no migration alias is configured unless a valid
        # direct URL is supplied. Never run schema migrations through PgBouncer.
    except (ValueError, TypeError) as exc:
        raise ImproperlyConfigured("DATABASE_URL / DATABASE_MIGRATION_URL is invalid; review the URL format.") from exc
else:
    if DJANGO_ENV == "production":
        raise ImproperlyConfigured("DATABASE_URL must be configured for production; SQLite fallback is disabled.")
    if DATABASE_MIGRATION_URL:
        raise ImproperlyConfigured("DATABASE_MIGRATION_URL cannot be used without DATABASE_URL.")
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "local-development.sqlite3",
        }
    }

PAYMENT_MOCK_WEBHOOK_SECRET = os.getenv("PAYMENT_MOCK_WEBHOOK_SECRET", "")
PAYMENT_MINIMUM_AMOUNT_NPR = os.getenv("PAYMENT_MINIMUM_AMOUNT_NPR", "10.00")
PAYMENT_MAXIMUM_AMOUNT_NPR = os.getenv("PAYMENT_MAXIMUM_AMOUNT_NPR", "")

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kathmandu"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Uploaded campaign media/evidence is not mounted under a public URL.
# Production deployments should point storage to a private object-storage bucket.
MEDIA_ROOT = BASE_DIR / "private-media"
# Fernet key for encrypted reward shipping addresses and supporter survey answers.
# Required before private fulfilment data is accepted; never expose to the browser.
PRIVATE_DATA_ENCRYPTION_KEY = os.getenv("PRIVATE_DATA_ENCRYPTION_KEY", "").strip()
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Browser session baseline. Production must use HTTPS and the secure flags below.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = DJANGO_ENV == "production"
CSRF_COOKIE_SECURE = DJANGO_ENV == "production"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", default=False)
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False)
SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", default=False)

# Do not enable proxy SSL header trust until the trusted reverse proxy is known/configured.
if env_bool("SECURE_PROXY_SSL_HEADER_ENABLED", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "config.exceptions.api_exception_handler",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "message_send": "30/min",
        "login": os.getenv("AUTH_LOGIN_RATE", "5/min"),
        "register": os.getenv("AUTH_REGISTER_RATE", "5/hour"),
        "email_verification": os.getenv("AUTH_EMAIL_VERIFICATION_RATE", "5/hour"),
        "email_verification_attempt": os.getenv("AUTH_EMAIL_VERIFY_ATTEMPT_RATE", "30/hour"),
        "availability": os.getenv("AUTH_AVAILABILITY_RATE", "60/min"),
        "password_reset": os.getenv("AUTH_PASSWORD_RESET_RATE", "5/hour"),
        "organization_invite": os.getenv("ORG_INVITATION_RATE", "10/hour"),
        "campaign_media_upload": os.getenv("CAMPAIGN_MEDIA_UPLOAD_RATE", "30/hour"),
        "avatar_upload": os.getenv("AVATAR_UPLOAD_RATE", "20/hour"),
        "cms_write": os.getenv("CMS_WRITE_RATE", "240/hour"),
        "cms_media_upload": os.getenv("CMS_MEDIA_UPLOAD_RATE", "60/hour"),
        "campaign_evidence_upload": os.getenv("CAMPAIGN_EVIDENCE_UPLOAD_RATE", "10/hour"),
        "organization_evidence_upload": os.getenv("ORG_EVIDENCE_UPLOAD_RATE", "10/hour"),
        "finance_donation": os.getenv("FINANCE_DONATION_RATE", "10/hour"),
        "finance_refund": os.getenv("FINANCE_REFUND_RATE", "5/hour"),
        "finance_payout": os.getenv("FINANCE_PAYOUT_RATE", "3/hour"),
        "finance_reconciliation": os.getenv("FINANCE_RECONCILIATION_RATE", "5/hour"),
        "payment_quote": os.getenv("PAYMENT_QUOTE_RATE", "10/hour"),
        "payment_initiate": os.getenv("PAYMENT_INITIATE_RATE", "5/hour"),
        "community_follow": os.getenv("COMMUNITY_FOLLOW_RATE", "30/hour"),
        "community_comment": os.getenv("COMMUNITY_COMMENT_RATE", "20/hour"),
        "community_comment_report": os.getenv("COMMUNITY_COMMENT_REPORT_RATE", "10/hour"),
        "community_poll": os.getenv("COMMUNITY_POLL_RATE", "10/hour"),
        "community_poll_vote": os.getenv("COMMUNITY_POLL_VOTE_RATE", "20/hour"),
        "fulfilment_survey": os.getenv("FULFILMENT_SURVEY_RATE", "20/hour"),
    },
}

FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://127.0.0.1:5173").rstrip("/")
# Set to "/#/reset-password" for a hash-routed SPA, or "/reset-password" for history routing.
PASSWORD_RESET_FRONTEND_PATH = os.getenv("PASSWORD_RESET_FRONTEND_PATH", "/reset-password")
if not PASSWORD_RESET_FRONTEND_PATH.startswith("/") or "?" in PASSWORD_RESET_FRONTEND_PATH or "//" in PASSWORD_RESET_FRONTEND_PATH:
    raise ImproperlyConfigured("PASSWORD_RESET_FRONTEND_PATH must be a local path without a query string.")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "no-reply@capitalbridge.local")
EMAIL_HOST = os.getenv("EMAIL_HOST", "").strip()
# Use SMTP when a host is configured (or in production); otherwise local
# development defaults to console output so verification can be tested offline.
DEFAULT_EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
    if EMAIL_HOST or DJANGO_ENV == "production"
    else "django.core.mail.backends.console.EmailBackend"
)
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", DEFAULT_EMAIL_BACKEND).strip()
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", default=True)
EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", default=False)
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "10"))
if EMAIL_USE_TLS and EMAIL_USE_SSL:
    raise ImproperlyConfigured("EMAIL_USE_TLS and EMAIL_USE_SSL cannot both be enabled.")
if EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend" and not EMAIL_HOST:
    raise ImproperlyConfigured("EMAIL_HOST is required when EMAIL_BACKEND uses SMTP.")
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "3600"))
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"  # reads sessions from cache, writes through to the DB
SESSION_COOKIE_AGE = int(os.getenv("SESSION_COOKIE_AGE", "1209600"))
SESSION_EXPIRE_AT_BROWSER_CLOSE = env_bool("SESSION_EXPIRE_AT_BROWSER_CLOSE", default=False)

if DJANGO_ENV == "production" and EMAIL_BACKEND != "django.core.mail.backends.smtp.EmailBackend":
    raise ImproperlyConfigured("Production email delivery must use a configured SMTP backend.")
if DJANGO_ENV == "production" and (not EMAIL_HOST or not EMAIL_HOST_USER or not EMAIL_HOST_PASSWORD):
    raise ImproperlyConfigured("Configure EMAIL_HOST, EMAIL_HOST_USER and EMAIL_HOST_PASSWORD in production.")
REDIS_URL = os.getenv("REDIS_URL", "").strip()
if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
            "TIMEOUT": 300,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "capital-bridge-local",
        }
    }
if DJANGO_ENV == "production" and not REDIS_URL:
    raise ImproperlyConfigured("Configure REDIS_URL for shared production API throttling/session-adjacent cache use.")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django": {"handlers": ["console"], "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"), "propagate": False},
        "apps": {"handlers": ["console"], "level": os.getenv("APP_LOG_LEVEL", "INFO"), "propagate": False},
    },
}

# Mobile push notifications through the Expo push service (set False to switch off)
PUSH_ENABLED = env_bool("PUSH_ENABLED", default=True)

# When on, "Publish" lists a project immediately (payments stay disabled; staff can hide it).
# Projects go to the admin review queue and are published when an admin approves them.
CAMPAIGN_INSTANT_PUBLISH = os.getenv("CAMPAIGN_INSTANT_PUBLISH", "False").strip().lower() in ("1", "true", "yes", "on")
# Turn on once an identity-verification provider is available to creators.
CAMPAIGN_REQUIRE_CREATOR_KYC = os.getenv("CAMPAIGN_REQUIRE_CREATOR_KYC", "False").strip().lower() in ("1", "true", "yes", "on")
