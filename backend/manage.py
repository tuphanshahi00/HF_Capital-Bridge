#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main() -> None:
    # Never let `manage.py test` derive a test database from a developer's
    # DATABASE_URL (which may point at shared Neon infrastructure). Explicitly
    # supplied DJANGO_SETTINGS_MODULE still takes precedence for advanced use.
    if "DJANGO_SETTINGS_MODULE" not in os.environ:
        is_test_run = len(sys.argv) > 1 and sys.argv[1] == "test"
        is_production_runtime = os.getenv("DJANGO_ENV", "development").strip().lower() == "production"
        default_settings = (
            "config.settings.test"
            if is_test_run
            else "config.settings.production"
            if is_production_runtime
            else "config.settings.development"
        )
        os.environ["DJANGO_SETTINGS_MODULE"] = default_settings
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django is not installed in the Python interpreter running this command. "
            "From the repository root, run "
            r"powershell -ExecutionPolicy Bypass -File .\scripts\setup-windows.ps1, "
            r"then run commands with .\.venv\Scripts\python.exe. "
            "Alternatively, activate that environment and run "
            "python -m pip install -r requirements.txt from the backend folder."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
