"""Production settings. Configure a real secret, PostgreSQL, hosts and HTTPS first."""
import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

DEBUG = False
if DJANGO_ENV != "production":  # noqa: F405
    raise ImproperlyConfigured("Set DJANGO_ENV=production before using production settings.")
if not os.getenv("ALLOWED_HOSTS", "").strip():
    raise ImproperlyConfigured("ALLOWED_HOSTS must explicitly contain the production hostnames.")
if not DATABASE_URL:  # noqa: F405
    raise ImproperlyConfigured("DATABASE_URL is required in production.")
if not SECURE_SSL_REDIRECT:  # noqa: F405
    raise ImproperlyConfigured("Enable SECURE_SSL_REDIRECT after confirming HTTPS is configured at the edge.")
if SECURE_HSTS_SECONDS < 1:  # noqa: F405
    raise ImproperlyConfigured("Set SECURE_HSTS_SECONDS after confirming HTTPS and subdomain behavior.")
