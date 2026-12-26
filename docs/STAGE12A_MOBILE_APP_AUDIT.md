# Stage 12A — Existing Mobile Application Audit & UI Architecture

**Audit date:** 25 December 2026  
**Project:** Capital-Bridge  
**Source of truth:** `HF_Capital-Bridge.zip` uploaded 25 December 2026  
**Overall status:** **PARTIAL / BLOCKED — do not mark Stage 12A complete**  
**Implementation status:** No application source code changed; this delivery adds audit documentation only.

## 1. Executive summary

The uploaded archive is valid and extracts successfully. It contains a Django REST Framework backend and a React 18 / TypeScript / Vite web application. It does **not** contain a React Native / Expo application, a `mobile/` directory, Expo or EAS configuration, Android native project files, or iOS native project files.

Consequently, the web/backend architecture and existing business workflows can be audited from source, but the requested native mobile screen inventory, navigation, session persistence, API client, design system, accessibility, and Android/iOS behavior cannot be inspected. The discrepancy documented in the previous handoff therefore remains unresolved in this latest archive. No replacement mobile application was scaffolded because the handoff explicitly prohibits creating one before the audit and source reconciliation.

**Decision:** Preserve the present web/backend code. Do not start Stage 12B implementation until the existing mobile source is located or the project owner explicitly changes the no-replacement constraint.

## 2. Archive integrity and structure

- `unzip -t HF_Capital-Bridge.zip`: **PASS**, no archive errors.
- Extraction: **PASS**.
- Archive contents: **383 files, 50 directories** after extraction.
- Project root is `HF_Capital-Bridge/` inside the archive.
- Top-level project content includes `backend/`, `frontend/`, `docs/`, `scripts/`, package/configuration files, `.env.example`, and setup/readme material.
- No `.git/` directory is included. GitHub repository connectivity was not available in this audit session.

### 2.1 Backend inventory

The archive contains **10 Django applications** (not 11):

1. `accounts`
2. `adminops`
3. `campaigns`
4. `cms`
5. `community`
6. `core`
7. `finance`
8. `fulfilment`
9. `organizations`
10. `payments`

The backend includes Django/DRF configuration, development/production/test settings, 18 numbered migration files, per-application test modules, health endpoints, and the API route groups listed below.

API route groups mounted by `backend/config/urls.py`:

- `/api/v1/auth/`
- `/api/v1/organizations/`
- `/api/v1/campaigns/`
- `/api/v1/finance/`
- `/api/v1/payments/`
- `/api/v1/community/`
- `/api/v1/fulfilment/`
- `/api/v1/admin/`
- `/api/v1/cms/`
- `/health/`

### 2.2 Web frontend inventory

The web frontend is React 18, TypeScript, Vite, Tailwind CSS, and Framer Motion. The root package scripts delegate to `frontend/`.

Inventory from `frontend/src/`:

| Area | Count | Files / modules |
|---|---:|---|
| Page modules | 17 | `Account`, `Admin`, `Auth`, `CampaignPage`, `CmsPage`, `Creator`, `CreatorPanel`, `Dashboard`, `Developer`, `Discover`, `Home`, `HowItWorks`, `Investor`, `Journal`, `LegalPage`, `NotFound`, `Trust` |
| Top-level component modules | 21 | `AppShell`, `Avatar`, `AvatarCropper`, `Blocks`, `CampaignCard`, `CookieBanner`, `Developer`, `ErrorViews`, `Footer`, `Hero`, `HeroBackdrop`, `HeroScene`, `HeroScene2`, `Nav`, `PromoBar`, `ScrollProgress`, `Settings`, `Tags`, `Toast`, `Tour`, `WelcomeSplash` |
| Dashboard component modules | 4 | `ProjectEditor`, `charts`, `chartsLazy`, `ui` |
| Library modules | 19 | `adminAccess`, `api`, `apiPath`, `campaigns`, `cms`, `consent`, `errors`, `format`, `heroPhotos`, `lang`, `photoCredit`, `prefs`, `router`, `seo`, `session`, `useCampaigns`, `useLoad`, `usePlatformStats`, `welcome` |
| Stylesheets | 12 | `app`, `base`, `dash`, `footer`, `hero`, `motion`, `pages`, `parallax`, `shell`, `studio`, `theme`, `tw` |

