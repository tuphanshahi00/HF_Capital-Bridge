# Stage 4 — KYC experience and creator publication gate

## Delivered
- Added a staff-only Identity Checks section to the Admin panel, visible to administrators and verification reviewers through the existing role-based navigation policy.
- Added queue rows for creator/investor cases with status, submission date, policy version, evidence-reference presence, and reviewer metadata. The opaque provider reference itself is never displayed.
- Added reviewer actions for changes requested/rejected and the first-stage evidence review; cases passing review move to `pending_finalization`.
- Added an independent administrator finalization action for cases awaiting finalization. The backend remains authoritative for the two-person rule and authorization.
- Added creator dashboard KYC status and explanatory messaging. The UI does not pretend that KYC submission is available while the provider flag is disabled.
- Enforced creator KYC finalization on the backend publication endpoint. Draft creation and editing remain available; campaign publication is rejected until the creator has a `verified` creator case.
- Added a regression test covering rejection without verified creator KYC and progression to the next publication requirement after a verified case exists.

## Explicit boundaries
- `KYC_PROVIDER_ENABLED` remains false by default. This stage does not implement a provider or collect identity documents.
- A provider evidence reference alone is not proof of identity. Production enablement requires provider callbacks/signature validation, secure reference lifecycle, access and retention controls, threat modelling, and legal/regulatory approval.
- Investor KYC status is available through the existing account endpoint, but an investor-facing KYC submission UI and investment activity are not enabled.
- Equity remains Coming Soon / waitlist-only. No payments, escrow, settlement, or investment transactions were introduced.

## Verification
- Python AST parsing and `compileall` were run for the modified backend modules: PASS.
- Frontend typecheck could not run: local `node_modules` lacked `vite/client`; `npm ci` timed out and offline install lacked a cached package. Do not treat frontend build as verified.
- Django test suite, `manage.py check`, and migration checks could not run because Django is not installed in this environment.
- ZIP integrity and required-file checks are recorded in the Stage 4 delivery report.

## Regression checks to run in the user's Windows environment
- `npm ci`, `npm run typecheck`, `npm run build`.
- `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py migrate`.
- `python manage.py test apps.accounts apps.adminops apps.campaigns`.
- Verify reviewer can move a case to pending finalization, same reviewer cannot finalize it, another administrator can finalize it, and creator publication is blocked until a verified creator case exists.


## Earlier-stage regression inventory
- Stage 0: Windows-safe postbuild path handling and generated route-shell script remain present.
- Stage 1: product-role presentation mapping and centralized live campaign-category policy remain present.
- Stage 2: role-aware admin access/navigation baseline remains present.
- Stage 3: creator/investor verification case model, migration, applicant endpoint, reviewer queue, two-person finalization, and audit events remain present.
- Stage 4: adds the admin KYC interface, creator status display, and server-side publication gate without changing the Stage 3 provider-disabled default.
