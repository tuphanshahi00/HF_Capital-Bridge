# Capital Bridge — Android app (Expo / React Native, TypeScript)

Guests can browse everything (home, discover, project details). Following, notifications, creating a project
and backing a project need an account: the app opens the sign-in sheet with a reason when a guest tries them.

Flow: native splash -> animated splash -> onboarding (4 slides, Skip) -> welcome (Create account / Sign in / Explore
without an account). The onboarding is shown once (flag stored in SecureStore).

## Run it (emulator or phone)
1. Backend: `cd backend && python manage.py runserver 0.0.0.0:8000`
   and make sure `.env` has `ALLOWED_HOSTS` including `10.0.2.2` (emulator) or your PC's LAN IP (phone).
2. `cd mobile && npm install`
3. API URL: emulator uses `http://10.0.2.2:8000/api/v1` (default). For a phone on the same Wi-Fi create `mobile/.env`
   with `EXPO_PUBLIC_API_URL=http://<your-pc-lan-ip>:8000/api/v1`.
4. `npx expo start` then press `a` (Android emulator) or scan the QR with Expo Go.
   Note: Expo Go on SDK 58 must be the matching Expo Go version from the Play Store.

## Build an APK
`npm i -g eas-cli && eas login && eas build -p android --profile preview` after replacing
`YOUR-BACKEND-HOST` in `eas.json` with an HTTPS backend. Release builds should use HTTPS only
(remove `usesCleartextTraffic` in `app.json`).

## Auth model
Session cookies + CSRF, same as the website: the app keeps the cookie in the native cookie jar and sends `X-CSRFToken`
from `/auth/csrf/`. Not yet verified on a device (see status).

## Not included yet
Online payments (disabled platform-wide), push notifications, avatar upload, full project editor
(the app creates the draft; budget/milestones/evidence/submit stay on the web dashboard), iOS build (code is cross-platform, untested).

## Notifications (sound, banner, badge)
- Android channel `default` (max importance, default notification sound, vibration) is created at start-up.
- After sign-in the app explains and then asks for permission (Android 13+ shows the system prompt). Profile -> Notifications re-asks or opens system settings.
- While the app is open, it polls `/community/notifications/` every 25 s and on resume; new unread items raise a local notification with sound, and the Inbox tab shows a badge.
- Background / closed-app push needs three things from you: (1) an EAS project id in `app.json` -> `extra.eas.projectId` (run `eas init`), (2) a Firebase `google-services.json` (set `android.googleServicesFile`; upload the FCM credentials with `eas credentials`), (3) a real device build (`eas build`), not Expo Go. The backend already stores tokens (`POST /community/devices/`) and sends via Expo's push service on every new notification; set `PUSH_ENABLED=False` to switch that off.

## Added in v32
Discussion on project pages, My projects (with review status), profile picture upload, offline banner + cached Home/My projects,
error boundary, deep links (`capitalbridge://campaign/<slug>`), and `npm test` (unit tests for formatting helpers).
