"""Low-information liveness and readiness probes for orchestration/monitoring."""
from uuid import uuid4

from django.core.cache import cache
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def live(_request):
    """Process liveness only; deliberately does not query the database."""
    return JsonResponse({"status": "ok"})


@require_GET
def ready(_request):
    """Readiness probe. Returns no exception details or configuration secrets."""
    dependencies = {"database": "available", "cache": "available"}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        dependencies["database"] = "unavailable"

    # Redis is mandatory in production because it backs distributed throttling.
    # The local and test settings use an isolated LocMemCache, so the same probe
    # can safely be used in every environment without exposing backend errors.
    cache_key = f"health:ready:{uuid4().hex}"
    try:
        cache.set(cache_key, "ok", timeout=5)
        if cache.get(cache_key) != "ok":
            dependencies["cache"] = "unavailable"
    except Exception:  # cache backends expose different operational exceptions
        dependencies["cache"] = "unavailable"
    finally:
        try:
            cache.delete(cache_key)
        except Exception:
            # A failed cleanup of a short-lived probe key must not mask readiness.
            pass

    ready = all(value == "available" for value in dependencies.values())
    return JsonResponse(
        {"status": "ok" if ready else "not_ready", **dependencies},
        status=200 if ready else 503,
    )
