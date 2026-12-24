"""One-shot health report for a local or deployed setup: database, migrations, email, URLs, admin."""
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor


class Command(BaseCommand):
    help = "Check database connectivity, pending migrations, email delivery mode, frontend URL and admin accounts."

    def handle(self, *args, **opts):
        ok = lambda m: self.stdout.write(self.style.SUCCESS(f"  OK    {m}"))  # noqa: E731
        warn = lambda m: self.stdout.write(self.style.WARNING(f"  WARN  {m}"))  # noqa: E731
        bad = lambda m: self.stdout.write(self.style.ERROR(f"  FAIL  {m}"))  # noqa: E731
        self.stdout.write("Capital Bridge doctor")
        try:
            connection.ensure_connection()
            ok(f"database reachable ({connection.vendor}, conn_max_age={connection.settings_dict.get('CONN_MAX_AGE')})")
            if connection.vendor == "postgresql" and not connection.settings_dict.get("CONN_MAX_AGE"):
                warn("DB_CONN_MAX_AGE is 0: every request opens a new connection. Set DB_CONN_MAX_AGE=60 in .env")
        except DatabaseError as exc:
            bad(f"database unreachable: {exc}")
            return
        pending = MigrationExecutor(connection).migration_plan(MigrationExecutor(connection).loader.graph.leaf_nodes())
        if pending:
            bad(f"{len(pending)} migration(s) not applied: run  python manage.py migrate")
        else:
            ok("all migrations applied")
        if settings.EMAIL_BACKEND.endswith("smtp.EmailBackend"):
            ok(f"email: SMTP {settings.EMAIL_HOST}:{settings.EMAIL_PORT} (verify with: python manage.py test_account_email you@gmail.com)")
            if not (settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD):
                bad("SMTP user or password is empty")
        else:
            warn("email: console mode. Codes and reset links print in this terminal and are NOT sent to inboxes. See backend/EMAIL_SETUP.md")
        base = settings.FRONTEND_BASE_URL
        (warn if "127.0.0.1" in base or "localhost" in base else ok)(f"FRONTEND_BASE_URL = {base} (reset links in emails use this; set your public URL if others open them)")
        from apps.accounts.models import User
        admins = User.objects.filter(is_superuser=True, is_active=True).count()
        (ok if admins else warn)(f"{admins} active administrator(s)" + ("" if admins else ": run  python manage.py create_admin --email you@example.com"))
