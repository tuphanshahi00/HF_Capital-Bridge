# Capital Bridge frontend

React 18 + TypeScript + Vite frontend for the Capital Bridge Django API.

## Install and run

From this directory:

```powershell
npm ci
npm run dev
```

Open <http://127.0.0.1:5173>. Vite proxies `/api` and `/health` to `http://127.0.0.1:8000` by default. Set `VITE_DEV_API_TARGET` in `.env.local` only if Django runs at a different address.

## Build and checks

```powershell
npm run typecheck
npm run build
```

`npm run build` runs TypeScript checking, creates the Vite production bundle, and runs the post-build step.

## Backend dependency

The frontend expects the Django API to run at `http://127.0.0.1:8000`. The repository root `README.md` explains the full-stack setup.

## Before launch

- `src/config/site.ts`: set the support email and review site metadata.
- `src/content/legal.ts`: have Terms, Privacy, Cookies, Refunds, Guidelines, Prohibited and About content reviewed by qualified counsel.
- `src/config/developer.ts`: verify developer names, roles and public links.
