# Capital Bridge — Stage 12D delivery report

**Date:** 26 December 2026  
**Scope:** Mobile authentication, verification, password reset, profile and account security  
**Source:** Latest Stage 12C project archive with the recovered existing `mobile/` application retained  
**Implementation status:** Source changes complete; full dependency-backed and device verification pending

## Summary

Stage 12D upgrades authentication and account management inside the existing Expo/React Native application. No parallel or replacement mobile application was created. The React/Vite frontend and Django backend runtime source were preserved. Existing backend routes and security contracts were used without introducing mock behavior.

## Changes made

### 1. Sign-in and registration

- Redesigned the existing authentication screen with a premium navy/blue/cyan brand surface, animated entrance, clear mode switch, responsive form spacing and accessible touch targets.
- Added password visibility controls and a registration confirmation field.
- Added local validation for email format, name length, password minimum length and matching confirmation.
- Connected email/name availability checks to the actual `/auth/availability/` endpoint, and guarded against stale availability responses.
- Sends only `email`, `display_name` and `password` to the backend; confirmation is never sent or stored.
- Corrected an unverified-login edge case: the Django login endpoint reports this as HTTP 403 with a detail string, so the app now routes to email verification for that response as well as the structured registration error.
- Preserved credentialed Django session cookies and CSRF handling.

### 2. Email verification

- Reworked verification UI around the backend's six-digit token contract.
- Added numeric-only input, one-time-code autofill hint, resend feedback and cooldown countdown using the response's `retry_after`.
- Preserved `/auth/verify-email/` and `/auth/resend-verification/` exactly.

### 3. Password reset

- Reworked the native reset-request screen, client-side email validation, loading/error/success states and delivery feedback.
- Uses `/auth/password/reset/request/` only. The link is issued by Django and completed using the existing web `/reset-password?uid=...&token=...` page and `/auth/password/reset/confirm/` endpoint.
- No fake reset tokens or fake email-sent success are introduced. Console-only email backend response is shown as such by the server's delivery message.

### 4. Profile

- Reworked the native profile header, email verification status, avatar controls and profile editor.
- Added location and website fields supported by the existing backend profile serializer.
- Added avatar removal with the supported `DELETE /auth/avatar/` endpoint.
- Matched the client-side avatar-size limit to the backend's 2 MB limit.

### 5. Account & security

- Added `AccountSettings` to the existing native stack and linked it from Profile.
- Added current password, new password and confirmation inputs.
- Uses `POST /auth/password/change/`. After success, the app clears its current session and returns to the signed-out state because the backend invalidates the current Django session after a password change.
- Added server-backed active-session inventory and revocation using `GET /auth/sessions/` and `DELETE /auth/sessions/{opaque_id}/`.
- The current session cannot be revoked from the session list. A backend `501` response is presented as unavailable session-management configuration rather than an empty list.

### 6. Project metadata and documentation

- App version set to `0.4.0`; Android `versionCode` set to `4`.
- Synchronized mobile package and lockfile versions.
- Added `npm run test:stage12d` and its dependency-free source-contract suite.
- Updated root/mobile READMEs, architecture progress log and verification report.
- APK command now uses the standard globally installed `eas` CLI executable (`eas build ...`).

## Files changed

- `mobile/src/screens/AuthScreen.tsx`
- `mobile/src/screens/Profile.tsx`
- `mobile/src/screens/AccountSettings.tsx` (new)
- `mobile/src/nav.ts`
- `mobile/src/types.ts`
- `mobile/src/session.tsx`
- `mobile/App.tsx`
- `mobile/app.json`
- `mobile/package.json`
- `mobile/package-lock.json`
- `scripts/stage12d-auth-account.test.mjs` (new)
- root `package.json`, `README.md`
- `mobile/README.md`
- `docs/STAGE12D_AUTH_ACCOUNT.md`
- `docs/PROGRESS_LOG.md`
- `docs/IMPLEMENTATION_VERIFICATION.md`

No backend Python application code, migrations, web runtime pages, payment behavior, KYC providers, escrow, equity transactions or role permissions were modified.

## Verification outcomes

| Check | Result |
|---|---:|
| Stage 12D auth/account source-contract tests | 8/8 PASS |
| Stage 12C onboarding regression | 6/6 PASS |
| Stage 12B mobile integration tests | 7/7 PASS |
| Stage 12B design-token tests | 6/6 PASS |
| Existing mobile pure unit tests | 8/8 PASS |
| Stage 11 static preflight | 20/20 PASS |
| Vercel deployment preflight | 12/12 PASS |
| TypeScript/TSX parser scan | 39 files, 0 syntax diagnostics |
| Project JSON configuration validation | PASS |

The suites above are source/contract and preflight checks. They do not replace a full React Native typecheck, Metro bundle or device test.

### Not run / blocked

- Full `tsc --noEmit`: `mobile/node_modules` is absent, so the Expo/React Native dependency type declarations are unavailable.
- Expo Doctor and Metro bundling: not run without installed dependencies.
- Live Django API integration: not run; server/database and real account/email service are not attached to this execution environment.
- Android/iOS device tests: not run.
- Android APK: not generated in this session. The workspace does not have Android SDK, an authenticated EAS account/project, signing credentials or the deployed HTTPS API URL in the EAS `preview` environment.

## Build an APK on Windows

From repository root:

```powershell
npm ci --prefix mobile
```

One-time EAS setup, from `mobile/`:

```powershell
npm install --global eas-cli
eas login
eas init
eas env:set --name EXPO_PUBLIC_API_URL --value "https://YOUR-REAL-BACKEND-HOST/api/v1" --environment preview --visibility plaintext
```

For every later mobile update, from repository root:

```powershell
npm run mobile:apk
```

The `preview` build profile is configured for an internal APK (`android.buildType: apk`). Once EAS finishes, its build page provides the APK download link; open that link on the Android phone and install the APK. Relevant official Expo docs: [Android APK builds](https://docs.expo.dev/build-reference/apk/), [EAS environment variables](https://docs.expo.dev/eas/environment-variables/), and [EAS CLI](https://docs.expo.dev/eas/cli/).

Other checks:

```powershell
npm run test:stage12d
cd mobile
npm test
npm run typecheck
npx expo-doctor
```

## Git status

No Git commit was created. The supplied project archive does not contain `.git` metadata and no GitHub remote was connected, so a commit could not be made or truthfully claimed.

## Next stage

Stage 12E — Home, discovery and campaign details. Before release, Stage 12D still needs full dependency installation, native typecheck, backend-connected auth tests and a physical Android APK test.