`Account.tsx` and `Creator.tsx` are not imported by the current app route tree and appear to be legacy/unused page modules. `LegalPage.tsx` is used by `CmsPage.tsx`. The current app route tree uses `Dashboard.tsx`, `Investor.tsx`, and `CreatorPanel.tsx` as distinct workspace surfaces.

## 3. Mobile application and screen inventory

### 3.1 Native project verification

| Expected mobile element | Finding |
|---|---|
| `mobile/` directory | Not present |
| React Native dependency | Not present in package manifests |
| Expo dependency/configuration | Not present |
| `app.json` / `app.config.*` | Not present |
| `eas.json` | Not present |
| React Navigation configuration | Not present |
| Expo SecureStore integration | Not present |
| Expo Notifications client integration | Not present |
| `android/`, Gradle files, manifest | Not present |
| `ios/`, Xcode project, `Info.plist`, Podfile | Not present |
| iOS/Android service configuration files | Not present |

The web project does contain `frontend/public/site.webmanifest`, icons, and Apple touch icon assets. This indicates web/PWA presentation assets, not a React Native or EAS application. No service-worker registration or PWA service-worker implementation was found.

### 3.2 Mobile screen status

The following are all **NOT VERIFIABLE / NOT PRESENT IN THIS ARCHIVE** as native mobile screens. The web equivalents below are not evidence of native implementations.

| Handoff screen | Native mobile finding | Existing web equivalent |
|---|---|---|
| Splash | Not present | PWA icon assets; post-login `WelcomeSplash` only |
| Welcome | Not present | Public `Home` page |
| Four-slide onboarding | Not present | Member product tour; not a four-slide first-install onboarding flow |
| Home | Not present | `Home.tsx` |
| Discovery | Not present | `Discover.tsx` |
| Campaign details | Not present | `CampaignPage.tsx` |
| Sign-in | Not present | `Auth.tsx` login mode |
| Registration | Not present | `Auth.tsx` register mode |
| Email verification | Not present | Six-digit email-code flow in `Auth.tsx` |
| Forgot password | Not present | `Auth.tsx` forgot/reset modes |
| Profile | Not present | Settings/profile components in web workspaces |
| Following | Not present | Dashboard and Investor workspace sections |
| Inbox / updates | Not present | Notification lists and campaign update views; no native inbox screen verified |
| Project creation | Not present | Creator project editor and `POST /campaigns/` |
| My Projects | Not present | CreatorPanel and member Dashboard project lists |

No duplicate, broken, or unused **mobile** screens can be identified because no mobile screen source is present.

## 4. Existing navigation map (web only)

`frontend/src/lib/router.tsx` implements a custom browser History API router with `popstate` and an internal navigation event. It is not React Navigation and does not establish native deep-link support.

| URL pattern | Web destination |
|---|---|
| `/` | Home |
| `/discover` | Discovery/search/filter |
| `/campaign/:slug` | Campaign detail |
| `/login`, `/register`, `/verify-email`, `/forgot-password`, `/reset-password` | Authentication flows |
| `/dashboard/:tab/:sub?` | Member/backer dashboard |
| `/investor/:tab?` | Investor workspace |
| `/creator/:tab?/:sub?` | Creator workspace |
| `/admin/:tab?` | Staff/admin workspace |
| `/studio/:section?/:id?` | Content studio |
| `/journal`, `/journal/:slug` | Journal and article |
| `/how-it-works`, `/trust`, `/developer`, `/p/:slug` | Public information/CMS |

