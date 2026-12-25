# Phase 0 — Stabilization status

Updated: 2026-12-25

## Completed

- Fixed the frontend developer showcase to use the exported `DEVELOPERS` collection.
- `frontend`: `npm run typecheck` passes.
- Frontend package-lock metadata is internally consistent (`npm ls --package-lock-only --depth=0`).
- Root npm scripts now delegate to `frontend/`; root `npm run typecheck` also passes. Root Vercel config explicitly targets `frontend/dist`.
- Python source compiles (`python -m compileall -q backend`).
- Repository-level database safety tests pass (7/7).
- Static migration graph inspection found 17 numbered migration files, no missing in-project dependencies, and no dependency cycles. The sole unresolved dependency belongs to Django's built-in `auth` app, as expected.
- Added missing Neon target-safety placeholders to `.env.example` and documented the direct migration URL and safe verification workflow in `docs/NEON_SETUP.md`.

## Blocked / not yet verified

- The Vite production build has not passed in the inspection environment. The archive's installed `node_modules` was created for Windows and does not contain the Linux Rollup optional binary. Running `npm ci` requires registry access; the registry was unreachable during the previous attempt. On the developer's Windows machine, reinstall from `frontend/package-lock.json` using `npm ci`, then run `npm run build`.
- Django checks, model/migration consistency (`makemigrations --check --dry-run`), and Django app tests were not run here. The archive's `.venv` is a Windows Python 3.15 environment and cannot be executed in this Linux runtime; Django is not installed in the available interpreter. Run `scripts/setup-windows.ps1` on Windows to create a native environment and run the isolated test suite.
- No live Neon connection or migration was attempted. This is deliberate; production or shared database state must not be changed during stabilization.

## Security / packaging

- Do not distribute `.env`, database URLs, secret keys, SMTP passwords, or other credentials.
- Keep private campaign evidence and identity documents in a secure backup; they are not included in source-code delivery archives.
- Keep `backend/private-media` outside public static/media hosting. Production should use private object storage and authorization-protected download routes for evidence.
- The production settings require PostgreSQL, explicit allowed hosts, HTTPS redirect, HSTS, and shared Redis configuration.

## Exit criteria

Phase 0 is not fully complete until a clean Windows install passes `npm ci`, `npm run typecheck`, `npm run build`, Django `check`, `makemigrations --check --dry-run`, and `manage.py test --settings=config.settings.test`, followed by a manual smoke test of the frontend and backend.
