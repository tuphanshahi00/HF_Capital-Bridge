# Capital Bridge — Stage 0 stabilization notes

## Changes made

- Fixed `frontend/src/components/Developer.tsx` to consume the actual `DEVELOPERS` array exported by `frontend/src/config/developer.ts`.
- Removed references to configuration fields that do not exist (`stack` and `location`). The component now uses its existing technology-orbit data for the stack animation and displays all configured developer names.
- Made the animated code sample and technology marquee derive from the actual team configuration and component stack.
- Removed unresolved Git merge-conflict markers from `.gitignore` and restored a standard ignore list for secrets, local environments, uploaded media, dependencies, and build output.
- Replaced the incomplete root `.env.example` with a safe development template. It contains placeholders only; it does not contain credentials.
- Added the missing Neon target-safety defaults (`NEON_TARGET_ENV`, `NEON_TARGET_BRANCH`, and `NEON_BACKUP_CONFIRMED`) required by the guarded Neon migration script.
- Added `docs/NEON_SETUP.md`, `docs/PHASE0_STATUS.md`, and `docs/SECURITY_BASELINE.md` to document safe database setup, audit results, and deployment security checks.
- Corrected stale setup documentation that referenced the removed `frontend-next` folder and updated the backend upgrade note to point to the actual full-stack setup.
- Changed root npm scripts to delegate to the real `frontend/` app and configured the root Vercel build output as `frontend/dist`, avoiding a root TypeScript build against a nonexistent root `src/` directory.

## Verification performed

- `cd frontend && npm run typecheck` — passed.
- `cd frontend && npm run build` — TypeScript passed, but Vite could not launch in this Linux inspection environment because the archive's `node_modules` contains Windows Rollup binaries and lacks `@rollup/rollup-linux-x64-gnu`.
- `npm ci --no-audit --no-fund` was attempted, but package installation did not complete because the package registry request timed out in this environment.
- `python -m compileall -q backend` — passed (syntax compilation only; does not import Django).
- `python -m unittest discover -s scripts/tests -v` — passed (7/7 database-safety tests after restoring the missing environment metadata and Neon setup documentation).
- Static migration graph inspection — 17 numbered migrations; no missing in-project dependency and no cycles. Django model/migration state was not verified.
- `npm ls --package-lock-only --depth=0` — passed.
- Backend runtime checks and Django app tests were not run because the uploaded Windows virtual environment is not portable to this Linux environment and Django is not installed in the inspection runtime.

## Important packaging notes

The delivered source archive intentionally excludes:

- `.env` (may contain credentials; use `.env.example` to create a fresh local file)
- `.git` (repository metadata and prior local working-tree state)
- `.venv` and `frontend/node_modules` (platform-specific installed dependencies; reinstall from the lockfiles)
- `backend/private-media` contents (uploaded/private evidence and media; preserve a separate secure backup if these are needed)

The source code, configuration, lockfiles, migrations, public assets, and project documentation are retained.

## Stage 3 KYC workflow foundation
- Added separate creator and investor identity-verification case records and APIs.
- Added reviewer queue, audit events and independent administrator finalization.
- KYC submission is feature-flagged off by default pending approved provider integration; no identity documents or national ID values are stored by this workflow.
- See `docs/STAGE3_KYC_WORKFLOW_FOUNDATION.md` for scope and verification boundaries.
