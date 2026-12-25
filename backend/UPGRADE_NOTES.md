# Backend setup notes

The backend is part of the full Capital Bridge repository; the React frontend is in `frontend/`.

Use the repository-root instructions in `README.md` and `INSTALL-WINDOWS.md` for first-time setup. The supported backend dependencies are listed in `backend/requirements.txt`. On Windows, `scripts/setup-windows.ps1` creates the project virtual environment at `.venv/`, installs the dependencies, initializes the root `.env` from `.env.example`, and runs isolated checks.

## Local configuration

- Keep the populated `.env` at the repository root, beside `backend/` and `frontend/`.
- Leave `DATABASE_URL` and `DATABASE_MIGRATION_URL` empty for the local SQLite fallback.
- The default local email backend is the console backend; messages appear in the backend terminal and are not delivered to an inbox. See `backend/EMAIL_SETUP.md` for optional SMTP setup.
- Generate a fresh Django secret key locally. Never commit or share `.env` or SMTP/database credentials.

## Database safety

The test settings use an in-memory SQLite database. Use `scripts/prepare-database-foundation-windows.ps1` to inspect migration changes without contacting Neon. Read `docs/NEON_SETUP.md` before connecting to a shared database. Never apply migrations to production as part of local setup.

## Scope

The backend includes authentication, organizations, campaigns, finance, payment infrastructure, community, fulfilment, admin operations, and CMS applications. A model, endpoint, or UI screen existing in source does not by itself prove that its full workflow is complete or production-ready; verify with automated tests and an end-to-end smoke test.
