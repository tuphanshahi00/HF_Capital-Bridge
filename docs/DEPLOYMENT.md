# Deployment and operations

Nothing here has been run against a real production host yet. Treat it as the plan to verify at gate G2 (see `SDLC.md`).

## 1. Components to provision
| Component | Suggestion | Notes |
|---|---|---|
| API | Docker image from `backend/Dockerfile` (gunicorn) on any container host | 2+ workers; set `PORT` |
| Database | Neon PostgreSQL | Pooled URL for the app, direct URL for migrations (`docs/NEON_SETUP.md`) |
| Cache | Redis (`REDIS_URL`) | Required for shared throttling in production |
| Web | Vercel (uses `frontend/vercel.json`) or the Node server `frontend/scripts/serve.mjs` | Set `SITE_URL` at build time |
| Media | Object storage (S3-compatible) | Not implemented; local disk is single-instance only |
| Email | SMTP provider with SPF, DKIM, DMARC on the sending domain | Gmail App Password is fine for testing only |
| Domain and TLS | One domain for web, API on a sub-domain or the same domain via proxy | HTTPS everywhere |

## 2. Environment variables
Authoritative list: `.env.example`. Minimum for production:

| Variable | Meaning |
|---|---|
| `DJANGO_ENV=production`, `DEBUG=False` | Production mode (secure cookies, SMTP required) |
| `SECRET_KEY` | Long random value, unique per environment |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS` | Your real domains (https) |
| `DATABASE_URL`, `NEON_CONNECTION_MODE=pooled` | App connection |
| `DATABASE_MIGRATION_URL`, `NEON_TARGET_ENV`, `NEON_TARGET_BRANCH`, `NEON_BACKUP_CONFIRMED` | Gated migration settings |
| `DB_CONN_MAX_AGE` | Persistent connections (default 60) |
| `REDIS_URL` | Shared cache |
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | Real mail |
| `FRONTEND_BASE_URL` | Public web address used in email links |
| `PRIVATE_DATA_ENCRYPTION_KEY` | Encrypts shipping addresses and survey answers; losing it makes them unreadable, so back it up separately |
| `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SECURE_PROXY_SSL_HEADER_ENABLED` | Behind a TLS-terminating proxy |
| `PUSH_ENABLED` | `False` to switch off push sending |
| `PAYMENT_MOCK_WEBHOOK_SECRET` | Mock provider only; replace when a real provider is added |

Never commit these. Use the host's secret store.

## 3. First deployment
1. Create the Neon project and branches (production, staging); enable backups.
2. Set the environment variables above on the API host.
3. Take or confirm a backup, then run migrations with the direct URL: `python manage.py check_database_connection --database migrations`, then `python manage.py migrate`.
4. `python manage.py doctor` must report no problems.
5. Create the first administrator: `python manage.py create_admin --email you@example.com --name "Admin"`.
6. `python manage.py test_account_email you@example.com` and confirm the message arrives.
7. Build and deploy the web app with `SITE_URL=https://your-domain`.
8. Run the smoke test in `TESTING.md`.
9. Submit `/sitemap.xml` to Google Search Console and Bing Webmaster Tools.

## 4. Releasing
1. CI green on `main`; update `CHANGELOG.md`; tag `vX.Y.Z`.
2. Deploy staging, run the smoke test.
3. Back up, apply migrations (backward-compatible first: add columns before using them, remove only in a later release).
4. Deploy API, then web.
5. Watch errors and latency for 30 minutes. Roll back the app image if error rate rises; never roll back a migration that has written data without a plan.

## 5. Backups and recovery
- Neon point-in-time restore for the database; test a restore into a branch before launch and every quarter.
- Back up uploaded media (object storage versioning) and the encryption key.
- Targets to agree on: RPO (data loss tolerated) and RTO (time to recover). Not set yet.

## 6. Monitoring (to set up)
- Uptime checks on `/health/live` and `/health/ready`.
- Error tracking (Sentry or similar) for API, web and Android.
- Alerts: 5xx rate, p95 latency, email failures, push failures, queue of pending reviews older than the SLA.
- Logs: keep the `ref` printed with every 500 so a user report can be traced.

## 7. Runbook: common problems
| Symptom | Likely cause | Action |
|---|---|---|
| API refuses to start: "migrations pending" | New release has migrations | Run the migration step in section 3 |
| 503 `database_schema_outdated` | App deployed before migrate | Run `migrate`, no restart needed |
| 503 `database_unavailable` | Database down or pool exhausted | Check Neon status, connection counts; lower workers or raise pool |
| 500 with a `ref` | Bug | Search logs for the ref, reproduce, fix with a test |
| Users get no emails | Console backend or SMTP rejecting | `doctor`, `test_account_email`, check provider logs, SPF/DKIM |
| Reset links point to localhost | `FRONTEND_BASE_URL` wrong | Set it to the public URL |
| 403 CSRF on web or app | Origin not trusted | Add the origin to `CSRF_TRUSTED_ORIGINS` / `CORS_ALLOWED_ORIGINS` |
| Throttled legitimate users | Shared IP or low limits | Raise the specific `*_RATE` variable |
| Push not arriving | No EAS id, FCM credentials, or token | See `mobile/README.md`; check `DeviceToken` rows |
| Ledger mismatch in reconciliation | Missed or duplicate provider event | Stop payouts, follow the finance runbook (to be written at G3) |

## 8. Incident handling
1. Detect and acknowledge; name an incident lead.
2. Contain (disable the feature, e.g. `PUSH_ENABLED=False`, pause payouts, suspend an account).
3. Communicate to affected users honestly and without speculation.
4. Fix and verify; add a regression test.
5. Within 5 working days write a short post-incident review: timeline, cause, what changes.
Security incidents also follow `SECURITY.md`; personal-data incidents may carry legal notification duties (confirm with legal advice).