Legacy `/account` routes redirect into `/dashboard/settings`; `/backer` routes redirect into the member dashboard. Browser back/forward behavior is wired through `popstate`. No native navigation container, nested native stacks, tab navigator, linking configuration, native persistence, or Android hardware-back behavior is present to audit.

The current web workspace uses a desktop side rail and top bar. At narrow widths, the side rail becomes a slide-in drawer (CSS breakpoint at 960px). It is **not** a five-destination bottom tab bar.

## 5. Authentication architecture and findings

### 5.1 Verified web/backend behavior

- Backend default DRF authentication is `SessionAuthentication`.
- The web API client uses `credentials: "include"` and `cache: "no-store"`.
- The frontend obtains a CSRF token from `/auth/csrf/` and supplies `X-CSRFToken` for writes; a stale CSRF token is refreshed once after a CSRF-related 403.
- Login, registration, email verification, logout, current-user, active-session, password-change, and password-reset endpoints are present under `/api/v1/auth/`.
- Login is gated until email verification is complete. Successful login and email verification establish a Django server-side session.
- Session storage is configured as Django cached-database sessions.
- Session/CSRF cookies are HttpOnly and `SameSite=Lax`; production secure-cookie flags are enabled when `DJANGO_ENV=production`.
- CORS credentials are enabled with environment allow-listed origins. CSRF trusted origins are separately configured.
- The deployment runbook documents that the split web/API deployments should use custom hostnames under the same registrable domain for the current Lax-cookie design. CORS alone does not override SameSite restrictions.

### 5.2 Confirmed session-refresh defect

`frontend/src/lib/session.tsx` `SessionProvider.refresh()` catches every exception and sets `user` to `null`. It does not distinguish an unauthenticated/expired session from a timeout, offline condition, API configuration error, or 5xx response. A temporary infrastructure failure can therefore be represented in the UI as a logged-out user.

**Recommendation:** Before using this provider as a mobile reference, introduce typed session outcomes. Only a confirmed unauthenticated response should clear the user; transient network/server errors should preserve the previous session state and expose a recoverable connection state. Add tests for unauthenticated, expired, offline, timeout, and 5xx outcomes. Do not change the authentication protocol during this audit.

### 5.3 Native compatibility status

No React Native cookie jar, cookie persistence, CSRF bridge, SecureStore, token exchange, refresh-token mechanism, or native restart test exists in the archive. Native authentication compatibility is therefore **BLOCKED / NOT VERIFIED**. The mobile implementation must not assume browser cookie behavior or casually replace the existing Django session model. First document and test an approved native authentication contract against the real backend.

## 6. API integration audit (web only)

- API origin is configured by `VITE_API_BASE_URL`; the documented value is the backend origin without an API path suffix.
- `apiPath.ts` validates API paths and origins. The built-in Node tests cover accepted relative paths, traversal/absolute-path rejection, production HTTPS origins, credentials in URL rejection, and local-development HTTP exceptions.
- `api.ts` normalizes DRF errors into `ApiError`, includes cookies, bootstraps CSRF, and retries safe GET requests once after status 0 / 502 / 503 / 504.
- Fetch requests use `no-store`; no general mobile/offline cache exists.
- The `useLoad` hook uses an incrementing sequence id before committing resolved data. This prevents an older response from overwriting newer state when dependencies change. It does not cancel the old network request with `AbortController`, and no rapid-filter race test was found.
- Backend campaign listing supports `q`, `category`, `country`, `campaign_model`, and `sort` query parameters. Pagination behavior still needs a full runtime/API contract test before mobile implementation.
- Public campaign screens have explicitly labelled preview/sample data when the API is unavailable. Sample records are marked as preview/demo data and set payment eligibility to disabled; they must never be represented as live campaigns or funding activity.

No mobile API client, native request cancellation, native cache, offline queue, or mobile retry implementation is present.

