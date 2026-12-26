# Stage 12B — Native design foundation and existing mobile app integration

**Update date:** 26 December 2026  
**Status:** PARTIAL — the recovered Expo application is merged and the shared native design foundation is implemented; dependency-complete typecheck, native builds and device QA remain unverified.

## 1. Source reconciliation

The project was assembled from two user-provided archives:

- `Capital-Bridge-Stage12B-Design-Foundation.zip` is the current base for the latest backend, web frontend, documentation and `shared/design-system/` foundation.
- `HF_Capital-Bridge(1).zip` is the older source archive. Its `capital-bridge/mobile/` directory contains the existing Expo/React Native application. That directory was recovered and placed at the project root as `mobile/`.

The original `HF_Capital-Bridge.zip` uploaded for Stage 12A did not contain a mobile directory. That earlier observation remains accurate for that archive. The older project was used only as the source of the missing native application; it did not replace the latest backend or web frontend.

No new/duplicate mobile application was scaffolded.

## 2. Recovered application inventory

The recovered app is Expo + React Native + TypeScript. It includes:

- App entry, splash and welcome flow.
- Four-slide onboarding persisted through SecureStore.
- React Navigation root stack and five bottom tabs.
- Home and public campaign discovery/search/filter.
- Campaign details, sharing, comments and following.
- Sign-in, registration, email verification and password-reset request.
- My Projects and new-project draft creation.
- Profile, profile edit and avatar upload.
- Inbox, unread count and push-token registration flow.
- Offline banner, stale-while-revalidate cache, error boundary and formatting tests.

The five existing tab routes remain `Home`, `Discover`, `Following`, `Inbox` and `Profile`. The shared product navigation contract still proposes `Home`, `Explore`, `Projects`, `Updates` and `Profile`; route/product consolidation remains a later navigation-stage task so the existing behavior is not silently renamed in this foundation stage.

## 3. Shared token integration

`mobile/src/theme.ts` is now a native adapter over `shared/design-system/tokens.ts`. It does not maintain a second color/spacing/typography source. Legacy color aliases remain to avoid unnecessary screen rewrites, but now resolve to the official navy/blue/cyan system.

The current mobile app icon, adaptive icon foreground/background and horizontal logo assets were replaced with corresponding approved assets from the latest frontend brand directory. Original onboarding illustrations were retained.

A Metro config adds the repository root to the mobile app's watch folders so the native bundle can resolve the shared token module. The original app folder and route architecture are preserved.

## 4. Native primitives added/updated

`mobile/src/components/ui.tsx` now provides token-backed:

- Accessible pressed surfaces with reduced-motion-aware feedback.
- Primary/ghost/light/dark/outline buttons with loading and disabled states.
- Labeled fields with focus/invalid states and accessible error announcements.
- Minimum-height chips and accessible progress bars.
- Reduced-motion-aware content entrance and skeleton behavior.
- Semantic information/success/warning/error notices and retry/empty states.

`mobile/src/components/design-system.tsx` adds reusable:

- `Card`
- `ScreenHeader`
- `StatusBadge`
- `FeedbackState`
- `ModalSheet`
- `Divider`
- `FeedbackNotice`

All tap/button targets use the shared 48 dp minimum; form controls use the shared 52 dp field minimum. These are source-level specifications; rendered device measurement and screen-reader tests remain pending.

## 5. Reliability and build configuration improvements

- `SessionProvider.refresh()` now keeps an existing in-memory user during temporary network/time-out/5xx failures. It clears the session only on a confirmed authentication rejection from the `/auth/me/` probe (401/403, matching the current DRF SessionAuthentication behavior). It exposes `status` and `refreshError` for future UI handling.
- `useLoad()` now uses request sequence IDs so an older response cannot overwrite data from a newer filter/parameter request. Cache reads are guarded when a cache key changes. Obsolete requests are ignored but not yet aborted at the transport layer.
- `mobile/src/config.ts` validates the API URL and rejects non-HTTPS URLs in production JS builds.
- `mobile/app.config.ts` requires an HTTPS `EXPO_PUBLIC_API_URL` for EAS builds and disables Android cleartext traffic when a secure API is configured. Local Android emulator HTTP remains a development-only default.
- The placeholder backend URL was removed from `eas.json`. EAS preview/production API URL values must be configured in the owner's EAS environment; no deployment domain was invented.
- The creator-only `/campaigns/mine/` response is no longer passed a `useLoad` cache key. It is kept in memory instead of being persisted in unencrypted AsyncStorage. Public home lists/statistics may continue to use the non-sensitive cache path.
- The version was advanced to `0.2.0` / Android versionCode `2` for this source update.

