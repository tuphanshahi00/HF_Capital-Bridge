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

## Stage 11 — Full platform integration and quality assurance

- Audited frontend credentialed API requests, CSRF bootstrap/header handling, Django session cookie policy, environment allow-listed CORS/CSRF origins, role boundaries, campaign submission/review/publication gates, loading/error conventions, and responsive breakpoints.
- Confirmed the split Vercel setup requires same-site custom domains for the current `SameSite=Lax` session cookies; unrelated `*.vercel.app` frontend/backend hosts are cross-site and are not considered a supported login setup without a separate tested auth design.
- Added Node built-in tests for API origin/path validation and wired them into `frontend` npm scripts (`test:api`, and `test` now runs API tests plus TypeScript typecheck).
- Added `scripts/verify-stage11.py` and `docs/STAGE11_FULL_PLATFORM_INTEGRATION_QA.md` with explicit pass/fail/not-run evidence and deployed-domain test steps.
- Stage 11 static preflight: 20 passed, 0 failed. Stage 10 Vercel preflight: 12 passed, 0 failed. Frontend API-path tests: 5 passed, 0 failed. Python compileall and JSON validation passed.
- Limitations: `npm ci` timed out after 300 seconds, so typecheck/build were not completed; Django is not installed in this environment, so backend tests were not rerun; live Vercel/browser/domain integration and physical-device responsive checks remain unverified. Previously user-confirmed Stage 7 targeted backend suite remains 120 passed, but Stage 8 core and full suite are still pending.
- Payments, payouts, identity-provider submissions and equity transactions remain disabled.

## Stage 12A — Existing mobile application audit and architecture (partial / blocked)

- Inspected the latest archive uploaded 25 December 2026. ZIP integrity and extraction passed; the archive contains 383 files and 50 directories.
- Verified the Django backend and React/Vite web frontend. The actual backend inventory is 10 Django apps.
- Confirmed that this archive contains no `mobile/` directory, React Native/Expo application, EAS configuration, or Android/iOS project files. Native screen/navigation/auth/API/device audits therefore remain blocked; no replacement mobile app was created.
- Audited the web router, session/API integration, creator/investor/admin surfaces, backend permissions, campaign workflow, push-token endpoints, brand assets, deployment notes and storage settings.
- Confirmed `SessionProvider.refresh()` currently maps all exceptions to a null user; `useLoad` guards stale response commits with a sequence counter but does not cancel obsolete requests.
- Added `docs/STAGE12A_MOBILE_APP_AUDIT.md`, populated `docs/ARCHITECTURE.md`, and documented available brand files in `docs/brand/BRAND_ASSETS.md`.
- Verification: Stage 11 static preflight 20/20; Vercel preflight 12/12; frontend API-path tests 5/5; Python compileall passed. Frontend typecheck/build were blocked by missing `frontend/node_modules`; Django checks/tests/migration consistency were blocked because Django is not installed in the active interpreter. Native builds/device checks were blocked by absent native source.
- Stage 12A remains **PARTIAL / BLOCKED**, not complete. Stage 12B should not begin until the existing mobile source is recovered or a new-app decision is explicitly approved.


## Stage 12B — Shared design foundation (partial)

- Inspected the supplied official SVG logo artwork. Its exact brand colors are deep navy `#06183F` and blue/cyan gradient `#0A7CF0` → `#12B4FF`, consistent with the Stage 12 blue-and-white direction.
- Added a framework-neutral token source at `shared/design-system/tokens.ts` for semantic brand colors, accessible action shades, typography, spacing, radii, elevation, layout, motion, navigation and accessibility.
- Added typed primitive contracts for buttons, fields, cards, headers, badges, navigation destinations, modal sheets and feedback states.
- Added a dependency-free Node test suite for brand values, contrast, minimum tap targets and token consistency.
- Updated brand/architecture documentation and added `docs/STAGE12B_DESIGN_FOUNDATION.md`.
- Existing web pages, web theme, backend APIs, authentication, permissions, payment behavior and database schema were not changed. No mobile application was scaffolded.
- Verification: design-token suite 6/6; strict TypeScript check of shared design-system files passed; Stage 11 preflight 20/20; Vercel deployment preflight 12/12; frontend API-path tests 5/5; Python syntax compilation passed.
- Remaining: native rendered components, font loading, safe-area adapter and Android/iOS visual/accessibility tests are blocked because the archive still has no native mobile source. Frontend production build and Django test suite were not rerun because dependencies are unavailable. Stage 12B is PARTIAL, not complete.
