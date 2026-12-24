#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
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