## 6. Latest backend route compatibility

The mobile client's existing API paths were checked against the latest Django URL modules. The current backend retains the mobile's route families for:

- Authentication: CSRF, register, verify/resend verification, availability, login/logout, current user, avatar, password-reset request.
- Campaigns: public list/detail, statistics, creator-owned list.
- Community: device registration/removal, follows, notifications/read-all/detail, campaign comments.

This is route-presence compatibility only. It does not prove the complete payload, cookie behavior or production network path on a live server/device. The backend remains authoritative for authorization and workflow restrictions.

## 7. Financial and role boundaries

The current mobile “Back this project” action remains an informational disabled-payment notice; it does not simulate checkout or payment success. Campaign creation continues to submit a donation draft only. No equity transaction, lending, escrow, payout, payment-charging or KYC-provider flow was added. Reviewer, Finance Admin and Super Admin tools are not exposed in ordinary mobile navigation.

## 8. Verification

| Check | Status | Result |
|---|---|---|
| Latest base ZIP integrity | PASS | Stage 12B source archive passed `unzip -t`. |
| Older mobile source ZIP integrity | PASS | Older source archive passed `unzip -t`. |
| Merged mobile/backend path tests | PASS | 7/7 repository assertions in `stage12b-mobile-integration.test.mjs`, including private-project cache protection. |
| Shared design token tests | PASS | 6/6. |
| Existing mobile formatting + new theme tests | PASS | 5/5 via Node 22 built-in TypeScript stripping. |
| Frontend API-path regression tests | PASS | 5/5. |
| Stage 11 static regression preflight | PASS | 20/20. |
| Vercel deployment preflight | PASS | 12/12. |
| Mobile TypeScript syntax transpilation | PASS | 36 `.ts`/`.tsx` files, 0 syntax diagnostics; this is not a full typecheck. |
| Project JSON configuration | PASS | Root/mobile package, Expo, EAS and TypeScript config JSON parsed successfully. |
| Python syntax compilation | PASS | `python -m compileall -q backend`. |
| TypeScript/Expo project typecheck | BLOCKED | `npm ci` timed out; offline retry failed because `yargs-parser@21.1.1` is not in local npm cache. React Native/Expo dependencies are not installed. |
| Expo Doctor / Metro bundle | NOT RUN | Requires successful mobile dependency installation. |
| Android debug build/device | NOT RUN | No Android SDK/emulator or installed mobile dependencies in this environment. |
| EAS APK/AAB | BLOCKED | Requires owner EAS login/project initialization and HTTPS API URL in the EAS environment. |
| iOS build/device | NOT RUN | Requires Xcode/macOS or EAS cloud configuration and physical-device QA. |
| Live session-cookie/CSRF persistence | NOT RUN | No live backend/device session test was performed. |
| Remote push delivery | NOT RUN | EAS project ID and Android FCM credentials are not configured. |
| Django tests/migrations | NOT RUN | Django is not installed in the active interpreter. |

Commands used for dependency-free checks:

```bash
node --experimental-strip-types --test scripts/stage12b-design-tokens.test.mjs scripts/stage12b-mobile-integration.test.mjs
node --experimental-strip-types --test mobile/tests/*.test.ts
npm run test:api --prefix frontend
python -m compileall -q backend
```

## 9. Next work

1. Install mobile dependencies and resolve any Expo SDK/Metro/type errors.
2. Run Expo Doctor and an Android development/preview build.
3. Validate authentication/session persistence on an Android device, then iOS.
4. Complete the detailed Stage 12A mobile screen/navigation/API/auth audit using the recovered source.
5. Continue Stage 12B with visual/accessibility checks on native components, then proceed to Stage 12C only after the foundation is accepted.

## 10. Recovered mobile source audit follow-up

### Actual navigation map

```text
App phases: Splash → Onboarding (first run) → Welcome → App

NavigationContainer
└── Root stack
    ├── Main
    │   └── Bottom tabs: Home | Discover | Following | Inbox | Profile
    ├── Campaign
    ├── Auth (modal)
    ├── Verify
    ├── MyProjects
    ├── Forgot
    └── NewProject (modal)

Deep links: capitalbridge://campaign/:slug, inbox, discover, home
```

