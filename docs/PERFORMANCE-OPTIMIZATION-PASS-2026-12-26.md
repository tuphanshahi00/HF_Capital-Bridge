# Capital Bridge performance optimization pass — 2026-12-26

## Scope
This pass addresses confirmed frontend request duplication, database-side platform totals, animation observer overhead, and duplicate session bootstrap requests in development.

## Changes
1. `frontend/src/lib/campaigns.ts`
   - Normalizes `sort=newest` to the API default.
   - Shares identical in-flight campaign-list requests.
   - Caches successful public list responses for 15 seconds.
   - Exposes `invalidateCampaignListCache()` for future mutation flows.
2. `backend/apps/campaigns/views.py`
   - Replaces Python iteration over public campaign rows with a PostgreSQL-side aggregate.
   - Preserves public NPR campaign filtering, confirmed gross less processed refunds (floored at zero), and per-campaign supporter totals.
   - Existing `PublicStatsTests` cover empty totals and public/confirmed/refund semantics.
3. `frontend/src/App.tsx`
   - Mutation observer processes only inserted element subtrees.
   - Coalesces observer work into one animation frame and cancels pending work on cleanup.
4. `frontend/src/lib/session.tsx`
   - Shares the initial `/auth/me/` request while it is in flight, avoiding a duplicate bootstrap request during React Strict Mode effect replay.

## Validation
- `node --experimental-strip-types --test frontend/scripts/*.test.mjs`: 9/9 passed.
- `python -m compileall -q backend/apps backend/config`: passed.
- Static assertions for the new optimization paths: passed.
- TypeScript typecheck: not run; `frontend/node_modules/.bin/tsc` is unavailable.
- Django API tests: not run; Django is not installed in this runtime.
- Live latency benchmarks: not run; no connection to the user's local or production backend/database is available from this workspace.

## Important limits
The local and production environments must be measured separately. This archive does not contain environment secrets or Git metadata. The earlier `/auth/login/` 403 still needs the actual response body (especially whether it says CSRF failed, invalid credentials, or permission denied); request deduplication does not fix that authorization failure.

## Git
No commit was created because this supplied source archive has no `.git` directory or configured remote. No commit is claimed.
