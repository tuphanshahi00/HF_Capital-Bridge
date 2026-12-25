# Security and production operations

This project is not certified for production launch. Complete legal, privacy, security, infrastructure, and payment-provider reviews before accepting real funds or identity documents.

## Required production controls

- Set `DJANGO_ENV=production` and `DEBUG=False`; use a newly generated, secret `SECRET_KEY`.
- Configure exact `ALLOWED_HOSTS`, HTTPS at the trusted edge, `SECURE_SSL_REDIRECT=True`, and a reviewed HSTS policy. Do not enable proxy SSL header trust unless the reverse proxy is controlled and strips untrusted forwarded headers.
- Use PostgreSQL/Neon for the runtime database and a direct PostgreSQL URL for migrations. Never run migrations through a pooled PgBouncer URL.
- Configure Redis for shared throttling/cache behavior and SMTP credentials for account email.
- Keep session and CSRF cookies secure, HTTP-only where applicable, and same-site. Keep CORS and CSRF trusted origins limited to exact owned frontend origins.
- Keep `backend/private-media` private. Evidence and identity-related files must be served only through authorized backend endpoints or private object storage.
- Keep `KYC_PROVIDER_ENABLED=false` until a qualified provider, lawful basis, retention policy, data-processing terms, security review, and operational controls are approved.
- Keep payment collection disabled until a real provider integration, reconciliation, refunds, chargeback, and compliance controls are implemented and independently reviewed. Never simulate successful payment in production.
- Keep equity-based investment functionality in Coming Soon/waitlist mode; do not collect funds or promise returns.

## Operational checks

- `GET /health/live` checks only process liveness.
- `GET /health/ready` checks database and cache reachability and returns 503 when either dependency is unavailable.
- Run `python manage.py check --deploy --settings=config.settings.production` with the actual production environment before deployment.
- Run the complete isolated test suite and frontend production build from `scripts/verify-windows.ps1` before packaging a release.
- Rotate any credential that has ever been committed, placed in a shared ZIP, or sent in chat. Keep populated `.env` files and private media out of release archives.
