# Capital Bridge frontend (v3)

React 18 + Vite + TypeScript + framer-motion + Lenis. Talks to the existing Django API under `/api/v1`.

## Run
    cd frontend-next && npm install && npm run dev      # http://127.0.0.1:5173, proxies /api to VITE_DEV_API_TARGET (default http://127.0.0.1:8000)
    npm run build                                       # typecheck + production build

Dev login needs Django to trust the Vite origin, e.g.
`CSRF_TRUSTED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173`.
For production set `VITE_API_BASE_URL` to the API origin (see `.env.example`).

## CMS
Backend app `apps/cms` (run `python manage.py migrate`). Editors = administrator/moderator/superuser with verified email; publishing = administrator/superuser.
In production, `CMS_REQUIRE_INDEPENDENT_PUBLISH` defaults to true (the last editor cannot publish their own change).
Studio UI: `#/studio`. A published page with slug `home` replaces the homepage "process" section; other pages live at `#/p/<slug>`; articles at `#/journal/<slug>`.

## Not included
Refunds/payouts/ledger, organizations and fulfilment UIs, staff-role management. Operations in the Studio is read-only.
Payments stay disabled (the backend has no provider wired).

## Before launch
- `src/config/site.ts`: set `supportEmail` (enables the Contact form) and flip `legalIsDraft` to `false` after a lawyer has reviewed the legal pages.
- `src/content/legal.ts`: Terms, Privacy, Cookies, Refunds, Guidelines, Prohibited and About text.
- `src/config/developer.ts`: names, roles and links on the Developer page.
