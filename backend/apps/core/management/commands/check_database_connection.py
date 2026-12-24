"""Verify a configured PostgreSQL database connection without exposing secrets."""
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connections
from django.conf import settings


class Command(BaseCommand):
    help = "Check that a configured database alias is PostgreSQL and reachable."

    def add_arguments(self, parser):
        parser.add_argument("--database", default="default", help="Database alias to check (default or migrations).")

    def handle(self, *args, **options):
        alias = options["database"]
        if alias not in connections.databases:
            detail = getattr(settings, "MIGRATION_DATABASE_CONFIGURATION_ERROR", "")
            if detail:
                raise CommandError(
                    f"Migration database is not configured: {detail} "
                    "Set DATABASE_MIGRATION_URL to the direct (non-pooled) Neon URL in the root .env."
                )
            raise CommandError(
                f"Database alias '{alias}' is not configured. For Neon migrations, set "
                "DATABASE_MIGRATION_URL to the direct (non-pooled) connection URL in the root .env."
            )
        connection = connections[alias]
        if connection.vendor != "postgresql":
            raise CommandError(
                f"Database alias '{alias}' is not PostgreSQL. Set the appropriate Neon "
                "connection URL in the repository-root .env, then retry."
            )

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT current_database(), current_user, current_schema(), "
                    "current_setting('server_version')"
                )
                database_name, database_user, schema_name, server_version = cursor.fetchone()
        except DatabaseError as exc:
            raise CommandError(
                f"Could not connect using database alias '{alias}'. Check that the Neon compute "
                "is available, the connection URL is copied exactly, the role/password are valid, "
                "network access is allowed, and SSL is enabled. The connection string has not "
                "been printed for security."
            ) from exc

        self.stdout.write(self.style.SUCCESS(f"PostgreSQL connection ({alias}): OK"))
        self.stdout.write(f"Database: {database_name}")
        self.stdout.write(f"Role: {database_user}")
        self.stdout.write(f"Schema: {schema_name}")
        self.stdout.write(f"Server version: {server_version}")
