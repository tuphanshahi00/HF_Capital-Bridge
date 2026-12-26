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

The latest merged project includes the recovered existing Expo/React Native TypeScript application under `mobile/`. Its source came from the older `HF_Capital-Bridge(1).zip`; the latest web/backend base and shared token system were retained from `Capital-Bridge-Stage12B-Design-Foundation.zip`. The original Stage 12A archive did not include mobile, which is why the first audit reported it missing.

The native app currently contains splash/welcome/onboarding, authentication/verification/password-reset request, Home/Discover, campaign details/comments, Following, Inbox/notifications, Profile/avatar, My Projects and donation draft creation. The root stack and five tabs are mapped in `docs/STAGE12B_MOBILE_INTEGRATION.md`. It uses the shared `shared/design-system/tokens.ts` through `mobile/src/theme.ts`; Metro watches the repository root for that import. Authentication continues to use Django session cookies and CSRF; its in-memory refresh behavior is hardened, but cookie persistence is not yet validated on real Android/iOS devices. Private `/campaigns/mine/` data is not persisted in AsyncStorage. Native dependency installation, semantic typecheck, EAS builds, notification delivery and physical-device QA remain pending. See `docs/STAGE12B_MOBILE_INTEGRATION.md` and `mobile/README.md`.

## Deployment and storage caveat

The maintained Vercel runbook describes separate frontend and backend projects. The root README points to the maintained split-project deployment runbook. Production file/evidence storage must be private and durable; the repository currently sets a local `MEDIA_ROOT` and does not demonstrate an object-storage backend configuration. See the security baseline and Stage 12A audit before release.
