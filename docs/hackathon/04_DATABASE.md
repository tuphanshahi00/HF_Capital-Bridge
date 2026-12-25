# Database questions

**Q: Which database and why?**
Say: PostgreSQL on Neon (ADR-001): relational integrity for money and reviews, managed backups with point-in-time restore, and database branches for staging. Locally and in tests we use SQLite.

**Q: Describe the schema.**
Say: About 55 tables across 9 apps with models, UUID primary keys. Core entities: User, Organization, Campaign (with budget items, milestones, FAQs, reward tiers, media, evidence, team, review events, updates), DonationIntent, PaymentQuote, PaymentAttempt, ProviderEvent, LedgerAccount/Transaction/Entry, RefundRecord, PayoutRequest, SettlementReconciliation, RewardOrder, CampaignFollow, CampaignComment, Notification, DeviceToken, CMS entries, audit and support records. ER diagram: `docs/DATA_MODEL.md`.

**Q: How do you keep money data correct?**
Say: Decimal fields only, never floats. Ledger transactions and entries are immutable (model code raises on update or delete), entries must balance, and corrections are reversals. Money-moving records have unique idempotency keys so a retried request cannot post twice. Provider events are deduplicated by event ID.

**Q: What about sensitive data?**
Say: Shipping addresses and survey answers are encrypted at rest with a key from the environment. Evidence and organization documents are private files served only through permission-checked endpoints. Staff role history uses protected foreign keys so it cannot be wiped by deleting a user.

**Q: How do you handle migrations safely?**
Say: Django migrations reviewed before applying; a CI check fails if models and migrations differ. For Neon we use a separate direct connection URL for migrations, required target and backup-confirmation variables, and gated scripts so a production schema is never changed by accident. Locally a script applies migrations to SQLite only.

**Q: Why pooled and direct URLs?**
Say: Neon's pooler is good for many short app connections but not for schema changes. The app uses the pooled URL; migrations use the direct one.

**Q: How do you query efficiently?**
Say: `select_related` and `prefetch_related` on list and detail views, cached public statistics (60 s), cached sessions, persistent connections. We have not yet analysed slow queries on a production-sized dataset, so indexes beyond Django's defaults and the unique constraints are to be added from evidence.

**Q: How do backups and recovery work?**
Say: Neon point-in-time restore; a restore drill and recovery targets (RPO, RTO) are still to be defined and tested before launch (`docs/DEPLOYMENT.md`).

**Q: How do you test against the database?**
Say: Tests use in-memory SQLite for speed and safety. That hid one Postgres-only bug (row locking), so a Postgres job in CI is the first roadmap item for the test setup.

**Q: What integrity gaps remain?**
Say: Display-name uniqueness is checked in application code, not by a database constraint, so a rare race is possible; adding a case-insensitive unique constraint is on the roadmap. Local media is on disk, not in the database or object storage.

**Q: How would the data grow?**
Say: Notifications, comments and ledger entries grow fastest. Plan: indexes from slow-query evidence, archive old notifications, partition or archive ledger history if needed. No volume test has been done.
