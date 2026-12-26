# Capital Bridge — Android/iOS application (Expo + React Native + TypeScript)

This is the existing Capital Bridge mobile application recovered from the older project archive and integrated into the latest web/backend project. The current app includes splash, four-slide onboarding, guest browsing, branded sign-in/registration, six-digit email verification, password-reset request, home, discovery/search/filter, campaign detail pages with public updates and reward information, follows, notifications, profile editing, avatar upload/removal, password changes, active-session management and draft project creation. Current mobile package/app version is 0.5.0 (Android versionCode 5).

The mobile app uses the shared design source at `../shared/design-system/tokens.ts`. Do not create a second design-token source or replace the `mobile/` folder with a new app. The native sign-in, registration, email verification, password-reset request, profile editor, password-change form and active-session controls are documented in `../docs/STAGE12D_AUTH_ACCOUNT.md`.

On a new installation, the first-run journey is: **native splash → animated Capital Bridge splash → four introduction slides → Welcome (create account / sign in / explore as guest)**. Once a user enters the app, future launches go to the app after the splash. An interrupted Welcome step resumes at Welcome rather than replaying the introduction.

## Local development — Windows PowerShell

1. Start the backend from the repository root:

   ```powershell
   cd backend
   .\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
   ```

2. In a second terminal, configure the emulator API URL (or edit `mobile/.env`):

   ```powershell
   cd mobile
   Copy-Item .env.example .env
   ```

   The default `.env.example` targets the Android emulator at `http://10.0.2.2:8000/api/v1`. For a physical Android phone on the same Wi-Fi, use your computer's LAN IP, for example `http://192.168.1.20:8000/api/v1`. Local HTTP is development-only.

3. Install and start the mobile app:

   ```powershell
   npm ci
   npx expo start
   ```

   Press `a` to open an Android emulator, or scan the QR with a compatible Expo Go client.

## Android run/build commands

Development server:

```powershell
cd mobile
npx expo start
```

Run the native Android project locally (requires Android Studio, Android SDK and an emulator/device):

```powershell
cd mobile
npx expo run:android
```

Create an installable Android preview APK (requires an EAS account, initialized EAS project, and the real HTTPS backend API URL in the EAS `preview` environment):

```powershell
cd mobile
npm install --global eas-cli
eas login
eas init # run once to link this existing app to an Expo project
eas env:set --name EXPO_PUBLIC_API_URL --value "https://YOUR-BACKEND-HOST/api/v1" --environment preview --visibility plaintext
eas build --platform android --profile preview
```

The `preview` profile explicitly selects the EAS `preview` environment and produces an APK (`distribution: internal`, `android.buildType: apk`). Replace the placeholder with the deployed backend URL; it must not point to the Android-emulator address. When EAS finishes, open the build page/link on your Android phone and download/install the APK.

Create an Android production App Bundle (configure HTTPS `EXPO_PUBLIC_API_URL` in the EAS `production` environment first):

```powershell
cd mobile
eas build --platform android --profile production
```

## iOS commands

The JS development server can be started on Windows, but a native iOS build requires macOS and Xcode or EAS cloud build credentials:

```bash
cd mobile
npx expo run:ios
```

EAS cloud build:

```bash
cd mobile
eas build --platform ios --profile production
```

Physical-device iOS behavior has not yet been verified.

## API and authentication

- `EXPO_PUBLIC_API_URL` takes precedence over `app.json` fallback configuration.
- The `preview` EAS profile creates a downloadable installable APK; the `production` profile creates an Android App Bundle for Play Store distribution.
- The Android emulator fallback is `http://10.0.2.2:8000/api/v1`.
- Production/preview EAS builds require HTTPS. `app.config.ts` rejects an insecure or missing API URL during EAS builds and disables Android cleartext traffic for secure endpoints.
- Authentication continues to use the backend's Django session cookie and CSRF flow (`/auth/csrf/`, `X-CSRFToken`, credentialed requests). This preserves the existing backend contract; it has not yet been validated on physical Android and iOS devices.
- Temporary connectivity/server errors no longer clear an in-memory signed-in user. A confirmed unauthenticated response does.
- Online payments remain disabled. The “Back this project” action explains that payments are unavailable; it does not simulate a checkout or payment success.
- Equity and lending are not offered by the app.

## Verification commands

```powershell
cd mobile
npm ci
npm test
npm run typecheck
npx expo-doctor
```

From the repository root, run the Stage 12E public discovery/API contract suite with:

```powershell
npm run test:stage12e
```

This tests query construction for the existing Django public campaign filters, live Donation/Reward model restrictions, public campaign updates and the no-simulated-payment contract.

For a one-command internal APK build after the one-time EAS setup, run from the repository root:

```powershell
npm run mobile:apk
```

The repository-root test `npm run test:mobile-foundation` checks shared/native token parity, Expo assets and mobile/backend route compatibility without installing native dependencies.

## Build and environment prerequisites

- Set `EXPO_PUBLIC_API_URL` to the deployed HTTPS backend API base ending in `/api/v1` in the EAS `preview` and `production` environments before cloud builds. The `eas.json` profiles select those matching environments.
- Run `eas init` once to attach this app to the user's EAS project. A project ID is not fabricated in source.
- Remote notifications require an EAS project ID, Android Firebase credentials (`google-services.json`) and a real device build. Device registration/push delivery still require physical-device tests.
- Local `.env` files, credentials, `google-services.json` and private keys must not be committed or included in delivery archives.


## Stage 12F workspace navigation

The five bottom destinations are Home, Explore, Projects, Updates and Profile. The Projects destination contains a contextual Creator / Backer workspace switch; a single account can use both capabilities. Creator project data is loaded from `/campaigns/mine/`. Backer follows and contribution history use `/community/follows/` and `/finance/donation-intents/` and are requested only for email-verified accounts. Only records marked `verified: true` with status `succeeded` count as confirmed contributions. Pending intents are shown separately.

The mobile app does not expose reviewer, finance-admin or super-admin tools. Backend permissions remain authoritative. Private workspace responses are not cached in AsyncStorage and the dashboard remounts by account ID to prevent one account's data appearing after another account signs in.

Run workspace contract tests from the project root with `npm run test:stage12f`. Incremented app version: `0.6.0` (Android `versionCode` 6). Build a new internal APK from the project root with `npm run mobile:apk` after the EAS preview environment has a deployed HTTPS `EXPO_PUBLIC_API_URL` configured.
