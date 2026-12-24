"""Local development settings; never use this module for production."""
import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

if os.getenv("DJANGO_ENV", "development").strip().lower() == "production":
    raise ImproperlyConfigured("Use config.settings.production when DJANGO_ENV=production.")

DEBUG = True
