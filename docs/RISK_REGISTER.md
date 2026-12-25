# Risk register

Likelihood and impact: L (low), M (medium), H (high). Review monthly and before each release.

| ID | Risk | L | I | Mitigation | Owner |
|---|---|---|---|---|---|
| R1 | Fraudulent or misleading projects | M | H | Human review before listing, evidence review, reporting, audit log, refund and payout checks | Product / verification reviewers |
| R2 | Legal exposure from crowdfunding rules, KYC and consumer terms | M | H | Payments stay off until legal review; legal pages are drafts; no equity or lending | Owner / legal advisor |
| R3 | Payment provider onboarding delays | H | M | Mock provider and ledger already built; integrate one provider at a time | Product |
| R4 | Personal data leak (evidence, addresses) | L | H | Private media, field encryption, role checks, no real data in development, pen test before launch | Engineering / security |
| R5 | Emails not delivered (verification, reset) | H | M | Honest delivery status, `test_account_email` command, real SMTP or mail API, SPF/DKIM | Engineering |
| R6 | Account abuse (spam, fake sign-ups) | M | M | Rate limits, disposable-domain block, email verification, lockouts | Engineering |
| R7 | Neon or Postgres issues in production only (the studio-save 500 was one) | M | M | Run tests also against Postgres in CI, structured error handler with refs, migration gating | Engineering |
| R8 | Lost data | L | H | Managed backups, restore drill, separate migration URL, `NEON_BACKUP_CONFIRMED` gate | Engineering |
| R9 | Reviewer bottleneck slows creators | M | M | Review queue and assignment, SLA metric, more reviewers | Operations |
| R10 | Single developer or knowledge loss | M | M | These docs, tests, CI, decision log | Owner |
| R11 | Poor performance on low-end phones | M | M | Image budgets, CSS-only parallax, lazy charts, test on real devices | Engineering |
| R12 | Unverified mobile build (never run on a device as of this writing) | H | M | Run on emulator and a phone, then add device tests | Engineering |
