# Stage 2 — Admin navigation access alignment

## Scope
Align the frontend admin panel's visible navigation and direct-tab behavior with the staff-role scopes already enforced by Django REST Framework. This is a user-interface layer only; it is not an authorization boundary.

## Role-to-section mapping

| Admin section | Allowed active staff roles |
|---|---|
| Overview | Any active staff role; superuser |
| Review queue | administrator, verification_reviewer |
| All projects | administrator, verification_reviewer, moderator |
| Users | administrator, support |
| Reports | administrator, verification_reviewer, moderator |
| Payments | administrator, finance_reviewer |
| Support | administrator, support |
| Audit log | administrator, security_admin |

The mapping follows the API permission classes in `backend/apps/adminops/permissions.py` and the endpoint permissions in `backend/apps/adminops/views.py`. Superusers receive all sections, consistent with the backend's `_has_any_role` behavior.

## Changes
- Added `frontend/src/lib/adminAccess.ts` as the centralized UI access map.
- Updated `frontend/src/pages/Admin.tsx` to render only sections allowed by the signed-in user's active `roles` and `is_superuser` state.
- Direct navigation to a known but unauthorized tab is redirected to `/admin` (overview).
- Existing backend permission classes and endpoint authorization were not weakened or replaced.

## Verification notes
- Frontend typecheck/build must be run for this stage; record exact results in the delivery report.
- Django API tests must be run in an environment with the backend dependencies installed. If unavailable, that limitation must be stated; do not treat Python compilation as a substitute for Django tests.
- Manual role-matrix/API checks remain required in a configured environment.

## Known boundary
This stage does not implement new KYC queues, account linking, investor workflows, or new backend permissions. API authorization remains the source of truth if frontend state is stale or manipulated.
