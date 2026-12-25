# Roadmap

Ordered by what unblocks launch first. Dates are intentionally absent until a team size and budget are set.

## Now: make it launchable without money (gate G2)
- [ ] Run the Android app on an emulator and a real phone; fix what breaks
- [ ] Real SMTP and sending-domain authentication
- [ ] HTTPS deployment, real domain, `SITE_URL` for SEO
- [ ] Add a Postgres job to CI (catches database-specific failures)
- [ ] Error tracking for API, web and Android
- [ ] Database constraint for case-insensitive display names
- [ ] Object storage for media (replace local disk)
- [ ] Legal review of terms, privacy, refunds, guidelines; set the support email
- [ ] Backup restore drill
- [ ] Admin review flow refinement (queue, notes, assignment)

## Next: store and growth
- [ ] Push notifications for the closed app (EAS project, Firebase credentials)
- [ ] Nepali language for Android and remaining web screens
- [ ] Full project editor in the app (budget, milestones, media, evidence, submit)
- [ ] OpenAPI schema (`drf-spectacular`) and generated client types
- [ ] Playwright end-to-end tests in CI with axe accessibility checks
- [ ] Load test of the public API
- [ ] Creator analytics (views, follows, conversion)
- [ ] Higher-resolution hero and marketing images
- [ ] Play Store listing: assets, data-safety form

## Later: money (gate G3)
- [ ] Choose provider(s); contract and merchant approval; legal structure
- [ ] Live integration behind a feature flag; webhook signature and replay protection verified
- [ ] Staging reconciliation with real provider reports
- [ ] Independent penetration test
- [ ] Finance runbooks and reviewer training
- [ ] Refund and payout operations in production

## Ideas, not committed
Referrals, creator verification badges, email digests, iOS build, organization dashboards, CSV exports, in-app messaging between creator and backers, accessibility audit with real users.
