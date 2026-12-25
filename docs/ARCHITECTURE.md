# Capital-Bridge architecture — verified repository baseline

**Last inspected:** 25 December 2026. See `docs/STAGE12A_MOBILE_APP_AUDIT.md` for the full audit and verification outcomes.

## Existing system

The supplied repository contains two executable application parts:

- **Backend:** Django 6.1 / Django REST Framework, PostgreSQL/Neon for shared/production use, SQLite fallback for local development, optional Redis cache, and server-rendered API endpoints under `backend/`.
- **Web frontend:** React 18, TypeScript, Vite, Tailwind CSS and Framer Motion under `frontend/`.

Backend applications: `accounts`, `adminops`, `campaigns`, `cms`, `community`, `core`, `finance`, `fulfilment`, `organizations`, and `payments`.

The root package delegates frontend commands to `frontend/`. Backend API route families are mounted in `backend/config/urls.py` under `/api/v1/`; health checks are mounted under `/health/`.

## Authentication and API

The currently implemented web integration uses Django `SessionAuthentication`, credentialed fetch requests, a CSRF bootstrap endpoint, HttpOnly `SameSite=Lax` cookies, and environment allow-listed CORS/CSRF origins. The split deployment runbook recommends same-site custom frontend/API domains for the current cookie model. This is a browser implementation; native authentication persistence is not verified.

## Business and authorization boundaries

Django permissions remain authoritative. Creator/backer capabilities are contextual; staff access is represented by audited staff-role assignments. Donation and Reward campaign models are live; Equity is Coming Soon; Lending is disabled. Payment gateway charging is not enabled. Campaign approval and publishing are separate operations with verification gates.

## Mobile status

The inspected archive does not contain a mobile application, React Native/Expo dependencies, EAS configuration, or Android/iOS native projects. Stage 12B has added a framework-neutral shared design token and component-contract package under `shared/design-system/`; this is not a native application or proof of native screens. Do not infer native screens from responsive web pages or the PWA manifest. Do not scaffold a replacement app until the original source discrepancy is resolved or a new-app decision is explicitly authorized.

## Deployment and storage caveat

The maintained Vercel runbook describes separate frontend and backend projects. The root README also contains an older conflicting combined-project section and must be reconciled. Production file/evidence storage must be private and durable; the repository currently sets a local `MEDIA_ROOT` and does not demonstrate an object-storage backend configuration. See the security baseline and Stage 12A audit before release.
