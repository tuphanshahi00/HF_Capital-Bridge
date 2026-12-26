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

Deploy the web frontend and Django backend as **two separate Vercel projects**. The backend project root is `backend/`; the frontend project root is `frontend/`. Follow [docs/VERCEL_DEPLOYMENT.md](docs/VERCEL_DEPLOYMENT.md) for build settings, environment variables, same-site authentication domains, health checks and migration operations. Do not configure the repository root as a combined SPA/Django project.

## Existing functionality and scope notes

- The backend contains authentication, organizations, campaigns, finance, payments infrastructure, community, fulfilment, admin operations, and CMS applications.
- Payment-provider charging is not enabled unless a real provider integration is deliberately configured and reviewed.
- Do not expose `backend/private-media` through public static/media hosting. Keep private evidence protected by backend authorization.
- Legal pages and production policies must be reviewed before launch; this README is not a launch-readiness certification.

## Native mobile application

The existing Expo/React Native app is in `mobile/` and shares the semantic design tokens from `shared/design-system/`. It is not a replacement for the web application or Django backend. The current native application includes first-install onboarding, authentication/account management, Home and discovery, campaign details, and contextual Creator/Backer workspaces under the five-destination Home / Explore / Projects / Updates / Profile navigation. See [docs/STAGE12F_WORKSPACE_NAVIGATION.md](docs/STAGE12F_WORKSPACE_NAVIGATION.md).

From the repository root, use separate terminals for the backend and frontend as above. In another terminal:

```powershell
cd mobile
npm ci
npx expo start
```

Run Android locally with `npx expo run:android`, or create an EAS preview APK using `eas build --platform android --profile preview` after initializing EAS and configuring an HTTPS `EXPO_PUBLIC_API_URL` for the EAS `preview` environment. See [mobile/README.md](mobile/README.md) for Android/iOS run, build, authentication and notification requirements.

For a downloadable Android APK, first configure the EAS `preview` environment with your HTTPS backend API URL (see [mobile/README.md](mobile/README.md)), then run `npm run mobile:apk` from the repository root. The `preview` EAS profile produces an internal APK. The root scripts `npm run mobile:start`, `npm run mobile:android`, `npm run mobile:ios`, `npm run mobile:test`, `npm run mobile:typecheck`, and `npm run mobile:apk` forward to the corresponding mobile scripts. Run `npm run test:stage12d` for authentication/account contracts, `npm run test:stage12e` for campaign discovery/detail API contracts, and `npm run test:stage12f` for role-aware workspace/navigation contracts.
