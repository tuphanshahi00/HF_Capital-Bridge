# Capital Bridge — Vercel deployment (split frontend and Django backend)

## Important architecture decision

Deploy this repository as **two Vercel projects**, not one root project that tries to publish `frontend/dist` while also detecting Django. The frontend and Django backend have separate build/runtime lifecycles. A root-level static `outputDirectory` can cause the deployment to publish only the frontend output and makes backend routing ambiguous.

Vercel's Django framework preset detects `manage.py` (including in an immediate subdirectory), loads the configured WSGI/ASGI application, and runs it as a Python Function. The frontend is a separate Vite static deployment. See the official [Django deployment guide](https://vercel.com/docs/frameworks/full-stack/django) and [Python runtime documentation](https://vercel.com/docs/functions/runtimes/python).

## Project A — Django backend

Create a Vercel project connected to the same GitHub repository with these settings:

- **Project name:** `capital-bridge-api` (or your preferred name).
- **Root Directory:** `backend` (enable inclusion of files outside the root only if your Vercel configuration requires it; this backend imports only files inside `backend`).
- **Framework Preset:** Django (auto-detected).
- **Build Command:** leave the framework default; do not run the frontend build here.
- **Output Directory:** leave unset/default. Do not set `frontend/dist`.
- **Install Command:** leave automatic; Vercel installs `backend/requirements.txt`.
- **Python:** pinned to 3.12 by `backend/.python-version`.

Set these environment variables for Production and Preview as appropriate:

| Variable | Value / purpose |
|---|---|
| `DJANGO_ENV` | `production` |
| `DJANGO_SETTINGS_MODULE` | `config.settings.production` |
| `SECRET_KEY` | Newly generated Django secret; never commit it |
| `ALLOWED_HOSTS` | Backend hostname only, comma-separated, no scheme |
| `DATABASE_URL` | Neon pooled/runtime connection URL |
| `REDIS_URL` | Production Redis URL; required by production settings |
| `SECURE_SSL_REDIRECT` | `true` after HTTPS is active |
| `SECURE_HSTS_SECONDS` | `31536000` after HTTPS is confirmed |
| `CSRF_TRUSTED_ORIGINS` | Full frontend HTTPS origin, e.g. `https://app.example.com` |
| `CORS_ALLOWED_ORIGINS` | Full frontend HTTPS origin, e.g. `https://app.example.com` |
| `KYC_PROVIDER_ENABLED` | `false` |
| `PRIVATE_DATA_ENCRYPTION_KEY` | Generate and configure if encrypted private fulfilment data is used |
| SMTP variables | Configure a real production email provider |

Do not set `VITE_*` secrets in this project. Do not run `migrate` during function startup or per request. Apply migrations once as a controlled release task using the direct migration database URL where configured.

## Project B — React/Vite frontend

Create a second Vercel project connected to the same repository:

- **Project name:** `capital-bridge-web` (or your preferred name).
- **Root Directory:** `frontend`.
- **Framework Preset:** Vite.
- **Build Command:** `npm run build` (or leave the Vite default).
- **Output Directory:** `dist`.
- **Install Command:** `npm install` (or leave automatic). The `frontend/package-lock.json` must be committed.

Set this environment variable in the frontend project before building:

- `VITE_API_BASE_URL=https://api.example.com` — the backend **origin only**, no `/api/v1` suffix and no trailing path. Use your actual backend custom domain.

Vite embeds `VITE_*` variables at build time. Redeploy the frontend after changing this value. Never put secrets in `VITE_*` variables.

## Cookie, CORS and CSRF requirements

For credentialed API requests, the backend must allow the exact frontend origin and credentials. The current Django settings already use `CORS_ALLOW_CREDENTIALS=True`; configure both `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` with the frontend's full HTTPS origin. Do not use `*` for credentialed CORS.

**Prefer custom domains on the same registrable domain**, for example `app.example.com` and `api.example.com`. This keeps browser session and CSRF cookies same-site while the origins remain distinct. Two unrelated `*.vercel.app` hostnames are cross-site; `SameSite=Lax` cookies will not be sent on cross-site `fetch`, and third-party-cookie restrictions can still block `SameSite=None`. Do not assume cross-origin CORS configuration alone fixes cookie authentication.

Keep `SESSION_COOKIE_SAMESITE=Lax` and `CSRF_COOKIE_SAMESITE=Lax` for the recommended same-site subdomain setup. Do not broaden cookie policy unless there is a deliberate, tested cross-site authentication design.

## Verify each deployment

1. Deploy the backend project first.
2. Request `https://api.example.com/health/live`; expect HTTP 200.
3. Request `https://api.example.com/health/ready`; expect HTTP 200 only when both PostgreSQL and Redis/cache are available.
4. Request a known API endpoint, for example the CSRF bootstrap endpoint at `/api/v1/auth/csrf/`; expect a JSON response and the expected CSRF cookie.
5. Deploy the frontend with `VITE_API_BASE_URL` set to the backend origin.
6. Open the frontend and verify public pages, login, a protected read, and a protected write. Check browser DevTools Network for CORS errors, missing cookies, CSRF 403 responses, or API calls still targeting the frontend origin.
7. Verify `/admin/` on the backend domain, not the frontend domain.

## Serverless runtime limitations

Vercel Python applications run as serverless Functions. Local filesystem writes are ephemeral and must not be treated as durable uploads or private evidence storage. Production media/evidence needs private object storage with authorization enforced by Django. Background work must fit Vercel's execution model or run on a separate worker service.

## Troubleshooting the original `tsc: command not found` error

That error came from invoking the frontend TypeScript build before installing the frontend's own dependencies. With the split deployment, the frontend Vercel project root is `frontend`, where `package.json` and `package-lock.json` are co-located. Vercel installs those dependencies before running the Vite build. If a custom Install Command is configured, use `npm ci`; do not set the frontend project's root to the repository root.

## Do not use the previous hybrid root configuration

The previous root `vercel.json` combined a frontend build command, `frontend/dist` output directory, and SPA rewrite with Django detection. That configuration is removed in this stage. Use the two project-root configurations above. Vercel Services can support coordinated multi-service deployments, but that is a separate architecture and is not assumed by this project runbook.
