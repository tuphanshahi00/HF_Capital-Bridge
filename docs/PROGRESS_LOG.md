# Capital Bridge implementation progress

## Completed implementation milestones

- Stage 0: frontend baseline repairs and Windows postbuild path handling.
- Stage 1: role presentation mapping and campaign category policy baseline.
- Stage 2: Admin navigation and access baseline.
- Stage 3: identity-verification case workflow foundation.
- Stage 4: Admin KYC review experience and creator publication gate.
- Stage 5: Investor panel, backend reliability repairs, isolated test settings, and investor verification isolation regression coverage.
- Stage 6: dedicated Creator Workspace, shared project editor integration, creator update/order/verification views, and creator publish action through the existing server-side gate.
- Stage 7: Admin campaign review workspace, private evidence review/download UI, reviewer assignment/history, KYC queue filters, and superuser/admin permission alignment for campaign review.
- Stage 8: dependency-aware readiness checks for database and cache, Docker health check, container log routing, and production security/operations documentation.

## Verification policy

Each milestone must ship as a complete project archive. Run syntax/type/build checks where dependencies permit, run relevant backend tests where Django and a safe isolated database are available, verify the ZIP archive, and regression-check earlier milestones. Do not mark a check as passed if it was not actually run. Keep payment collection, equity transactions, and unapproved identity-provider integrations disabled.

## Current verification limitation

The user confirmed that the Stage 7 targeted Windows backend suite (`apps.accounts`, `apps.adminops`, and `apps.campaigns`) passed: 120 tests, no failures or errors. Stage 8 adds two health-readiness regression tests under `apps.core`; those new tests and the full suite still need to be run on Windows. Full frontend typecheck/build remains unverified in this build environment because a prior npm dependency installation timed out. Docker build and live PostgreSQL/Redis readiness checks also remain deployment-level checks.


## Stage 9 — Vercel deployment integration (implementation)

- Fixed the Vercel build sequence so frontend dependencies are installed from `frontend/package-lock.json` before `tsc` and Vite run.
- Pinned the detected Python runtime to 3.12.
- Made WSGI/management-command defaults select production settings when `DJANGO_ENV=production` (explicit `DJANGO_SETTINGS_MODULE` still takes precedence; isolated test settings remain selected for tests).
- Added a Vercel runbook covering monorepo root, environment variables, health/API smoke tests, migration operations, and serverless storage constraints.
- Runtime deployment remains unverified until a Vercel deployment is run with the user's project settings and environment variables.


## Stage 10 — Vercel deployment architecture correction

- Corrected Stage 9's overly optimistic single-project hybrid deployment guidance.
- Split Vercel deployment into a Django backend project rooted at `backend/` and a Vite frontend project rooted at `frontend/`.
- Removed the repository-root `vercel.json` because its static output directory and SPA rewrite conflicted with treating the root as a Django deployment.
- Documented backend runtime variables, frontend `VITE_API_BASE_URL`, same-site custom-domain requirements for cookie-based auth, CORS/CSRF configuration, health/API checks, and serverless storage limits.
- Updated `frontend/.env.example` to show the API-origin build variable.
- No payment, KYC provider, equity, or payout features enabled.