`Gate` is a reusable signed-out empty state used by Following and Inbox, not a registered navigator route. The app already has five bottom destinations, but the current `Following` and `Inbox` routes do not exactly match the proposed `Projects` and `Updates` product names. Keep this existing behavior for now; consolidate route identity and contextual creator/backer destinations in the later navigation stage.

### Existing screens and feature coverage

| Source module | Actual capability | Audit status |
|---|---|---|
| `Splash.tsx`, `Welcome.tsx`, `Onboarding.tsx` | Startup, guest entry, four-slide first-run onboarding | Present; native persistence uses SecureStore |
| `Home.tsx`, `Discover.tsx` | Public campaigns, featured/stats, search and category filtering | Present; live API calls |
| `CampaignScreen.tsx`, `Comments.tsx` | Campaign detail, follow/unfollow, comments, share, disabled-payment information | Present; live API calls; no checkout |
| `AuthScreen.tsx` | Sign-in, registration, email verification/resend, password-reset request | Present; credentialed API and CSRF flow |
| `Following.tsx`, `Inbox.tsx`, `Gate.tsx` | Followed campaign list, notifications, signed-out guidance | Present; live API calls |
| `Profile.tsx` | View/edit profile, avatar upload, logout, push settings | Present; live API calls |
| `MyProjects.tsx`, `NewProject.tsx` | Creator's own campaign statuses and donation draft creation | Partial; editing, milestones, evidence and submission are website/backend dependent |

No mobile reviewer, finance-administrator or super-administrator screens were found or added to ordinary navigation. Backend authorization remains authoritative.

### Authentication and API findings

- `mobile/src/api.ts` sends credentialed requests, bootstraps the CSRF token from `/auth/csrf/`, and sends `X-CSRFToken` for state-changing requests. The mobile client uses the existing Django session-cookie design; cookie persistence and cross-platform restart behavior are NOT VERIFIED on physical devices.
- `SessionProvider.refresh()` now distinguishes an authenticated response, explicit 401/403 rejection from `/auth/me/`, and transient transport/server failure. A transient failure preserves the current in-memory user and exposes `status="unavailable"` plus `refreshError`; it does not prove a session cookie survives an app restart.
- `useLoad()` sequence IDs prevent stale responses from committing after a later request. The transport does not yet abort superseded requests.
- Endpoint route presence is tested against the latest backend URL modules. Live payload compatibility, CORS/CSRF behavior on deployed domains and device cookie handling remain unverified.

### Creator/backer and financial boundaries

- Creator: own-project listing and donation-only draft creation are present. Project editing, milestone management, evidence upload, submit-for-review and reviewer-feedback detail are not implemented in this mobile source.
- Backer: discovery, campaign detail, follows and notifications are present. Actual contribution/transaction history, real checkout and reward fulfilment are not implemented in this mobile source.
- The campaign detail CTA explains that payments are unavailable; it does not simulate payment success. Equity/lending, escrow, payouts and external KYC-provider activation remain disabled.

### Data-storage security correction

The audit found that the private creator list from `/campaigns/mine/` was passed to the generic `useLoad` AsyncStorage cache. This could persist private draft data in unencrypted app storage. The cache key has been removed from `MyProjects.tsx`; creator project data is now kept in component memory only. A repository regression test asserts that the private route is not assigned the `mine` cache key. Public Home list/stat caches remain separate.

### Current verification roll-up

- Design token + mobile integration suites: 13/13.
- Mobile formatting/theme suite: 5/5.
- Existing frontend API suite: 5/5.
- Stage 11 preflight: 20/20.
- Vercel preflight: 12/12.
- Mobile TypeScript transpile syntax: 36 files, 0 syntax diagnostics (not a semantic typecheck).
- JSON configuration validation and backend Python compileall: PASS.
- Full Expo dependency installation, Expo Doctor, mobile semantic typecheck, Metro bundle and Android/iOS builds: BLOCKED/NOT RUN. `npm ci` previously timed out; offline installation could not find `yargs-parser@21.1.1` in the local npm cache.

## 10. Git note

No Git repository metadata or connected GitHub remote was present in either supplied ZIP. No commit was created or claimed.
