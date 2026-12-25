# Backend questions

## Architecture

**Q: Why Django and Django REST Framework?**
Say: Mature authentication, ORM, migrations, admin tooling and a strong security record, which matters for a money-adjacent product. DRF gives serializers, permissions, throttling and consistent error handling. Chosen in ADR-002.

**Q: Monolith or microservices, and why?**
Say: A modular monolith (ADR-003). Ten Django apps with clear boundaries (accounts, organizations, campaigns, finance, payments, fulfilment, community, adminops, cms, core) behind one versioned API. Reasons: small team, transactional consistency for money and reviews, simpler operations. We would split out payments or notifications only if load or team size demands it.

**Q: How does one backend serve web and mobile?**
Say: Both use the same `/api/v1` JSON API with the same cookie session plus CSRF header. No separate mobile backend.

**Q: How big is it?**
Say: About 11,400 lines of application code, 131 URL patterns, 10 apps, 214 automated tests (all passing when last run).

## Authentication and accounts

**Q: How does login work?**
Say: Email and password, server-side session in an HttpOnly cookie, CSRF token on every unsafe request, login rate-limited (default 5 per minute). Passwords are hashed with Argon2 and must be at least 12 characters and pass Django's validators; we also reject passwords containing the email name.

**Q: Why sessions and not JWT?**
Say: Easy revocation (users can list and end sessions), HttpOnly cookies are safer for the web, and the mobile app can reuse the cookie jar. Trade-off: third-party API clients would need a token scheme later (ADR-005).

**Q: How does registration prevent abuse?**
Say: Duplicate email and display-name checks (case-insensitive), a block on disposable email domains and reserved names, rate limits, and email verification with a 6-digit code that expires in 10 minutes, locks after 5 wrong tries and has a 60-second resend cooldown.

**Q: What if the verification email fails to send?**
Say: Registration is rolled back and the API returns 502 `email_delivery_failed`. The UI never says "email sent" unless the mail backend accepted it. In development the code is printed to the console and the UI says exactly that.

**Q: How do you create the first admin?**
Say: `python manage.py create_admin --email you@example.com --name "Admin"` prompts for a password and creates an active administrator. Later staff roles require a second administrator's approval (maker-checker).

## Core features

**Q: Explain the project review workflow.**
Say: A creator builds a draft, submits it (confirming accuracy), a reviewer is assigned, then approves, requests changes or rejects; approved projects are published. Every step is stored as a review event. The state machine is in `docs/SYSTEM_DESIGN.md`.

**Q: How do payments work?**
Say: The flow is built: quote, initiate, provider event (webhook), ledger posting, receipt. Today only a mock provider exists, so no real money moves. Events are signature-checked and processed once; writes carry unique idempotency keys so retries do not double-post.

**Q: Why a double-entry ledger?**
Say: Every movement is a balanced set of entries, entries are immutable (the model raises on update or delete), and corrections are reversals. That gives an audit trail and makes reconciliation with provider statements possible.

**Q: How do refunds and payouts stay safe?**
Say: Maker-checker: one staff member requests or reviews, another records the result. Finance reviewer role is separate from administrator.

**Q: How do notifications work?**
Say: `notify_user` creates a deduplicated notification (unique per recipient and key). After the database commit it sends a push through the Expo push service to the user's registered devices in a background thread, and never fails the request if push fails. Invalid device tokens are removed automatically.

## API design

**Q: How do you handle errors?**
Say: One shape everywhere: `{code, detail, ref?}`. A central handler turns database errors into safe responses (value out of range, conflict, schema outdated, database unavailable) and logs unexpected errors with a reference ID the user can quote.

**Q: How do you version and document the API?**
Say: Path versioning (`/api/v1`). There is an endpoint map in `docs/API_OVERVIEW.md`. An OpenAPI schema is on the roadmap (drf-spectacular).

**Q: How do you stop abuse of public endpoints?**
Say: Scoped throttles (login, register, verification, password reset, availability checks, comments, polls, follows), backed by Redis in production.

## Performance and scale

**Q: Will it scale?**
Say: The API is stateless once Redis holds throttles and media moves to object storage, so it scales horizontally behind a load balancer. The database is the first bottleneck. We have not run a load test, so we cannot quote throughput.
What we did: persistent DB connections, cached sessions, cached public stats (60 s), GZip, select/prefetch related queries.

**Q: What was the hardest bug?**
Say: A 500 on saving and submitting projects with PostgreSQL only: `FOR UPDATE cannot be applied to the nullable side of an outer join`. Our tests ran on SQLite, which ignores row locks. Fix: lock only the project row (`select_for_update(of=("self",))`). Lesson: add Postgres to CI (on the roadmap).

## Honest limits
- Only a mock payment provider; no live money.
- Media stored on local disk, so single instance only.
- No load test, no error tracking yet.
- Email needs real SMTP configured (see `backend/EMAIL_SETUP.md`).
