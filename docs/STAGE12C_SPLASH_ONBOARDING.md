# Stage 12C — Splash, Welcome and Onboarding

**Status:** Implemented in source; native build/device verification remains pending.

## Delivered

- Branded native splash configuration aligned with the light-blue Capital Bridge canvas.
- Custom animated splash with logo entrance, orbit/halo motion and progress indicator.
- First-install-only four-slide introduction with project discovery, clarity, following and creator messaging.
- Swipe gestures, Skip, Back, Continue, progress indicator and final Get Started action.
- Welcome choice screen with create-account, sign-in and guest exploration paths.
- Reanimated transitions, illustration parallax, floating feature chip, tactile feedback through existing button components, and reduced-motion support.
- Launch-state persistence that resumes the Welcome choice if the app is closed after the intro, while existing users continue to the app.
- Added launch-routing regression tests.

## First-run behavior

1. New installation: native splash → animated app splash → four introduction slides → Welcome.
2. User skips or completes introduction: `cb.intro-seen.v1` is stored in SecureStore.
3. If the app is closed on Welcome before entering: next launch returns to Welcome, without replaying the slides.
4. Once the user chooses guest, sign-in or registration: `cb.onboarded.v1` is stored and later launches proceed to the app after the splash.
5. Existing installations with `cb.onboarded.v1 = 1` skip the introduction and Welcome, preserving prior behavior.

## Files changed

- `mobile/App.tsx`
- `mobile/app.json`
- `mobile/package.json`
- `mobile/src/storage.ts`
- `mobile/src/onboarding-flow.ts`
- `mobile/src/screens/Splash.tsx`
- `mobile/src/screens/Onboarding.tsx`
- `mobile/src/screens/Welcome.tsx`
- `mobile/tests/onboarding-flow.test.ts`

## APK build

The EAS `preview` profile is configured to create an installable APK. Set the deployed HTTPS API URL before building:

```powershell
cd mobile
npx eas-cli login
npx eas-cli init
npx eas-cli env:set --name EXPO_PUBLIC_API_URL --value "https://YOUR-BACKEND-HOST/api/v1" --environment preview --visibility plaintext
npx eas-cli build --platform android --profile preview
```

The preview profile selects the EAS `preview` environment and is configured as an internal APK build. The preview build must point to the real deployed backend. Do not substitute the Android-emulator-only `http://10.0.2.2:8000/api/v1` URL for a phone-installed APK. EAS cloud jobs do not receive local `.env` files; set the value in the EAS environment instead.

## Verification still required

- `npm ci`
- `npm test`
- `npm run typecheck`
- `npx expo-doctor`
- Android EAS preview APK build and installation on a physical device.
- Verify first launch, skip, swipe, completion, app restart, sign-up/sign-in navigation, guest entry, and reduced-motion behavior on Android.

No APK is marked as built until EAS reports a successful build and the resulting artifact is downloaded and verified.
