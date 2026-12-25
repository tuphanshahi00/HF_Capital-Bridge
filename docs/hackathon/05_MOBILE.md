# Mobile questions

**Q: What did you build for mobile and why?**
Say: An Android app in Expo (React Native, TypeScript) that talks to the same API as the web app. Reason: most users in Nepal reach the internet on phones, and one API avoids duplicating business rules. The code is cross-platform, but only Android is targeted so far.

**Q: Why Expo / React Native instead of native Kotlin?**
Say: One TypeScript codebase shared in skills with the web app, fast iteration, and a later iOS build from the same code (ADR-016). Trade-off: less control over native features and a larger app than a purely native one.

**Q: What is the user flow?**
Say: Native splash, an animated splash, four onboarding slides with a Skip button (first launch only), a welcome screen with Create account, Sign in and Explore without an account, then the main tabs: Home, Discover, Following, Inbox, Profile.

**Q: How does guest mode work?**
Say: Guests can browse home, search and filter projects, and read full project pages. Anything that changes data (follow, back, comment, create project, Following and Inbox tabs) opens the sign-in screen and says why. Implemented by one hook, `useRequireAuth`.

**Q: How does authentication work on the phone?**
Say: Same as web: session cookie kept by the native cookie jar and an `X-CSRFToken` header obtained from `/auth/csrf/`. Registration includes a live availability check, email verification code, resend and forgot-password.

**Q: How do notifications work, and do they play a sound?**
Say: Two layers. (1) While the app is open it checks for new notifications every 25 seconds and on resume, and raises a local notification with the default sound, vibration and a tab badge. (2) For a closed app, the backend stores device push tokens and sends through the Expo push service; this needs an EAS project ID, Firebase credentials and a real build, which are not set up yet. We ask permission after sign-in, with an explanation first.
Honest limit: the closed-app push path is implemented but untested end to end.

**Q: What about offline or slow networks?**
Say: An offline banner appears when the API cannot be reached, the Home list and My projects are cached and shown instantly, requests time out after 20 seconds, and GET requests retry once.

**Q: What animations does it have?**
Say: Animated splash, parallax onboarding slides, spring press feedback on buttons, staggered list entrance, animated progress bars, skeleton loaders, a bouncing active tab icon, toasts with haptics. All use Reanimated so they run on the UI thread.

**Q: Which features are in the app?**
Say: Browse and search, project detail with parallax header, follow with instant feedback, comments, profile with avatar upload, my projects with review status, a three-step draft creator, inbox with badge, deep links.

**Q: What is missing?**
Say: Online payments (disabled platform-wide), the full project editor (budget, milestones, media, evidence stay on the web dashboard), Nepali language, crash reporting, push for a closed app, iOS build.

**Q: Has it been tested on a device?**
Say: Be direct: **not yet on a physical device or emulator.** The code passes the TypeScript check, the Android bundle builds, and unit tests cover formatting helpers. The first thing we do next is run it on an emulator and a phone. Do not claim the app is "tested" or "published".

**Q: How would you release it?**
Say: EAS build for an APK to testers, then an app bundle for Google Play with a privacy policy URL, data-safety form, HTTPS backend and signed release (see `mobile/README.md` and gate G4 in `docs/SDLC.md`).

**Q: How do you keep the app secure?**
Say: Release builds must use HTTPS only (cleartext is allowed in the current dev config and must be removed), session cookies are managed by the OS, no secrets are in the app, and onboarding state uses SecureStore.
