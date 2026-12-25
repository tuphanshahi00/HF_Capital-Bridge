# Stage 5 — Investor panel and backend regression repairs

## Scope

This milestone adds a dedicated authenticated Investor web panel at `/investor` and `/investor/<section>`, reusing the existing Capital Bridge application shell, shared tokens, API client, session provider, and established backend endpoints. The mobile application remains out of scope; the panel uses the responsive web shell, including its mobile-browser drawer.

Investor sections:

- Overview and confirmed contribution summary
- Contribution history and receipts
- Reward pre-order and fulfilment status
- Followed projects
- Notifications
- Investor verification status
- Account settings

The page does not introduce payment simulation, checkout, a fake wallet, or equity transactions. Payment availability is read from `/payments/options/`; when checkout is disabled, the UI explicitly explains that contributions cannot be initiated. Investor KYC submissions remain disabled until an approved secure provider is configured. KYC status is loaded from the authenticated user's own `/auth/me/verification-cases/` endpoint.

## Backend issues addressed from the supplied test output

### PostgreSQL nullable outer-join row lock

The identity review queryset now uses `select_for_update(of=("self",))` while retaining `select_related` for display data. PostgreSQL locks only the verification-case row and does not attempt to lock the nullable `reviewed_by` outer-join side. Existing independent-finalization rules remain unchanged.

### Windows avatar file lock

Avatar replacement and removal now tolerate `OSError` from storage cleanup after the database has been updated. The API does not report a failed profile update after the profile reference was successfully changed/cleared. A warning is logged; an orphaned file may require later storage cleanup. No attempt is made to forcibly terminate the process holding the file.

### Correct test settings / Neon safety

The supplied log shows Django created `test_neondb` and then could not drop it because another session was connected. It also shows SMTP failures and rate-limit 429 responses. The repository includes `config.settings.test`, which uses an in-memory SQLite database, locmem email backend and isolated cache. `backend/manage.py` now selects this isolated settings module automatically for `python manage.py test` when no explicit `DJANGO_SETTINGS_MODULE` has been supplied. Run:

```powershell
cd backend
python manage.py test apps.accounts apps.adminops apps.campaigns
```

For clarity, you can also explicitly run `python manage.py test --settings=config.settings.test apps.accounts apps.adminops apps.campaigns`. An explicitly configured `DJANGO_SETTINGS_MODULE` still takes precedence. Do not run tests against the development/production Neon database. `manage.py check`, `makemigrations --check --dry-run`, and migrations are separate environment checks; do not point destructive test setup at a shared database. The test settings module intentionally does not alter real development/production rate limits or SMTP configuration.

## Regression checks added/retained

- Added a test that investor verification status is scoped to the signed-in user.
- Retained creator/investor case separation and provider feature-flag tests.
- Retained reviewer-to-independent-admin finalization tests.
- Retained avatar upload/replace/remove test.
- Retained registration, email verification and explicit rate-limit tests.

## Known limitations

- Investor verification cannot be submitted while `KYC_PROVIDER_ENABLED=false`.
- No bank account is linked or verified in this milestone.
- Contributions and pre-orders are read-only history; payment processing remains disabled unless separately approved and configured.
- A failed Windows file deletion can leave an orphaned avatar file; this is logged for later storage cleanup.
- PostgreSQL-specific locking behaviour must still be confirmed by running the integration tests against an isolated PostgreSQL test database. The default test settings use SQLite and do not exercise PostgreSQL row-lock semantics.


## Stage 5 verification record (build environment)

- Python AST parse for changed backend files and `manage.py`: PASS.
- `python -m compileall -q backend`: PASS.
- TypeScript/TSX transpile syntax checks for all changed frontend files: PASS.
- Full `npm ci` attempt: timed out in this environment; dependencies were not installed.
- Full `tsc --noEmit` / Vite production build: NOT RUN successfully because `vite/client` is unavailable after the install timeout.
- Django system checks, migrations and tests: NOT RUN because Django is not installed in this environment.
- PostgreSQL row-lock integration test: NOT RUN here; must be verified against an isolated PostgreSQL test database.

## Follow-up fix from the Windows test run (2026-12-25)

The user's rerun executed 119 tests and reported one error in `IdentityVerificationFeatureFlagTests.test_investor_verification_status_is_scoped_to_the_signed_in_user`: the test called `self.client.force_login(self.user)` without defining `self.user` in that test class. This was a test-fixture defect, not an API endpoint failure. The class now creates a verified signed-in investor in `setUp`, and a second regression test confirms that the investor sees their own case but not another investor's case.

The avatar cleanup `PermissionError` in the supplied log was already caught and did not fail the request/test; its warning no longer prints a traceback for this expected deferred-cleanup condition. SMTP authentication and deliberate 4xx/5xx response logs in the suite are failure-path tests, not additional test-run failures. The supplied run's only reported suite failure was the missing `self.user` fixture.

Verification of this follow-up in the build environment: Python AST parsing and `compileall` PASS. The Django test suite could not be rerun here because Django is not installed in this environment; the full suite must be rerun on the user's Windows environment after extracting this updated ZIP.
