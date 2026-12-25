import os

from django.core.wsgi import get_wsgi_application

_default_settings = (
    "config.settings.production"
    if os.getenv("DJANGO_ENV", "development").strip().lower() == "production"
    else "config.settings.development"
)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", _default_settings)
application = get_wsgi_application()
