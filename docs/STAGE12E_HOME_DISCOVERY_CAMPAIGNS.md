# Stage 12E — Home, discovery and campaign details

**Date:** 26 December 2026  
**Status:** Source implementation complete; full native build and live-device verification pending.  
**Mobile app version:** 0.5.0  
**Android versionCode:** 5

## Scope

Stage 12E improves the existing Expo/React Native application in `mobile/`. It does not replace the app, change the current five-tab navigation, or add a second API/data layer. The latest Django backend and web frontend remain unchanged.

## Implemented

### Home

- Reworked the existing Home screen with the Capital Bridge navy/blue identity, a branded discovery hero, quick search entry, cause shortcuts, featured-project carousel, recent public projects, and a responsive public activity summary.
- The Home screen fetches campaigns from `GET /campaigns/` and platform totals from `GET /campaigns/stats/`.
- Platform totals are labelled as confirmed public campaign activity; the UI does not substitute sample numbers or local counters.
- The empty state explains that projects appear after review and publishing. Existing stale-while-revalidate loading behavior and pull-to-refresh remain in use.

### Discovery and search

- Added debounced search (320 ms) against the backend's actual `q` filter.
- Added category, country and campaign-model filters, plus the supported `newest`, `ending_soon` and `goal` sort modes.
- Added a compact filter sheet with Donation/Reward model choices and All countries/Nepal country choices.
- The search prompt accurately reflects backend search fields (title, short description and beneficiary name); it does not claim to search unsupported creator/location fields.
- Query construction is isolated in `mobile/src/discovery.ts` and covered by unit/contract tests.
- Requests still use the shared `useLoad` sequence guard, so late responses from earlier search/filter states cannot overwrite current results.

### Campaign cards and campaign detail

- Reworked campaign cards with image/gradient cover, category and model labels, featured marker, location/creator metadata, confirmed progress, goal, deadline, and animated progress bar.
- Currency labels follow the campaign's API currency instead of assuming every campaign is NPR.
- Hidden/unknown totals remain unknown; the UI does not invent a zero supporter count or fabricate raised amounts.
- Campaign detail includes a scroll-parallax cover, category/location/creator/beneficiary context, campaign-verification badge only when the backend status is `verified`, confirmed progress, planned budget, milestones, FAQs, and public campaign updates.
- Reward tiers are displayed as informational content only. No claim, checkout or payment action is implemented.
- Campaign updates use the existing public `GET /campaigns/{slug}/updates/` route; the backend filters this public read to public updates for publicly listed campaigns.
- Follow/unfollow and discussion keep using the existing community API routes.
- The bottom contribution action is explicitly unavailable; there is no simulated checkout, charge, escrow or payment-success UI.

### Shared data correctness

- Expanded the mobile `Campaign` and update types to match the current `CampaignSerializer` and `CampaignUpdateSerializer` fields used by this screen.
- Added `formatMoneyShort()` with campaign-currency awareness.
- `progressOf()` treats malformed numeric amounts as unavailable instead of producing invalid percentages.
- `coverOf()` selects image media only and never treats a video asset as a still image.
- `campaignRows()` accepts both the current plain-array API response and a paginated `{ results: [] }` shape without changing backend behavior.

## Verified backend contracts

The current Django source was inspected directly:

| Mobile behavior | Backend contract |
|---|---|
| Public campaign list | `GET /campaigns/` |
| Search | `q` filters title, short description and beneficiary name |
| Category/country/model | Exact filters `category`, `country`, `campaign_model` |
| Sort | `newest`, `ending_soon`, `goal` |
| Campaign detail | `GET /campaigns/{slug}/` |
| Platform activity | `GET /campaigns/stats/` |
| Public campaign updates | `GET /campaigns/{slug}/updates/` |
| Follow/unfollow | Existing `/community/follows/` endpoints |
| Discussion | Existing `/community/campaigns/{slug}/comments/` endpoints |

The backend's `LIVE_CAMPAIGN_MODELS` currently includes Donation and Reward only. The mobile filter therefore does not offer Equity or Lending.

## Versioning

- `mobile/app.json`: `0.5.0`
- `mobile/app.json` Android `versionCode`: `5`
- `mobile/package.json` and `mobile/package-lock.json`: `0.5.0`
- Existing EAS preview profile remains `distribution: internal`, `android.buildType: apk`, and uses the `preview` environment.

The versionCode increment allows a new preview APK to be installed as an update over the previous `versionCode: 4` build, subject to signing with the same Android application identity/keystore.

## Tests and verification

- Stage 12E discovery/API contract tests: 10/10 passed.
- Stage 12B design-token, mobile-integration, Stage 12C onboarding, Stage 12D auth/account and native pure-unit tests: 38/38 passed.
- Stage 11 static platform preflight: 20/20 passed.
- Vercel deployment preflight: 12/12 passed.
- Frontend API path tests: 5/5 passed.
- TypeScript syntax transpilation for 8 changed `.ts`/`.tsx` files: passed with zero syntax diagnostics.
- Strict standalone TypeScript check for the dependency-free discovery/types/format modules: passed.
- Mobile JSON/Expo/EAS/package lock configuration parse: passed.
- Python backend/scripts syntax compilation: passed.
- ZIP integrity and secret/dependency exclusion are checked at delivery.

### Not run / blocked

- Full mobile `tsc --noEmit`: blocked because `mobile/node_modules` is absent, including Expo's base tsconfig and React Native/Expo type declarations.
- Expo Doctor, Metro bundle and Android APK build: not run; this environment has no EAS CLI/login, Android SDK/ADB or `ANDROID_HOME`, and the user's EAS preview API URL/credentials are not supplied here.
- Physical Android/iOS UI, auth-cookie, image, deep-link and accessibility testing: not run.
- Live API integration and Django test suite/migration check: not run. Stage 12E changes only mobile client code and read-only docs/scripts; no backend source or schema was modified.
- Full web TypeScript/build: not run; web dependencies are not installed in this environment.

## Build and verification commands

From the repository root, Windows PowerShell:

```powershell
npm run test:stage12e
npm run mobile:test
npm run mobile:typecheck
```

Install the mobile dependency lockfile first if needed:

```powershell
npm ci --prefix mobile
```

For an Android development server:

```powershell
cd mobile
npx expo start
```

For an installable internal APK, configure the real HTTPS `EXPO_PUBLIC_API_URL` in the EAS `preview` environment and link/login to the user's EAS project once. Then, from the repository root:

```powershell
npm run mobile:apk
```

When EAS finishes, install the returned APK on the Android phone. The APK was not built in this audit environment.

## Repository/commit status

No Git commit was created. The project archive does not contain `.git` metadata and no repository remote is connected. The report does not claim a GitHub commit.
