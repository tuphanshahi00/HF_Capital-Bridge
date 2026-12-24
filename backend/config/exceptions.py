"""API error handling: database problems become clear JSON responses instead of opaque 500 pages, and every unexpected error is logged with a reference."""
import logging
import uuid

from django.db import DataError, IntegrityError, InterfaceError, OperationalError, ProgrammingError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_handler

logger = logging.getLogger("capital_bridge.api")


def _body(code: str, detail: str, ref: str) -> dict:
    return {"code": code, "detail": detail, "ref": ref}


def api_exception_handler(exc, context):
    response = drf_handler(exc, context)
    if response is not None:
        return response
    ref = uuid.uuid4().hex[:8]
    request = context.get("request")
    where = f"{getattr(request, 'method', '?')} {getattr(request, 'path', '?')}"
    if isinstance(exc, DataError):
        logger.warning("[%s] %s: value rejected by the database: %s", ref, where, exc)
        return Response(_body("value_out_of_range", "One of the values is too long or too large to store. Shorten it and try again.", ref), status=status.HTTP_400_BAD_REQUEST)
    if isinstance(exc, IntegrityError):
        logger.warning("[%s] %s: integrity error: %s", ref, where, exc)
        return Response(_body("conflict", "That change conflicts with existing data (for example a duplicate). Reload and try again.", ref), status=status.HTTP_409_CONFLICT)
    if isinstance(exc, ProgrammingError):
        logger.error("[%s] %s: database schema mismatch, run `python manage.py migrate`: %s", ref, where, exc, exc_info=exc)
        return Response(_body("database_schema_outdated", "The database is out of date for this version of the app. Run `python manage.py migrate` on the backend.", ref), status=status.HTTP_503_SERVICE_UNAVAILABLE)
    if isinstance(exc, (OperationalError, InterfaceError)):
        logger.error("[%s] %s: database unreachable: %s", ref, where, exc, exc_info=exc)
        return Response(_body("database_unavailable", "The database could not be reached. Check DATABASE_URL and your network, then retry.", ref), status=status.HTTP_503_SERVICE_UNAVAILABLE)
    logger.error("[%s] %s: unhandled %s", ref, where, type(exc).__name__, exc_info=exc)
    return Response(_body("server_error", f"Something went wrong on our side (ref {ref}).", ref), status=status.HTTP_500_INTERNAL_SERVER_ERROR)
