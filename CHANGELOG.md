# Changelog

Format: [Keep a Changelog](https://keepachangelog.com), versions follow Semantic Versioning once releases are tagged.

## [Unreleased]
### Added
- Android app (Expo): splash, onboarding, welcome, guest browsing, sign-in gate, discussion, my projects, avatar upload, offline banner, notifications with sound, deep links.
- Push notifications: `DeviceToken` model, `POST /community/devices/`, Expo push sending after commit.
- `create_admin`, `doctor`, `test_account_email` management commands; `scripts/migrate-local-windows.ps1`.
- Product and engineering documents: PRD, system design, data model, API overview, SDLC, testing, deployment, roadmap, risk register, decision log.
- CI workflow and pull request template.

### Changed
- Row locks no longer lock the nullable side of outer joins (fixes 500 on project save and submit with PostgreSQL).
- Web: CSS scroll-driven parallax, background images prefetched and decoded ahead of scroll, earlier reveal animations.
- Admin Users table shows name, email, role, verified state, status.
- Registration, email verification and password reset report delivery honestly.
- URLs are path-based (no `#`); legacy hash links are redirected.

### Removed
- Retired phase, stage and implementation reports and the generated development report.

## [0.1.0] - pre-release baseline
Accounts, organizations, campaigns with review workflow, finance ledger (mock provider), community, fulfilment, admin operations, CMS, web app.
