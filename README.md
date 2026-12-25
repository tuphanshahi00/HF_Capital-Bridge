# Capital Bridge

Capital Bridge is a React 18 + TypeScript + Vite frontend backed by a Django REST Framework API.

## Prerequisites

- Node.js LTS and npm
- Python 3.12–3.15 on Windows (see `backend/requirements.txt`)
- PostgreSQL/Neon only when using a shared database; local development defaults to SQLite

## First-time setup on Windows

From the repository root in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-windows.ps1
cd frontend
npm ci
```

The setup script creates the backend virtual environment, installs backend dependencies, initializes a local `.env` from `.env.example`, and runs isolated backend checks/tests. It does not apply migrations to Neon.

## Run the application

Open two PowerShell terminals from the repository root.

Backend:

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

Frontend:

```powershell
cd frontend
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` and `/health` to Django at `http://127.0.0.1:8000` by default. Set `VITE_DEV_API_TARGET` in `frontend/.env.local` only if the backend runs elsewhere.

## Verification

```powershell
.\scripts\verify-windows.ps1
```

The verification script installs frontend dependencies from the lockfile, runs the Vite production build, and runs Django checks, migration consistency checks, and tests with the isolated test settings. It does not connect to or migrate Neon.

For Neon connection and migration safety, read `docs/NEON_SETUP.md`. Never run migrations against production as part of local setup.

## Existing functionality and scope notes

- The backend contains authentication, organizations, campaigns, finance, payments infrastructure, community, fulfilment, admin operations, and CMS applications.
- Payment-provider charging is not enabled unless a real provider integration is deliberately configured and reviewed.
- Do not expose `backend/private-media` through public static/media hosting. Keep private evidence protected by backend authorization.
- Legal pages and production policies must be reviewed before launch; this README is not a launch-readiness certification.
