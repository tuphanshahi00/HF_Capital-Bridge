from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.db import DatabaseError
from django.http import HttpResponse
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse


class HealthEndpointTests(TestCase):
    def test_health_root_is_a_friendly_liveness_endpoint(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_liveness_endpoint_is_independent_of_database(self):
        response = self.client.get(reverse("health-live"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_readiness_endpoint_reports_database_and_cache_available(self):
        response = self.client.get(reverse("health-ready"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "database": "available", "cache": "available"},
        )

    @patch("apps.core.views.connection.cursor", side_effect=DatabaseError("database unavailable"))
    def test_readiness_endpoint_returns_503_when_database_is_unavailable(self, _cursor):
        response = self.client.get(reverse("health-ready"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "not_ready", "database": "unavailable", "cache": "available"},
        )

    @patch("apps.core.views.cache.set", side_effect=RuntimeError("cache unavailable"))
    def test_readiness_endpoint_returns_503_when_cache_is_unavailable(self, _cache_set):
        response = self.client.get(reverse("health-ready"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"status": "not_ready", "database": "available", "cache": "unavailable"},
        )


class DatabaseConnectionCommandTests(TestCase):
    def test_command_refuses_sqlite_as_a_neon_connection(self):
        output = StringIO()
        with self.assertRaises(CommandError) as raised:
            call_command("check_database_connection", stdout=output)
        self.assertIn("not PostgreSQL", str(raised.exception))


from django.test import RequestFactory, SimpleTestCase
from .middleware import ResponseTimingMiddleware


class ResponseTimingTests(SimpleTestCase):
    def test_timing_header(self):
        middleware = ResponseTimingMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Server-Timing"].startswith("app;dur="))
