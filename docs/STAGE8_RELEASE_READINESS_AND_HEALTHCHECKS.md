# Stage 8 — Release readiness and dependency health checks

## Objective

Improve operational visibility without exposing secrets or enabling restricted financial/KYC functionality. Make container readiness reflect the dependencies the production API actually needs.

## Delivered

- Expanded `/health/ready` to verify both database and cache read/write behavior. A cache failure or database failure now returns HTTP 503.
- Kept `/health/` and `/health/live` as dependency-independent liveness probes.
- Readiness response contains only dependency availability labels; exception text, hostnames, connection strings, and credentials are never returned.
- Added regression tests for successful readiness, database failure, and cache failure.
- Added `SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"` to the shared security header baseline.
- Routed Gunicorn access/error logs to container stdout/stderr. No Dockerfile health check was added: production HTTPS redirection and TLS termination happen at the ingress, so an internal plain-HTTP probe could incorrectly fail or require a security exception. Configure the orchestrator to probe `/health/ready` through the trusted ingress, or provide a deployment-specific internal TLS-aware probe.
- Added production operations/security requirements to `SECURITY.md` and the README.

## Security and product boundaries

- No payment, refund, payout, escrow, settlement, or equity transaction capability was added.
- KYC provider onboarding remains disabled.
- Private evidence and media remain private; health responses reveal no infrastructure details.
- Production still requires explicit environment configuration and a deployment check.

## Verification record

- Python AST parsing: pass for changed Python files.
- Full Python `compileall`: to be recorded after the packaging check.
- Django tests: not run in this environment because Django is not installed. User-confirmed previous run of 120 tests applies to Stage 7, not this new Stage 8 code.
- Frontend typecheck/build: not applicable to Stage 8 source changes; no frontend files were modified.
- Docker build and live dependency probes: not run in this environment.

## Windows verification

From `backend`, run `python manage.py test apps.core`. Then run the complete suite with `python manage.py test --settings=config.settings.test`. Confirm `/health/live` remains HTTP 200 when a dependency is down, and `/health/ready` returns HTTP 503 if PostgreSQL or Redis is unavailable.
