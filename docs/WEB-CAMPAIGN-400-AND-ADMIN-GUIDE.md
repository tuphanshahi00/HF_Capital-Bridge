# Web campaign 400 diagnostics and Admin access guide

## What the browser console is telling you

- The React DevTools download notice is informational and is not an application error.
- HTTP 400 from `PATCH /api/v1/campaigns/<slug>/studio/` means Django REST Framework rejected the submitted campaign fields. Common causes are invalid nested budget/milestone/FAQ/reward rows, budget allocations exceeding the goal, invalid dates/amounts, or trying to edit a campaign while review has locked it.
- HTTP 400 from `POST /api/v1/campaigns/<slug>/submit/` is also a validation response when submission requirements are incomplete. The backend requires title, summary, story, category, beneficiary name and relationship, positive goal, recorded beneficiary consent, cover media, budget rows within the goal, milestones, beneficiary authority/consent evidence, and an active reward tier for Reward campaigns.
- A 400 is not proof of a server crash. The exact response JSON in DevTools > Network > request > Response is required to identify which validation rule fired. Do not retry the same invalid payload repeatedly.

## Frontend changes in this fix

- Nested DRF validation payloads now render their field path and message instead of the unhelpful generic `Request failed (400)`.
- Project submission readiness now checks beneficiary relationship, positive goal, budget total against goal, a valid beneficiary evidence type/status, and active reward tiers where applicable.
- The Submit for review button stays disabled until the local readiness checklist and explicit accuracy confirmation are complete. The backend remains authoritative and can still reject stale or changed data.
- On server-side validation failures, the project editor displays the returned field-level messages in the submission panel.

## How to reproduce and diagnose a remaining 400

1. Sign in with the verified creator account that owns the project.
2. Open the project in Creator workspace and inspect the Basics, Story, Rewards, Plan, Media and Evidence steps.
3. Save one section at a time. If a save fails, read the field-specific toast; it now includes nested DRF detail.
4. On Submit, complete every readiness item, then confirm accuracy.
5. If a 400 remains, open browser DevTools > Network, select the failing `studio/` or `submit/` request and copy its Response JSON (redact personal data and cookies). The HTTP status alone cannot identify the failing field.

## Admin dashboard navigation

- Local development: `http://localhost:5173/admin` (or the configured Vite host/port).
- Deployed site: `https://<your-frontend-domain>/admin`.
- Sign in first. An unauthenticated visitor is redirected to `/login?next=/admin`.
- Only users with an active staff role or `is_superuser` can enter. Ordinary creators/backers are correctly denied.
- Section visibility follows active roles: `administrator` (all), `verification_reviewer` (review, KYC, ideas, reports), `moderator` (ideas, reports), `support` (users, support), `finance_reviewer` (payments), and `security_admin` (audit). A superuser sees all sections.
- The frontend navigation is only a convenience; Django API permissions remain authoritative. Do not grant staff roles merely to make the menu appear. Assign them through the approved staff administration process.

## Verification boundary

The frontend regression tests cover nested error formatting. Django campaign studio API tests could not be executed in this workspace because Django dependencies are not installed. A live backend request/response is still required to determine the exact cause of any remaining 400 for campaign `olx-d38jb`.
