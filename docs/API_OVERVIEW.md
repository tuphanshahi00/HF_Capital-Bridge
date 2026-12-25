# API overview

Base path `/api/v1`. JSON in and out. Auth is a session cookie plus a CSRF token: call `GET /auth/csrf/` and send the returned token as `X-CSRFToken` on POST, PATCH and DELETE. Errors look like `{ "code": "...", "detail": "...", "ref": "..." }` (`ref` only for unexpected server errors). Lists return either an array or `{ "results": [...] }`.

Throttled scopes return `429`. Unknown routes return JSON `404`.

| Prefix | Purpose | Main routes |
|---|---|---|
| `/auth/` | Accounts | `csrf/`, `register/`, `verify-email/`, `resend-verification/`, `availability/`, `login/`, `logout/`, `me/`, `avatar/`, `sessions/`, `password/change/`, `password/reset/request/`, `password/reset/confirm/`, `deactivate/` |
| `/campaigns/` | Projects | list `""` (query: `q`, `category`, `sort`), `stats/`, `mine/`, `review-queue/`, `updates/mine/`, `<slug>/`, `<slug>/studio/`, `<slug>/media/`, `<slug>/evidence/`, `<slug>/submit/`, `<slug>/review/`, `<slug>/publish/`, `<slug>/team/`, `<slug>/updates/` |
| `/organizations/` | Organizations | list/create, `<id>/`, `<id>/members/`, `<id>/invitations/`, `<id>/evidence/`, `invitations/accept/`, `<id>/transfer-ownership/` |
| `/community/` | Social | `follows/`, `feed/`, `notifications/`, `notifications/read-all/`, `campaigns/<slug>/comments/`, `.../report/`, `polls/`, `polls/vote/`, `moderation/comment-reports/`, `devices/` (push tokens) |
| `/payments/` | Checkout (mock provider) | `options/`, `quote/`, `initiate/`, `status/`, `contributions/` |
| `/finance/` | Money back office | `donation-intents/`, `refunds/`, `payouts/`, `ledger/`, `reconciliations/`, `creator-summary/`, `creator-backers/`, `contributions/<id>/receipt/` |
| `/fulfilment/` | Rewards | `backer/orders/`, `orders/survey/`, `orders/shipping/`, `creator/orders/`, `campaigns/<slug>/survey-questions/` |
| `/admin/` | Staff | `dashboard/`, `users/`, `creators/`, `campaigns/`, `organizations/`, `payments/`, `refunds/`, `payouts/`, `reports/`, `staff-role-requests/`, `audit-logs/`, `support/`, `feedback/`, `security/...`, `analytics/` |
| `/cms/` | Content | `pages/<slug>/`, `articles/`, `articles/<slug>/`, `manage/...` |
| `/health/` | Ops | `""`, `live`, `ready` (outside `/api/v1`) |

## Permissions in short
- Public: project list and detail, stats, CMS pages and articles, health.
- Signed in and email verified: follow, comment, notifications, create projects, devices.
- Creator or project team: studio, media, evidence, submit, updates, fulfilment views.
- Staff roles gate `/admin/`, review queues, refunds, payouts, moderation and CMS management.

## Conventions
- Slugs identify projects in URLs; UUIDs identify everything else.
- Money is sent and returned as decimal strings in NPR.
- Never rely on field order. Add fields without breaking clients; breaking changes need `/api/v2/`.
- Generated reference (OpenAPI) is not set up yet. Adding `drf-spectacular` is listed in `ROADMAP.md`.
