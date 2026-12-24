"""Low-information liveness and readiness probes for orchestration/monitoring."""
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
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse(
            {"status": "not_ready", "database": "unavailable"},
            status=503,
        )
    return JsonResponse({"status": "ok", "database": "available"})
