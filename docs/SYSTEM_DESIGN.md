# System design

## 1. Style

A **modular monolith**: one Django project exposing one versioned JSON API (`/api/v1`), consumed by two clients (React web app, Expo Android app). Domain boundaries are Django apps with their own models, serializers, views, URLs and tests. No microservices: the team is small and the data (ledger, reviews) needs transactional consistency.

## 2. Context diagram

```mermaid
flowchart LR
  G[Guest / Backer / Creator] -->|HTTPS| W[Web app - React SPA]
  G -->|HTTPS| M[Android app - Expo]
  S[Staff - reviewers, admins] -->|HTTPS| W
  W -->|/api/v1 JSON + session cookie + CSRF| API[Django REST API]
  M -->|/api/v1 JSON + session cookie + CSRF| API
  API --> DB[(PostgreSQL / Neon)]
  API --> C[(Redis cache - throttling, sessions)]
  API --> F[(Private media storage)]
  API -->|SMTP| E[Email provider]
  API -->|HTTPS push request| X[Expo push service]
  API -. future .-> P[Payment providers]
```

## 3. Containers

| Container | Tech | Responsibility |
|---|---|---|
| Web app | React 18, Vite 6, TypeScript strict, framer-motion, Tailwind (scoped), Recharts (lazy) | Public site, auth, user dashboard, project editor, admin panel, CMS studio |
| Web server | `scripts/serve.mjs` (Node, no dependencies) or Vercel | Static files with brotli/gzip, SPA fallback, `/api` proxy, long-lived caching for hashed assets |
| Android app | Expo SDK 58, React Native, React Navigation, Reanimated | Browse as guest, sign in to act, notifications |
| API | Django 6.1, DRF 3.18, gunicorn | All business logic and authorization |
| Database | PostgreSQL (Neon) in production, SQLite for local development and tests | System of record |
| Cache | Redis in production, local memory in development | Throttle counters, cached sessions, short-lived caches (public stats) |
| Media | Local `private-media/` directory (public avatars and CMS assets, private evidence) | Needs object storage for multi-instance production (see ROADMAP) |
| Email | Django SMTP backend (console backend in development) | Verification codes, password reset |
| Push | Expo push service | Remote notifications to Android |

## 4. Backend modules (Django apps)

| App | Owns |
|---|---|
| `core` | Health endpoints (`/health/`, `live`, `ready`), shared helpers, management commands (`doctor`, `check_database_connection`) |
| `accounts` | Users (email identity, UUID id), email verification, staff role assignments, sessions, avatar, password flows, `create_admin` and `test_account_email` commands |
| `organizations` | Organizations, memberships, invitations, verification evidence |
| `campaigns` | Projects, budget, milestones, FAQs, reward tiers, media, evidence, team, review events, updates |
| `finance` | Donation intents, ledger accounts / transactions / entries, refunds, payouts, reconciliations |
| `payments` | Quotes, attempts, provider events (mock provider today) |
| `fulfilment` | Reward orders, add-ons, survey questions, shipping, fulfilment events |
| `community` | Follows, comments, reports, polls, notifications, mobile device tokens, push sending |
| `adminops` | Staff dashboards, audit log, role-change requests, support, feedback, security evidence |
| `cms` | Pages, articles, media assets, revisions |

Dependency direction: `campaigns`, `finance`, `fulfilment`, `community` may depend on `accounts` and `organizations`; `adminops` reads across apps; nothing depends on `adminops`.

## 5. Key flows

### 5.1 Registration and sign-in
```mermaid
sequenceDiagram
  participant U as User
  participant C as Client
  participant A as API
  participant M as Mail
  U->>C: email, display name, password
  C->>A: GET /auth/availability/
  C->>A: POST /auth/register/
  A->>M: send 6-digit code (inside a transaction)
  alt send failed
    A-->>C: 502 email_delivery_failed (nothing saved)
  else sent
    A-->>C: 201 + honest delivery report
  end
  U->>C: enter code
  C->>A: POST /auth/verify-email/ (email, token)
  A-->>C: session cookie, user
```
Notes: five wrong codes lock the code; resend has a 60 s cooldown; the client always reads the CSRF token from `/auth/csrf/` and sends `X-CSRFToken`.

