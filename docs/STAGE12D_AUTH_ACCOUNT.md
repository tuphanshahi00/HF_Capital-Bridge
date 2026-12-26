# Stage 12D — Authentication and account experience

**Status:** Source implementation complete; dependency-backed typecheck, build and physical-device verification pending.

## Scope

Stage 12D upgrades the existing Expo application in `mobile/`. It does not replace the app, change Django authentication, introduce a new identity provider, or create a second API/session architecture.

## Implemented

### Authentication

- Reworked sign-in and registration into a shared branded authentication surface with mode switching, secure keyboard settings, password reveal controls, loading/error states, and accessible touch targets.
- Registration now asks for a display name, email, password and password confirmation. Only the backend-supported fields (`display_name`, `email`, `password`) are sent to `/auth/register/`; confirmation remains client-side.
- Added client-side preflight for email shape, display-name length, minimum password length and password confirmation. The Django serializer remains authoritative for password complexity, reserved names, disposable email domains and uniqueness.
- Connected optional sign-up availability checks to `/auth/availability/` for email and display name. Registration still revalidates on the server to handle races.
- Kept login, Django session cookies, CSRF bootstrap/header handling and the existing `/auth/login/` endpoint unchanged.

### Email verification

- Refined the verification screen with a dedicated six-digit numeric code field, auto-fill hint, resend feedback and server-provided cooldown handling.
- Preserved the exact backend `/auth/verify-email/` and `/auth/resend-verification/` contracts.
- Successful verification refreshes the session and returns to the main app. The backend's email-verification policy remains authoritative.

### Password reset

- Refined the password-reset request screen and truthful delivery messaging.
- The client submits only to `/auth/password/reset/request/`. It does not display a simulated reset success or fabricate reset tokens.
- The actual reset link is issued by Django and opens the configured web reset route. The existing reset-confirm contract remains owned by the web/backend flow.

### Profile and account security

- Refined profile identity, verification status, avatar controls, edit form and settings navigation.
- Added location and website editing because both fields are present in `ProfileUpdateSerializer` and `PublicUserSerializer`.
- Matched the avatar upload client limit to the backend's 2 MB limit; added the existing backend-supported avatar DELETE action.
- Added `AccountSettings` with current/new/confirmation password fields, password-change submission and server-backed active-session listing/revocation.
- Password change calls `/auth/password/change/`. The UI explains that the backend invalidates the current session, then clears the local session and returns to the signed-out app state.
- Active sessions use `/auth/sessions/` and `DELETE /auth/sessions/{opaque_id}/`. The current session is never offered for revocation. A server `501` response is shown as a feature/configuration limitation, not a false empty state.

## API contracts preserved

| Feature | Endpoint | Method |
|---|---|---|
| CSRF bootstrap | `/auth/csrf/` | GET |
| Sign in | `/auth/login/` | POST |
| Register | `/auth/register/` | POST |
| Availability | `/auth/availability/` | GET |
| Verify email | `/auth/verify-email/` | POST |
| Resend code | `/auth/resend-verification/` | POST |
| Request password reset | `/auth/password/reset/request/` | POST |
| Current profile | `/auth/me/` | GET/PATCH |
| Avatar upload/remove | `/auth/avatar/` | POST/DELETE |
| Change password | `/auth/password/change/` | POST |
| Active sessions | `/auth/sessions/` | GET |
| Revoke session | `/auth/sessions/{opaque_id}/` | DELETE |

No backend schema, endpoint behavior, role permission, payment, KYC, or financial workflow was changed in this stage.

## Version

- Expo app version: `0.4.0`
- Android versionCode: `4`
- Mobile package and lockfile versions: `0.4.0`

## Verification

Executed dependency-free source/contract tests:

- Stage 12D auth/account contract tests: 8 expected.
- Stage 12C onboarding regression: 6.
- Stage 12B mobile integration: 7.
- Stage 12B token foundation: 6.
- Existing mobile pure tests: 8.
- Stage 11 static preflight: 20.
- Vercel deployment preflight: 12.

The app's npm dependencies are not installed in the active environment. Full `tsc --noEmit`, Expo Doctor, Metro bundle, APK build, live backend integration and Android/iOS physical-device testing must still be run by installing dependencies and configuring the user's EAS/backend environment.

## Commands

From the repository root, Windows PowerShell:

```powershell
npm ci --prefix mobile
npm run test:stage12d
cd mobile
npm test
npm run typecheck
npx expo-doctor
cd ..
npm run mobile:apk
```

One-time cloud build setup (run from `mobile/`):

```powershell
npm install --global eas-cli
eas login
eas init
eas env:set --name EXPO_PUBLIC_API_URL --value "https://YOUR-REAL-BACKEND-HOST/api/v1" --environment preview --visibility plaintext
```

Then build an installable Android APK from the repository root with `npm run mobile:apk`. The preview profile sets `distribution: internal` and `android.buildType: apk`. Replace the placeholder with the actual deployed HTTPS API URL. EAS project linking and Android signing credentials are owned by the user's Expo account.

## Follow-up version note

Stage 12E increments the native app/package/lockfile from `0.4.0` to `0.5.0` and Android `versionCode` from `4` to `5` so the next signed preview APK can update the prior app build.
