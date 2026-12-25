# Capital Bridge

Capital Bridge is a React 18 + TypeScript + Vite frontend backed by a Django REST Framework API.

> **Vercel deployment:** deploy `backend/` and `frontend/` as two separate Vercel projects. Follow [docs/VERCEL_DEPLOYMENT.md](docs/VERCEL_DEPLOYMENT.md); do not use the repository root as a combined static/Django project.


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

The shared Stage 12B design-token contract can be checked without installing frontend dependencies:

```powershell
npm run test:design-system
```

The verification script installs frontend dependencies from the lockfile, runs the Vite production build, and runs Django checks, migration consistency checks, and tests with the isolated test settings. It does not connect to or migrate Neon.

For Neon connection and migration safety, read `docs/NEON_SETUP.md`. Never run migrations against production as part of local setup.

## Health and deployment probes

- `GET /health/` and `GET /health/live` are liveness probes. They do not query the database or cache.
- `GET /health/ready` is a readiness probe. It returns HTTP 200 only when both the database and configured cache can complete a small check; otherwise it returns HTTP 503 with dependency availability labels and no exception details.
- Production requires PostgreSQL, Redis, HTTPS, secure cookies, configured allowed hosts, and SMTP. Run Django deployment checks with the production settings before release: `python manage.py check --deploy --settings=config.settings.production`.
- Configure the deployment orchestrator to probe `/health/ready` through the trusted ingress (or use a deployment-specific internal TLS-aware probe). Do not bypass production HTTPS redirects just to support a container health check. Do not expose `backend/private-media` through a public static/media server.

## Deploying the web app and Django API on Vercel

This repository is a monorepo. For a single Vercel project serving the React SPA and Django API:

1. Set **Root Directory** to the repository root (`.`), not `backend` or `frontend`.
2. Keep the build output directory as `frontend/dist`. The root `vercel.json` build command explicitly runs `npm --prefix frontend ci` before the frontend build, so the TypeScript compiler and Vite are installed from the frontend lockfile.
3. Vercel detects the Django application from `backend/manage.py` and `backend/requirements.txt`; `backend/.python-version` pins Python 3.12.
4. Set the following server-side Environment Variables in Vercel for Production (and separately for Preview if needed):
   - `DJANGO_ENV=production`
   - `DJANGO_SETTINGS_MODULE=config.settings.production`
   - `SECRET_KEY` (a newly generated, unique secret)
   - `ALLOWED_HOSTS` (comma-separated exact hostnames, including the deployed Vercel hostname and custom domain)
   - `DATABASE_URL` (Neon pooled/runtime URL)
   - `REDIS_URL` (production Redis URL; required by the production cache configuration)
   - `SECURE_SSL_REDIRECT=true` and `SECURE_HSTS_SECONDS=31536000` only after the domain is serving HTTPS
   - `CSRF_TRUSTED_ORIGINS` and `CORS_ALLOWED_ORIGINS` (full `https://` origins for the browser frontend; use the same deployment origin when frontend and API share a domain)
   - SMTP settings required by the account email flows
5. Keep `KYC_PROVIDER_ENABLED=false`; payment charging, payout, escrow, and equity transactions remain disabled. Do not put secrets in `VITE_*` variables or frontend files.
6. Run migrations as a deliberate one-off release operation using the direct Neon migration URL; do not run migrations on each serverless request.

Vercel project settings can override repository configuration. If the build log still runs a different command, check **Settings → Build and Deployment** and ensure the Root Directory is the repository root. Do not set the Root Directory to `backend` for this combined SPA/API project.

Vercel's Python runtime deploys the detected Django app as a serverless application. Local filesystem writes are not durable across instances; private uploads/evidence must use approved private object storage, not the function's temporary filesystem.

## Existing functionality and scope notes

- The backend contains authentication, organizations, campaigns, finance, payments infrastructure, community, fulfilment, admin operations, and CMS applications.
- Payment-provider charging is not enabled unless a real provider integration is deliberately configured and reviewed.
- Do not expose `backend/private-media` through public static/media hosting. Keep private evidence protected by backend authorization.
- Legal pages and production policies must be reviewed before launch; this README is not a launch-readiness certification.