## 7. Creator functionality report (web/backend source)

| Capability | Source finding | Classification |
|---|---|---|
| Creator workspace | `/creator` uses `CreatorPanel.tsx` | Implemented in web source |
| Create draft | Project editor posts to `/campaigns/` | Implemented in web source |
| Edit draft | Campaign studio endpoint and shared editor | Implemented in web source |
| My projects | `/campaigns/mine/` | Implemented in web source |
| Budget/milestones/rewards/story/media | Multi-step project editor source exists | Implemented in web source; runtime not rerun |
| Beneficiary evidence | Private campaign evidence upload/list/review/file endpoints exist | Implemented in backend/web source; storage deployment needs verification |
| Campaign submission | `/campaigns/:slug/submit/` validates required content, consent, cover, budget, milestones, reward tiers where relevant, and beneficiary evidence | Implemented in backend source |
| Reviewer feedback/status | Review note and status data are surfaced by workspace views | Implemented in web/backend source |
| Project updates | Creator updates API and UI route exist | Implemented in web/backend source |
| Reward orders | Creator order/fulfilment endpoints and workspace UI exist | Implemented in web/backend source |
| Identity verification | Identity verification case status is surfaced; model stores an evidence reference, not the identity document itself | Partial; provider onboarding is not enabled |
| Publish gate | Backend publish endpoint requires approved campaign plus verified creator and campaign prerequisites | Implemented in backend source; runtime tests not rerun |
| Native creator screens | No native source | Not present / not verifiable |

## 8. Investor/backer functionality report

A dedicated web `Investor.tsx` workspace exists. It reads follows, contribution history, reward orders, notifications, investor identity-verification case status, and payment options. The member `Dashboard.tsx` separately exposes overview, projects, backing, pre-orders, following, notifications, and settings.

This creates overlapping member/investor experiences. It should be reconciled into a single mobile information architecture instead of copying both dashboards literally.

Backend support includes campaign follows, notifications, contribution history, fulfilment orders, and payment options. The payment options endpoint currently reports that no payment gateway is enabled and merchant/provider onboarding is pending. Provider selection does not silently fall back to the mock provider; the mock adapter is disabled in production. The mobile UI must not add checkout, payment-success, payout, escrow, or settlement behavior unless a real approved integration is enabled and verified.

Investor identity verification is a status workflow, but KYC provider onboarding is not enabled. Native investor/backer dashboard and transaction flows are not present in this archive.

## 9. Branding and visual audit

### 9.1 Assets present

The official raster artwork `frontend/public/brand/capital-bridge-official.png` is declared as the brand source of truth. The folder also contains SVG and PNG full, stacked, horizontal, symbol, and wordmark variants, including white/dark versions, icon-tile and maskable icon files. Root-level favicon, app icon, Apple touch icon, and Open Graph assets are also present.

Use the supplied artwork and traced SVG variants. Do not redraw or replace the logo arbitrarily.

### 9.2 Current web design tokens

`frontend/src/styles/base.css` currently defines a light editorial palette: canvas `#F3F5F2`, white surface, dark olive entry background `#233022`, forest green `#1E4D3B`, sage `#4B8366`, mint-soft `#E7F2EC`, amber-soft, charcoal ink, and muted text/border tokens. Typography uses Montserrat Variable for display and Inter Variable for body text. Cards are flat with hairline borders and a 20px radius; motion has reduced-motion handling.

**Design-direction discrepancy:** the handoff describes a fintech blue-and-white direction, while the actual current CSS uses a green/olive editorial direction. The official artwork and the product owner's final color decision should resolve this before Stage 12B tokens are changed. Do not silently replace the current palette.

### 9.3 UI/UX audit limits

Responsive web breakpoints and reduced-motion styles exist. There is a global focus-visible outline, skip-to-content link, and selected ARIA labels/status regions. These source-level signals do not replace actual screen-reader, contrast, touch-target, text-scaling, keyboard, safe-area, or device testing. None of those native tests can be performed without the mobile project and devices/emulators.

