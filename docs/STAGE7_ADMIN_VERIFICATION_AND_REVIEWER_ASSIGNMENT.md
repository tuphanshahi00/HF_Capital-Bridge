# Stage 7 — Admin verification and reviewer assignment

## Objective

Complete the campaign review workflow in the Admin web panel so reviewers can inspect campaign information and private beneficiary evidence, administrators can assign eligible reviewers, and all decisions continue to be enforced by the backend.

## Delivered

- Added administrator-only reviewer assignment controls to the campaign review queue.
- Eligible reviewers are loaded from the existing Admin users endpoint and filtered to active accounts with an active `verification_reviewer` role.
- Assignment calls the existing `/campaigns/:slug/review-assignment/` endpoint. Assignment notes are optional and assignment events remain in the append-only campaign review history.
- Added lazy-loaded review history per campaign, avoiding a request for every queue item until a reviewer expands the history section.
- Added lazy-loaded private beneficiary evidence per campaign, including file name/type/size, current evidence status, prior review note, and an authenticated download link.
- Added evidence decisions through the existing `/campaigns/:slug/evidence/:evidence_id/review/` endpoint. Reasons are required by the UI for changes-requested and rejected decisions, matching backend validation.
- Added campaign story, beneficiary, budget and milestone details to the private review card.
- Disabled the Approve action until the backend-reported beneficiary verification status is `verified`; the backend remains authoritative and still validates the decision.
- Added identity-case counters and local filters for applicant type, case status, name and email.
- Replaced the duplicate, incomplete Content Studio review queue with a link to the full Admin review workspace. This also removes its broken link to non-public campaign pages.

## Authorization alignment repair

The Admin panel already treats an authenticated superuser as a platform administrator, but campaign review queue, reviewer assignment and campaign review object permissions previously required a separate `administrator` staff-role grant. This created a UI/API mismatch for a superuser account without that grant.

The campaign review queue, assignment endpoint and `can_review_campaign` permission now consistently treat an active authenticated superuser as a platform administrator. Non-superuser staff still need the explicit active administrator or verification-reviewer role. Reviewer assignment still requires the selected user to have an active verification-reviewer role. Email verification and campaign-state requirements remain in force.

A backend regression test was added for a superuser without a separate staff-role assignment: the user can list the campaign review queue, assign a qualified reviewer, and record a review decision.

## Security boundaries

- Private evidence files remain protected by the backend `CampaignEvidenceFileView`; the UI links to that authenticated endpoint and does not expose storage paths.
- Evidence review is still restricted to an administrator or the assigned/unassigned eligible reviewer according to backend campaign state and assignment rules.
- Campaign approval still requires verified beneficiary evidence and confirmed beneficiary consent.
- Identity verification still requires the independent second-administrator finalization step.
- No payment, refund, payout, equity, or bank-account workflow was enabled.
- KYC provider onboarding remains disabled; the Admin KYC queue displays provider workflow metadata only, not identity documents.

## Regression compatibility

- Existing campaign review assignment, reviewer scoping, review-history and evidence authorization endpoints are reused.
- Existing non-assignee reviewer restrictions remain unchanged.
- The Stage 6 Creator Workspace, its shared editor base paths, and the Stage 5 Investor panel remain in the source.
- Earlier Stage 0–6 baseline files are retained in the complete project archive.

## Verification record

- Python syntax / `compileall`: run in the Stage 7 build environment; see handoff report.
- TypeScript/TSX syntax transpilation: run for all changed frontend files; see handoff report.
- Django test suite: not executable in this environment because Django is not installed. The user should rerun the full suite on Windows in the isolated test settings. The Stage 7 regression test increases the targeted campaign test count by one.
- Frontend `npm ci`: dependency installation timed out; full `tsc --noEmit` and Vite production build remain unverified.
- PostgreSQL-specific concurrency and row-lock tests: not run here; verify against an isolated PostgreSQL test database before production.
