# Stage 1 — Roles and campaign categories baseline

## Decisions implemented

- Creator and Investor/Backer remain contextual user capabilities; do not add a mutually-exclusive `User.role` field. A person can create and back campaigns.
- Staff permissions remain audited `StaffRoleAssignment` grants. Product-facing roles map to existing grants: Reviewer → `verification_reviewer`; Finance Admin → `finance_reviewer`; Super Admin → `administrator`. Moderator, Support and Security Admin remain separate operational capabilities and do not imply Super Admin.
- Live campaign models are Donation and Reward. Equity is represented in the catalog as `coming_soon` only. Lending is a legacy disabled model and is not exposed as a current category.
- Serializer validation uses one centralized availability policy. Equity and legacy Lending remain blocked for create/update.

## Deliberately not changed

- No destructive database migration or role rewrite. Existing staff grants and audit history are preserved.
- No payment, checkout, investment, or equity transaction behavior was added.
- Existing permission checks remain authoritative; the product-role mapper is for consistent presentation, not authorization.

## Follow-up before Stage 1 can be called complete

- Audit every admin endpoint and frontend route against the role matrix.
- Add UI-level category presentation for the Equity waitlist concept, without enabling transactions.
- Run Django tests and migration checks in the project's Windows environment.
