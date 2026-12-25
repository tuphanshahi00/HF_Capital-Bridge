# Capital-Bridge — Implementation and Verification Ledger

This ledger is cumulative. Every delivery stage must update it with: files changed, checks executed, exact outcomes, checks not run, and remaining risks. A check marked **not run** or **blocked** must never be described as passed.

## Stage 0 — Build and packaging baseline

### Implemented
- Corrected the Developer component to consume the exported `DEVELOPERS` configuration array.
- Corrected Windows-safe path resolution in `frontend/scripts/postbuild.mjs` by using `fileURLToPath(new URL(...))`.
- Added/updated `.env.example`, `.gitignore`, Windows setup guidance, and Stage 0 notes.
- Delivery archives exclude environment secrets, dependency folders, build output, private media, and Git metadata.

### Verification in this delivery environment
- **PASS:** Source assertions confirm `Developer.tsx` consumes `DEVELOPERS`.
- **PASS:** Source assertion confirms postbuild uses `fileURLToPath`.
- **PASS:** Postbuild smoke test against a temporary `dist/index.html` generated all 12 SEO route shells and `robots.txt`.
- **NOT RUN:** Full frontend production build in this environment; dependency installation was unavailable/timed out.
- **USER-ENVIRONMENT RESULT (previous report):** User previously confirmed `npm ci`, TypeScript check, and Vite build; postbuild then failed due the Windows path issue. The current path fix was separately smoke-tested here, but the user has not yet confirmed a full rerun after that fix.

## Stage 1 — Role and category baseline

### Implemented
- Added product-facing role taxonomy mapped to existing staff role assignments.
- Added centralized campaign category policy: Donation and Reward are live; Equity is Coming Soon; Lending remains legacy-disabled.
- Updated campaign serializer to use the centralized availability policy without changing the existing rejection behavior.
- Added product-role mapping tests and Stage 1 design notes.

### Verification in this delivery environment
- **PASS:** Python `compileall` for accounts, campaigns, and adminops source trees.
- **PASS:** Source assertions confirm the serializer calls `is_campaign_model_available` and the role mapping tests exist.
- **PASS (existing test coverage identified, not executed):** Campaign tests already contain rejection checks for disabled Lending and Equity models.
- **NOT RUN:** Django test suite and migration checks; Django is not installed in this environment (`ModuleNotFoundError`). No schema migration was introduced by Stage 1.

## Stage 2 — Admin navigation access alignment

### Implemented
- Added `frontend/src/lib/adminAccess.ts` with the frontend section-to-staff-role map.
- Updated `frontend/src/pages/Admin.tsx` to show only allowed sections and redirect direct requests for known unauthorized tabs to `/admin`.
- Kept backend permission classes authoritative; no API permission was loosened or replaced.

### Verification in this delivery environment
- **PASS:** Role-to-section mapping manually compared against `backend/apps/adminops/permissions.py` and the relevant view permission classes.
- **PASS:** Python `compileall` for accounts, campaigns, and adminops source trees.
- **PASS:** Stage 0 postbuild smoke test still passes.
- **BLOCKED:** `npm ci` did not complete within the available execution window.
- **BLOCKED:** Global `tsc --noEmit` cannot run project type checking because the project dependency type `vite/client` is unavailable without installed frontend dependencies.
- **NOT RUN:** Django API tests; Django is not installed.
- **NOT RUN:** Browser/manual role-matrix tests against a running backend.

## Outstanding verification before production
- Re-run `npm ci`, `npm run typecheck`, and `npm run build` in the project's normal Node environment.
- Run Django tests for `apps.accounts`, `apps.campaigns`, and `apps.adminops` in the backend virtual environment, plus `python manage.py check` and `python manage.py makemigrations --check --dry-run`.
- Manually sign in as administrator, reviewer, moderator, finance reviewer, support, security admin, and ordinary user; confirm navigation visibility and verify forbidden API calls still return HTTP 403.
- Keep KYC/AML, payout/bank linking, investor onboarding, and Equity waitlist/payment behavior gated to their planned phases and legal/provider review.
