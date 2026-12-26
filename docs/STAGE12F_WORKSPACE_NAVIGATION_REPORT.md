# Capital Bridge — Stage 12F Implementation Report

**Milestone:** Stage 12F — Bottom Navigation & Role-Based Dashboards  
**Date:** 26 December 2026  
**Source:** Latest delivered Stage 12E project archive  
**Status:** Source implementation complete; full native build/device verification pending.

## Summary

Stage 12F updates the existing Expo application in `mobile/`. It does not scaffold a second mobile app and does not change backend or web application runtime behavior.

The mobile bottom navigation now presents five user-facing destinations: **Home, Explore, Projects, Updates and Profile**. Existing internal route identifiers are preserved (`Home`, `Discover`, `Following`, `Inbox`, `Profile`) to avoid breaking route references. The existing `Following` tab now renders the combined Creator / Backer workspace.

## Creator workspace

- Reads the authenticated `/api/v1/campaigns/mine/` endpoint.
- Shows total, live, in-review, needs-attention and draft counts from actual backend campaign status values.
- Lists the user's own, team and organization-managed campaigns returned by the backend endpoint.
- Offers project creation only for email-verified accounts, matching the backend's submission requirement.
- Opens campaign details only for backend-public states: `published`, `active`, `completed`, and `expired`.
- Private draft and review states show status guidance rather than trying to open a public campaign route.
- Displays raised/goal values only when a confirmed amount is present; malformed or hidden amounts are not represented as zero activity.

## Backer workspace

- Reads `/api/v1/community/follows/` and `/api/v1/finance/donation-intents/` only for email-verified users, matching backend permission rules.
- Displays followed projects and server-returned contribution records.
- A contribution counts as confirmed only when `verified === true` and `status === "succeeded"`, consistent with the backend serializer's `verified` field.
- `created` and `pending` intents appear separately and are excluded from confirmed contribution counts.
- Failed, cancelled, refunded and unverified records are not counted as successful contributions.
- No payment checkout, simulated contribution, payout action or transaction-success UI was added.

## Navigation and security

- Workspace selector is contextual: one account can be both a creator and a backer; the UI does not assign an exclusive permanent role.
- The account-specific workspace subtree is keyed by user ID so one account's private data cannot briefly remain visible after another account signs in.
- Private workspace requests use `useLoad` without an AsyncStorage cache key.
- Reviewer, finance-admin, administrator and super-admin tooling is not exposed in mobile navigation. Server-side authentication and resource-level permissions remain authoritative.
- Guest users see the existing sign-in/register gate. Email verification is required before backer history/follow endpoints and creator submission actions.

## Other changes

- Added `mobile/src/workspace.ts` pure helpers for API response normalization, creator status summaries, public campaign state checks, and confirmed/pending contribution filtering.
- Added `mobile/src/screens/ProjectsHub.tsx`.
- Updated `mobile/App.tsx` tab labels, icons and screen component.
- Added a Home shortcut to the Creator / Backer workspace.
- Added `scripts/tests/stage12f-workspace.test.mjs` and `npm run test:stage12f`.
- Updated the previous Stage 12E version assertion to require synchronized app/package/lock versions and prevent Android `versionCode` rollback.
- Bumped mobile package/app version to `0.6.0`; Android `versionCode` is `6`.
- Updated root/mobile documentation and the progress log.

## Verification results

| Check | Result |
|---|---:|
| Stage 12B–12F contract regression suite | **48/48 PASS** |
| Mobile pure-unit tests | **11/11 PASS** |
| New Stage 12F workspace tests | **11/11 PASS** |
| Stage 11 platform preflight | **20/20 PASS** |
| Vercel deployment preflight | **12/12 PASS** |
| Modified TypeScript/TSX syntax transpilation | **4 files PASS** |
| Project/mobile JSON manifests | **5 files PASS** |
| Python backend syntax compilation | **PASS** |
| ZIP integrity | **PASS** (final archive validation)

### Not run / blocked

- Full `npm run mobile:typecheck`: **BLOCKED**. `mobile/node_modules` is absent, so `expo/tsconfig.base` and React Native/Expo typings cannot be resolved. The compiler output is dependency/config-resolution failure, not a successful typecheck.
- Expo Doctor / Metro bundle: **NOT RUN** because mobile dependencies are not installed.
- APK build: **NOT GENERATED**. No Android SDK/ADB, EAS CLI/login session or configured project API URL is available in this environment.
- Physical Android/iOS testing and live API integration: **NOT RUN**.
- Django runtime tests and migrations: **NOT RUN** because Django is not installed in the current Python environment.

## Build APK for Android

One-time PowerShell setup (run from the project root):

```powershell
cd mobile
npm ci
npm install --global eas-cli
eas login
eas init
eas env:set --name EXPO_PUBLIC_API_URL --value "https://YOUR-REAL-BACKEND-HOST/api/v1" --environment preview --visibility plaintext
```

Use the real deployed HTTPS API hostname. Do not use the placeholder.

For every new APK after a code change, run from the project root:

```powershell
npm run mobile:apk
```

The EAS `preview` profile is configured with `distribution: internal` and Android `buildType: apk`. After the cloud build completes, download the `.apk` from the EAS build page onto the Android phone and install it.

## Development checks

```powershell
# Stage 12F contracts (project root)
npm run test:stage12f

# Mobile checks (project root)
npm run mobile:test
npm run mobile:typecheck
cd mobile
npx expo-doctor
cd ..

# Frontend
cd frontend
npm ci
npm run typecheck
npm run build

# Backend
cd backend
pip install -r requirements.txt
python manage.py check
python manage.py test --settings=config.settings.test
```

## Git status

No commit was created. The supplied source came from ZIP archives without `.git` metadata, and no GitHub remote was connected. No commit hash is claimed.

## Scope boundaries

No backend endpoint, permission, database table, migration, frontend runtime, payment provider, payout workflow, identity-verification provider or legal category policy was changed in this stage. Equity and Lending remain disabled; no financial transaction UI was activated.
