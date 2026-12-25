# Stage 6 — Creator Workspace (web)

## Objective

Give creators a distinct, authenticated workspace without duplicating the existing project editor, inventing financial functionality, or weakening the campaign verification and publishing gates. The mobile application remains out of scope.

## Delivered

- Added a dedicated `/creator` workspace with responsive navigation using the existing `AppShell`, design tokens, session state, API client, and settings components.
- Added sections for overview, projects, project updates, reward orders, notifications, creator verification, and account settings.
- Added creator project routes: `/creator/projects`, `/creator/new`, and `/creator/projects/:slug`.
- Reused the existing `NewProject` and `ProjectEditor` rather than creating a second project editing implementation. Both accept a configurable base path so legacy `/dashboard/ideas` routes continue working.
- Updated settings navigation to accept a base path. Existing Dashboard settings remain on `/dashboard/settings`; Investor settings use `/investor/settings`; Creator settings use `/creator/settings`.
- Updated the public start-project links and account navigation to route authenticated creators to `/creator/new` and `/creator/projects`.
- Added a creator-facing publish action when a campaign reaches `approved`. It calls the existing `/campaigns/:slug/publish/` endpoint; server-side requirements remain authoritative. The UI explains that finalized creator verification and a cover image are required, and that payment collection remains disabled.
- Creator overview and lists use `/campaigns/mine/`; updates use `/campaigns/updates/mine/`; reward fulfilment records use `/fulfilment/creator/orders/`; verification uses `/auth/me/verification-cases/`; notifications use `/community/notifications/`.

## Security and product boundaries

- Campaign ownership/team/organization authorization remains enforced by existing backend endpoints.
- The publish endpoint still requires an approved campaign, finalized creator identity verification, and a cover image. This frontend does not bypass or replace those checks.
- Identity-provider onboarding remains disabled. The workspace does not collect ID images, ID numbers, bank credentials, or payment credentials.
- Reward orders are shown as existing fulfilment records only. No new order, payment, checkout, or payout processing was added.
- Payment collection remains disabled. Equity-based functionality remains outside the workspace.
- Bank account linking and payout setup are intentionally not implemented in this stage because no approved secure provider flow is available in the current project scope.

## Regression compatibility

- Existing `/dashboard` routes and their personal/backer dashboard remain in place.
- Existing `/dashboard/ideas/new` and `/dashboard/ideas/:slug` project editor routes retain their default base path.
- The shared Settings component defaults to `/dashboard/settings`, preserving current Dashboard links.
- Investor Settings now pass `/investor/settings` as their base path; Creator Settings pass `/creator/settings`.
- Investor, Admin, and Stage 0–5 backend changes are retained from the Stage 5 test-fix ZIP used as the source for this stage.

## Verification record

- TypeScript/TSX syntax transpilation: recorded separately in the Stage 6 build log.
- Frontend `npm ci`: attempted in the build environment but timed out; complete dependency installation did not finish.
- Full `tsc --noEmit` and Vite production build: not verified in this environment because dependencies did not finish installing.
- Django tests/system checks: no backend application code or migrations were changed in this stage; the user's pending Stage 5 backend test rerun remains the authoritative runtime verification for that branch.
- Manual browser/end-to-end testing: not available in this environment and must be completed after local installation.

## Next verification

On Windows, from `frontend`, run `npm ci`, `npm run typecheck`, and `npm run build`. Then sign in with an email-verified creator and verify `/creator`, `/creator/projects`, `/creator/new`, `/creator/projects/:slug`, `/creator/updates`, `/creator/orders`, `/creator/notifications`, `/creator/verification`, and `/creator/settings/profile`. Confirm the backend rejects publication until all verification requirements are satisfied.
