# Stage 3 — KYC workflow foundation

## Scope delivered
- Added a separate creator/investor identity-verification case record; creator and investor cases can coexist for one account.
- Added authenticated, email-verified self-service case status and submission endpoints.
- Added a reviewer queue and decision endpoint restricted to verification reviewers and administrators.
- Added a two-person finalization rule: evidence review moves a case to `pending_finalization`; only a different platform administrator can finalize it as `verified`.
- Added append-only admin audit events for review and finalization.
- Added tests for declaration requirements, distinct creator/investor cases, reviewer handoff and prevention of self-finalization.

## Security and production boundaries
- `KYC_PROVIDER_ENABLED` defaults to `false`. Submission returns HTTP 503 until an approved secure identity-verification provider is integrated and explicitly enabled.
- The application does not accept, store, or expose identity document images, national ID numbers, passport numbers, dates of birth, or raw identity details in this stage.
- `evidence_reference` is an opaque provider reference only; it is not displayed in admin API responses or public status responses.
- A manually supplied reference is not proof of identity. No case can become `verified` unless it passes the two-person review workflow, and production use still requires provider integration, threat modelling, retention/access controls, and legal/regulatory approval.
- This stage does not yet gate creator publishing or enable investment/equity activity. Existing campaign verification rules remain unchanged.

## Verification required
- Run `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py migrate`, and Django tests in an environment with the pinned backend dependencies and a disposable test database.
- Run frontend typecheck/build; no frontend files were changed in this stage.
- Manually test the reviewer/admin role matrix and provider integration in a configured environment before enabling `KYC_PROVIDER_ENABLED`.