## 10. Backend compatibility, security, and financial constraints

### 10.1 Role and permission model

The user model describes creator/backer capability as contextual rather than exclusive. Staff roles are audited assignments (`verification_reviewer`, `finance_reviewer`, `moderator`, `support`, `security_admin`, `administrator`). `product_roles.py` is a presentation mapping; backend permission classes remain authoritative. Campaign review queues are scoped by active assignment, assignment is admin-only, and evidence endpoints authorize campaign principals or assigned reviewers.

The mobile app should not infer backend authorization from tab visibility. Every protected read/write must continue through backend permission checks.

### 10.2 Campaign policy

The category policy allows Donation and Reward models, marks Equity as Coming Soon, and keeps Lending disabled. Campaign submission enforces required campaign content and evidence. Approval is distinct from publication; publication has a separate creator-verification gate.

### 10.3 Identity and file storage risk

`IdentityVerificationCase` stores an external `evidence_reference` and review metadata; its model documentation says sensitive identity documents stay outside that app. Campaign and organization evidence use Django `FileField` objects. Settings define `MEDIA_ROOT = backend/private-media` and no `STORAGES`, `DEFAULT_FILE_STORAGE`, S3/R2, or `django-storages` configuration was found in this ZIP. That means the archive does not demonstrate a production private-object-storage adapter. The README and security baseline already warn that Vercel function filesystems are ephemeral and evidence must use private object storage.

**Release risk:** implement and verify durable private object storage, access controls, retention/deletion, malware scanning, encryption-at-rest, and backup controls before production identity/beneficiary uploads. Do not expose private evidence via public media hosting.

### 10.4 Push notifications

Backend Expo push support exists: `DeviceToken` model, `/api/v1/community/devices/` register/remove endpoint, and a best-effort Expo push sender. But there is no native client to request permissions/register tokens, no EAS build configuration, and no Android/iOS push configuration in the archive. Push delivery is therefore **NOT VERIFIED**. Physical-device testing is required.

### 10.5 Financial controls

The payment options endpoint says no gateway is enabled; provider integration is not configured. No real charging/payout/escrow/equity transaction should be surfaced by mobile. KYC provider onboarding must remain disabled until an approved provider and regulatory review are complete.

## 11. Defect and risk register

| Priority | Finding | Evidence / impact | Recommendation |
|---|---|---|---|
| P0 | Native mobile source absent | No mobile/Expo/EAS/Android/iOS source in the supplied archive | Locate the original native source or obtain explicit approval to start a new app; keep Stage 12A blocked meanwhile |
| P1 | Session refresh swallows all error classes | `SessionProvider.refresh()` sets user null for any caught exception | Separate unauthenticated, expired, transient, and server-failure states and add tests |
| P1 | Production private evidence storage not configured in repository | `MEDIA_ROOT` points to local `private-media`; no object-storage backend config found | Add approved private object storage and validate production durability/authorization before use |
| P1 | Native auth and push unverified | Backend is session-cookie/CSRF based; Expo token endpoint exists but mobile client is absent | Approve and test native auth/session bridge and device-token lifecycle before UI wiring |
| P1 | Deployment instructions conflict | Root README contains both split-deployment wording and a combined single-project section, while `docs/VERCEL_DEPLOYMENT.md` prescribes split projects | Reconcile docs; prefer the currently maintained Stage 10/11 split deployment runbook unless deployment architecture is deliberately changed |
| P2 | Stale requests are not cancelled | `useLoad` guards commits with sequence id but does not abort fetches | Add `AbortController` support where useful; keep sequence guard and add rapid-filter tests |
| P2 | Multiple overlapping member dashboards | `Dashboard.tsx` and `Investor.tsx` expose similar backer features | Consolidate into shared mobile destinations with a coherent single data model |
| P2 | Legacy page modules | `Account.tsx` and `Creator.tsx` are not imported by current route tree | Confirm intentional legacy status before deletion; do not remove as part of mobile redesign without review |
| P2 | Brand palette mismatch | Handoff says blue/white; current web tokens are olive/green/white | Decide palette using official assets before Stage 12B tokens are finalized |
| P2 | Architecture/brand documentation holes | `ARCHITECTURE.md`, `brand/BRAND_ASSETS.md`, `brand/WEB_VISUAL_REFRESH.md` and multiple historical integration/phase docs are zero-byte | Populate or archive empty docs intentionally; avoid treating blank docs as decisions |
| P2 | Runtime/device coverage incomplete | Typecheck/build/backend tests/deployed checks/device checks not run here | Re-run in the project's provisioned environment and on Android/iOS before release |

