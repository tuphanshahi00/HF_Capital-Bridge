from io import StringIO

from django.core.management import call_command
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

    def test_readiness_endpoint_reports_database_available(self):
        response = self.client.get(reverse("health-ready"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "available"})


class DatabaseConnectionCommandTests(TestCase):
    def test_command_refuses_sqlite_as_a_neon_connection(self):
        output = StringIO()
        with self.assertRaises(CommandError) as raised:
            call_command("check_database_connection", stdout=output)
        self.assertIn("not PostgreSQL", str(raised.exception))


from django.http import HttpResponse
from django.test import SimpleTestCase, RequestFactory
from .middleware import ResponseTimingMiddleware


class ResponseTimingTests(SimpleTestCase):
    def test_timing_header(self):
        middleware = ResponseTimingMiddleware(lambda request: HttpResponse("ok"))
        response = middleware(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Server-Timing"].startswith("app;dur="))