### 5.2 Project lifecycle
```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> submitted: creator submits (confirm accuracy)
  submitted --> under_review: reviewer assigned
  under_review --> changes_requested
  changes_requested --> submitted: creator edits and resubmits
  under_review --> rejected
  under_review --> approved
  approved --> published: publish
  published --> active
  active --> paused
  paused --> active
  active --> completed
  active --> expired
  draft --> cancelled
  rejected --> [*]
  completed --> [*]
  expired --> [*]
  cancelled --> [*]
```
Each transition is recorded as a `CampaignReviewEvent` or audit event.

### 5.3 Contribution and money (built, provider disabled)
```mermaid
sequenceDiagram
  participant B as Backer
  participant A as API
  participant P as Provider (mock)
  participant L as Ledger
  B->>A: POST /payments/quote/
  B->>A: POST /payments/initiate/
  A->>P: create attempt
  P-->>A: signed provider event (webhook)
  A->>A: verify signature, deduplicate event
  A->>L: append balanced ledger entries
  A-->>B: receipt available
```
Rules: ledger entries are append-only and balanced; a provider event is processed once (unique event id); refunds and payouts need a second reviewer.

### 5.4 Notifications
`notify_user()` creates one `Notification` per `dedupe_key`. After the database commit it triggers a background push to the user's registered Expo tokens. The Android app also polls `/community/notifications/` every 25 s while open, as a fallback when push is not configured.

## 6. Cross-cutting design

### Security
- Server sessions in HttpOnly, SameSite=Lax cookies, `Secure` in production; CSRF on every unsafe request.
- Passwords hashed with Argon2; validators plus an email-name check.
- Rate limits per scope (login, register, verification, password reset, availability, community actions) backed by Redis in production.
- Private files served only through authorized endpoints; shipping addresses and survey answers encrypted with `PRIVATE_DATA_ENCRYPTION_KEY`.
- Row locks use `select_for_update(of=("self",))` so Postgres does not reject joins.
- Staff actions are audited; role changes and refunds/payouts follow maker-checker.
- Details and checklist: `SECURITY_BASELINE.md`.

### Error handling
All API errors share `{code, detail, ref?}`. A central handler maps database problems to safe responses (`value_out_of_range`, `conflict`, `database_schema_outdated`, `database_unavailable`) and logs unexpected errors with a reference the user can quote.

### Performance
- Web: route-level code splitting, charts lazy-loaded, compressed static files, immutable caching, responsive WebP images, CSS scroll-driven parallax, prefetching of off-screen background images.
- API: cached public stats (60 s), cached sessions, persistent DB connections (`DB_CONN_MAX_AGE=60`), GZip middleware, CSRF token cached client-side.
- Mobile: cached Home list, skeleton loaders, native-driver animations (Reanimated).

### Observability (current and planned)
Current: structured error `ref`s in logs, health endpoints, `doctor` command. Planned: error tracking (Sentry), request metrics, uptime monitor, log shipping. See `DEPLOYMENT.md`.

### Configuration
Twelve-factor style: all settings from environment variables (`.env.example` lists them). Settings modules: `base`, `development`, `production`, `test`. The backend refuses to start without a real `SECRET_KEY`, and in production without an SMTP email backend; cookies are `Secure` in production.

## 7. Deployment view

```mermaid
flowchart TB
  subgraph Edge
    CDN[Vercel or Node server - static web app]
  end
  subgraph App
    GU[gunicorn x N - Django API]
  end
  subgraph Data
    PG[(Neon PostgreSQL pooled)]
    PGM[(Neon direct URL - migrations only)]
    R[(Redis)]
    OBJ[(Object storage - planned)]
  end
  CDN -->|/api proxy| GU
  GU --> PG
  GU --> R
  GU --> OBJ
  CI[CI pipeline] --> PGM
```

## 8. Capacity and scaling notes
Stateless API behind a load balancer scales horizontally once sessions and throttles are in Redis and media is in object storage. The database is the first bottleneck: use the pooled Neon endpoint for the app, a direct endpoint for migrations, and add indexes from slow-query evidence. No load test has been run yet.

## 9. Known gaps
- Media is on local disk (not multi-instance safe).
- No error tracking or metrics yet.
- Mock payment provider only.
- Android app not yet verified on a device.