## 12. Proposed mobile architecture (subject to source recovery)

The target architecture in the handoff is directionally suitable, but it must be adapted to the real mobile source rather than recreated blindly. Keep native-specific concerns separate from web code and keep the Django API authoritative.

```text
mobile/
  src/
    app/
      navigation/
      providers/
      guards/
    design-system/
      tokens/
      typography/
      components/
      themes/
    features/
      onboarding/
      authentication/
      discovery/
      campaigns/
      creator/
      investor/
      notifications/
      account/
    services/
      api/
      authentication/
      storage/
    hooks/
    state/
    utils/
    assets/
  app.json
  eas.json
  package.json
```

This is a proposal only. Reuse a recovered app's existing structure, dependencies, navigation and native configuration wherever practical. Keep native APIs (SecureStore, notifications, files, camera/document selection, deep linking) behind small service modules. Do not duplicate backend business rules in the app.

## 13. Proposed five-destination navigation

The recommended stable bottom destinations are:

1. **Home** — public/personalized overview and clear onboarding states.
2. **Explore** — searchable and filterable projects, campaign detail entry.
3. **Projects** — contextual project surfaces: creator-owned projects, followed projects, backing history and reward orders as supported by the account and backend.
4. **Updates** — notifications and project updates.
5. **Profile** — profile, account/security, verification status and preferences.

A person can be both creator and backer; the backend model explicitly treats those capabilities as contextual rather than exclusive roles. Therefore, avoid hard-coding a mutually exclusive Creator-vs-Investor identity. The Projects destination should expose only the capabilities supported by the signed-in account and API response.

Visitor actions should offer sign-in/registration where required. Reviewer, Finance Admin and Super Admin capabilities must stay outside ordinary-user bottom navigation and remain protected by backend authorization. A staff-only entry can live in the account/admin area without turning the main five tabs into an admin menu.

## 14. Stage 12B implementation plan

**Entry condition:** Stage 12A cannot be signed off for native screens until the mobile source is recovered or a new-app decision is explicitly authorized.

Once that condition is resolved:

1. Re-inventory the actual mobile package, routes, dependencies, assets, app identifiers, native permissions and build setup. Capture baseline Android/iOS build outcomes before changes.
2. Establish design tokens from the official supplied brand artwork and the approved color decision. Define typography, spacing, radii, elevation, motion, safe-area and accessibility tokens.
3. Implement shared primitives: buttons, fields, cards, headers, badges, bottom navigation, modal/sheet, skeleton, empty/error/offline states and form validation. Keep them independent of feature-specific API logic.
4. Add component and visual tests for states, dynamic text, keyboard interaction, 360/390px layouts, larger font scales, reduced motion and screen-reader labels.
5. Create a typed native API adapter using the verified backend routes and error contract. Preserve path/origin safety, request cancellation and server-authoritative permissions.
6. Resolve authentication design before screen integration. Test sign-in, verification, restart persistence, expiration, logout, offline and transient 5xx behavior on actual Android and iOS.
7. Wire the five destinations to real API-backed capabilities only. Display unavailable payment/KYC functionality honestly; use no fake checkout or transaction success.
8. Integrate push token registration/removal and permission prompts only after Expo/EAS configuration exists; test foreground/background delivery on physical devices.
9. Keep the existing web frontend unchanged except for separately approved shared-contract fixes. Run web regressions after any backend/API changes.
10. Record exact tests and builds, retain blocked items as blocked, and deliver the full project archive with docs and no secrets/dependency/build directories.

