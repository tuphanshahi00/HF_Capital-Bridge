# Stage 12F — Bottom Navigation & Contextual Creator / Backer Workspaces

**Status:** Implementation completed; environment-dependent builds require local verification.

## Navigation

The existing bottom-tab navigator keeps its internal route names, while the user-facing destinations are Home, Explore, Projects, Updates and Profile. Preserving route identifiers avoids breaking existing nested navigation and deep-link assumptions. The Projects tab uses the existing route slot previously labelled Following.

## Workspace model

The account is contextual, not exclusive: one account can create projects and support projects. The Projects tab offers a Creator / Backer switch instead of assigning a single permanent product role.

### Creator workspace

- Reads `/api/v1/campaigns/mine/`, which is the backend's authenticated project list for creator, organization manager/editor and active team-member contexts.
- Shows total projects, public/live projects, in-review projects, changes-requested/rejected items and drafts using returned campaign statuses.
- Starts the existing New Project flow only when email is verified.
- Opens Campaign detail only for statuses included in the backend public listing policy (`published`, `active`, `completed`, `expired`). Private drafts and non-public review states display status guidance instead.
- Displays confirmed progress only when the API returns a non-null confirmed amount.

### Backer workspace

- Reads `/api/v1/community/follows/` and `/api/v1/finance/donation-intents/` only for email-verified users, matching backend permissions.
- Displays followed public projects.
- Counts a contribution as confirmed only when the API returns both `verified: true` and status `succeeded`; pending/created intents are separate and never included in confirmed totals.
- Does not initiate payments or present checkout/payout features.

## Security boundaries

- The app does not expose reviewer, finance administrator, administrator or super-administrator screens in mobile navigation.
- Client workspace selection is presentation only; backend endpoints enforce authentication, email verification and resource-level permissions.
- Private project and contribution responses are not persisted in AsyncStorage.
- The workspace child is keyed by account ID to avoid stale private data remaining visible across account changes.
- No backend endpoint, permission, schema, migration or finance rule was modified.

## Version and APK

- App/package version: `0.6.0`.
- Android `versionCode`: `6`.
- From project root: `npm run mobile:apk` (EAS `preview` profile; internal APK).
- Required once: authenticated EAS project and `EXPO_PUBLIC_API_URL` configured as the real deployed HTTPS API URL in the EAS `preview` environment.

## Verification

The workspace contract suite contains eleven dependency-free tests. Run `npm run test:stage12f`. Also run prior Stage 12B–12E and Stage 11/Vercel preflight suites. Full Expo typecheck, Android build, live API checks and device QA must be performed in the configured local/EAS environment; they are not implied by passing contract tests.
