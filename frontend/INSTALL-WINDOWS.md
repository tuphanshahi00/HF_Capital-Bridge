# Install over the old frontend (Windows)

This folder REPLACES the old `capital-bridge\frontend`. Do not merge it into the old one:
the old folder still has `src/lib/api.js`, `main.jsx` and an old package.json, and Vite
resolves `api.js` before `api.ts`, which causes "No matching export in src/lib/api.js" and
the missing `framer-motion` error.

1. Close the dev server. Rename or delete the old `capital-bridge\frontend` folder.
2. Copy this `frontend` folder to `capital-bridge\frontend`.
3. In PowerShell:
       cd capital-bridge\frontend
       npm install
       npm run dev
4. Open http://127.0.0.1:5173/
Django must run on 127.0.0.1:8000 and allow the Vite origin:
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