## 15. Required Stage 12A deliverable status

| Required deliverable | Status | Audit result |
|---|---|---|
| 1. Complete project structure inventory | COMPLETE | Backend, web frontend, docs, scripts, package/build configuration inventoried. |
| 2. Complete mobile screen inventory | BLOCKED | No native project source exists in this archive; each handoff screen is classified against web equivalents only. |
| 3. Existing navigation map | PARTIAL | Current web routing map documented; native navigation is absent. |
| 4. Existing component inventory | PARTIAL | Web pages/components/libraries/styles inventoried; native components cannot be checked. |
| 5. Authentication architecture report | PARTIAL | Web/Django session and CSRF flow audited; native session persistence is absent. |
| 6. API integration report | PARTIAL | Web API client and backend route groups audited; no native client exists. |
| 7. Creator functionality report | COMPLETE (web/backend) | Creator workflows and backend gates mapped; mobile implementation cannot be verified. |
| 8. Investor/backer functionality report | COMPLETE (web/backend) | Investor/backer surfaces and API-backed features mapped; mobile implementation cannot be verified. |
| 9. Branding and asset inventory | PARTIAL | Existing logos, icons and web tokens documented; mobile asset use cannot be verified. |
| 10. UI/UX defect list | PARTIAL | Source-visible web issues and cross-platform design conflicts recorded; native UI defects cannot be inspected. |
| 11. Missing functionality list | COMPLETE | Missing native project, build configuration and native integration items identified. |
| 12. Mobile technical risk assessment | PARTIAL | Native risks plus verified shared auth/storage/deployment risks documented; some require native source or device tests. |
| 13. Backend compatibility report | COMPLETE | API, roles, campaign restrictions, payments, identity evidence, storage and push endpoints reviewed. |
| 14. Proposed mobile architecture | COMPLETE (proposal) | Architecture proposal provided, explicitly subject to recovered source and no unnecessary recreation. |
| 15. Proposed five-destination navigation | COMPLETE (proposal) | Home, Explore, Projects, Updates and Profile defined with contextual role capabilities. |
| 16. Complete Stage 12B implementation plan | COMPLETE (plan) | Entry conditions, design system, auth, API, feature integration, device tests and regression steps documented. |

**Sign-off:** The source-backed deliverables above are documented, but Stage 12A as a whole remains **PARTIAL / BLOCKED** because the required native application cannot be audited without its source. Completing the paperwork does not make absent code or device behavior verified.

## 16. Verification record for this audit session

| Check | Status | Exact outcome / limitation |
|---|---|---|
| ZIP integrity | PASS | `unzip -t /mnt/data/HF_Capital-Bridge.zip` — no errors |
| Extraction | PASS | 383 files, 50 directories |
| Stage 11 static preflight | PASS | `python scripts/verify-stage11.py` — 20 passed, 0 failed |
| Vercel deployment preflight | PASS | `python scripts/verify-vercel-deployment.py` — 12 passed, 0 failed |
| Frontend API path tests | PASS | `node --experimental-strip-types --test scripts/*.test.mjs` — 5 passed, 0 failed |
| Python syntax compilation | PASS | `python -m compileall -q backend scripts` |
| Frontend typecheck | BLOCKED | `npm run typecheck` — `vite/client` type definition unavailable because `frontend/node_modules` is absent |
| Frontend production build | BLOCKED | `npm run build` — same missing dependency/type definition; no build claimed |
| Django system check | BLOCKED | `python manage.py check` — Django is not installed in the active interpreter |
| Django full test suite | BLOCKED | `python manage.py test --settings=config.settings.test` — Django is not installed |
| Migration consistency | BLOCKED / NOT RUN | Requires Django installed to run `makemigrations --check --dry-run` |
| Browser/live API integration | NOT RUN | No deployed domains or authenticated production test accounts provided in this archive session |
| Android/iOS builds and device QA | BLOCKED | Native application source and platform projects are absent |
| Push delivery | NOT RUN | No native app/device token can be registered from this archive |

