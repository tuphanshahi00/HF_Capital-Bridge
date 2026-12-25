# Security baseline — current project audit

This document records the security controls visible in the repository. It is not a penetration-test report or a legal compliance certification.

## Controls present in source

- Root `.env` and `.env.*` files are ignored by Git, while `.env.example` is explicitly allowed.
- Production settings require `DJANGO_ENV=production`, `DEBUG=False`, explicit `ALLOWED_HOSTS`, PostgreSQL `DATABASE_URL`, HTTPS redirect, and non-zero HSTS.
- Session and CSRF cookies are HTTP-only and use `SameSite=Lax`; secure flags are enabled in production.
- `X-Content-Type-Options: nosniff`, a restrictive referrer policy, and `X-Frame-Options: DENY` are configured.
- KYC/organization/campaign evidence download views require authentication and apply ownership or reviewer checks before returning files.
- Campaign evidence responses use private/no-store cache headers and attachment disposition.
- Public CMS assets and public avatars are served through explicit views rather than by exposing the private evidence directory.
- The root ignore file excludes private media, local databases, virtual environments, dependencies, and build output.

## Items requiring deployment verification

1. Confirm the production web server/object-storage configuration never exposes `backend/private-media` as a public static or media directory.
2. Use private object storage for identity and verification evidence; use short-lived signed URLs only where the authorization model supports them.
3. Confirm document upload validation, malware scanning, retention/deletion policy, encryption-at-rest, and backup controls in the actual deployment.
4. Rotate any credential that was included in a previously shared `.env` or archive. Never paste credentials into chat or commit them.
5. Verify HTTPS termination and trusted proxy configuration before enabling `SECURE_PROXY_SSL_HEADER` or HSTS preload.
6. Verify Redis is configured for production because production settings reject a missing `REDIS_URL`.
7. Run authorization tests for every evidence endpoint using owner, unrelated user, reviewer, and administrator accounts.

## Known distinction

The source has public file views for published campaign media, CMS media, and avatars. Those are separate from private campaign and organization evidence views. A deployment must preserve this separation.

## Not yet verified

Django runtime checks and application tests have not been executed in this audit environment. Configuration inspection alone does not prove that deployment storage, reverse-proxy rules, database permissions, or runtime authorization are correct.