## 17. Commit and delivery note

No application source code was modified. Audit documentation was added/updated only. The supplied archive contains no `.git/` directory and no connected GitHub repository was available; **no Git commit was created or claimed**.

The archive's integrity and static checks passed as recorded above. Stage 12A remains partial until the native project source is available and the mobile-specific deliverables can be inspected.


## 18. Archive reconciliation follow-up — 26 December 2026

The missing-source discrepancy was resolved by inspecting the additional older archive `HF_Capital-Bridge(1).zip`. It contains `capital-bridge/mobile/` with the existing Expo/React Native TypeScript app, app configuration, EAS configuration, screen modules, navigation, API/session modules, assets and tests. The source was recovered into the latest merged project at `mobile/`; the latest backend/web source was not replaced.

The initial finding that the 25 December `HF_Capital-Bridge.zip` contained no `mobile/` directory remains accurate for that exact archive. Stage 12A is no longer blocked on locating source, but it is still **PARTIAL**: the full native screen/navigation/auth/API/creator/backer/security audit and actual Android/iOS device verification must now be completed against the recovered `mobile/` code. Do not scaffold a replacement application. See `docs/STAGE12B_MOBILE_INTEGRATION.md` for the source reconciliation and Stage 12B native work.


## 19. Recovered-source audit completion update — 26 December 2026

The follow-up audit has now inspected the actual recovered native source rather than relying on the missing-source ZIP. The existing navigator is mapped in `docs/STAGE12B_MOBILE_INTEGRATION.md`: startup phases (Splash → Onboarding → Welcome → App), a root stack for Main/Campaign/Auth/Verify/MyProjects/Forgot/NewProject, five bottom tabs (Home/Discover/Following/Inbox/Profile), and `capitalbridge://` deep links for campaign/inbox/discover/home. `Gate` is a signed-out empty-state component, not a navigator route.

The recovered module inventory covers startup/onboarding, home/discovery, campaign detail/comments, authentication/verification/password-reset request, follows, notifications, profile/avatar, My Projects and donation draft creation. Creator editing, milestones, evidence upload and review-submission detail are not present as mobile features. Backer contribution history, payment checkout and reward fulfilment are also not present. There are no ordinary user-facing reviewer/finance/super-admin screens. The mobile app's disabled-payment messaging and the backend's category/permission/publishing gates are preserved.

The existing mobile auth client uses credentialed requests, Django CSRF bootstrap and `X-CSRFToken`; actual cookie persistence across Android/iOS and app restarts remains unverified. Session refresh handling has been hardened to preserve the in-memory user on transient network/server failures. Request sequence guards now prevent stale view updates, but superseded HTTP requests are not yet cancelled.

A private-data risk was corrected during this follow-up: `/campaigns/mine/` was being stored through the generic AsyncStorage cache. The cache key has been removed so creator-owned campaigns/drafts remain in memory only. A regression assertion covers this requirement.

Stage 12A remains **PARTIAL** for runtime verification, not source discovery. Dependency-complete semantic TypeScript checks, Expo Doctor, Metro bundling, Android/iOS builds, physical-device session/push/accessibility QA and live API integration remain not run. See `docs/STAGE12B_MOBILE_INTEGRATION.md` for detailed status and commands.
