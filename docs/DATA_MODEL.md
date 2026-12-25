# Data model

Primary keys are UUIDs. Timestamps are timezone-aware. Names below match the Django models.

```mermaid
erDiagram
  User ||--o{ StaffRoleAssignment : has
  User ||--o{ Campaign : creates
  User ||--o{ CampaignFollow : follows
  User ||--o{ Notification : receives
  User ||--o{ DeviceToken : registers
  Organization ||--o{ OrganizationMembership : has
  Organization ||--o{ Campaign : runs
  Campaign ||--o{ CampaignBudgetItem : plans
  Campaign ||--o{ CampaignMilestone : plans
  Campaign ||--o{ CampaignRewardTier : offers
  Campaign ||--o{ CampaignMedia : shows
  Campaign ||--o{ CampaignEvidence : proves
  Campaign ||--o{ CampaignReviewEvent : reviewed_by
  Campaign ||--o{ CampaignUpdate : posts
  Campaign ||--o{ CampaignComment : discusses
  Campaign ||--o{ DonationIntent : receives
  DonationIntent ||--o{ PaymentAttempt : paid_by
  PaymentAttempt ||--o{ ProviderEvent : reports
  DonationIntent ||--o{ LedgerTransaction : posts
  LedgerTransaction ||--o{ LedgerEntry : balanced_by
  LedgerAccount ||--o{ LedgerEntry : holds
  DonationIntent ||--o{ RefundRecord : refunded_by
  Campaign ||--o{ PayoutRequest : pays_out
  DonationIntent ||--o| RewardOrder : fulfils
```

## By app

| App | Models |
|---|---|
| accounts | `User`, `EmailVerificationToken`, `StaffRoleAssignment` |
| organizations | `Organization`, `OrganizationMembership`, `OrganizationInvitation`, `OrganizationAuditEvent`, `OrganizationEvidence`, `OrganizationEvidenceReviewEvent` |
| campaigns | `Campaign`, `CampaignBudgetItem`, `CampaignMilestone`, `CampaignFAQ`, `CampaignRewardTier`, `CampaignRewardAddOn`, `CampaignMedia`, `CampaignEvidence`, `CampaignEvidenceReviewEvent`, `CampaignTeamMembership`, `CampaignReviewEvent`, `CampaignUpdate` |
| finance | `DonationIntent`, `DonationIntentAddOn`, `LedgerAccount`, `LedgerTransaction`, `LedgerEntry`, `RefundRecord`, `PayoutRequest`, `SettlementReconciliation`, `SettlementReconciliationLine` |
| payments | `PaymentQuote`, `PaymentAttempt`, `ProviderEvent` |
| fulfilment | `RewardOrder`, `RewardOrderAddOn`, `RewardSurveyQuestion`, `RewardFulfilmentEvent` |
| community | `CampaignFollow`, `CampaignComment`, `CampaignCommentReport`, `CampaignPoll`, `CampaignPollOption`, `CampaignPollVote`, `Notification`, `DeviceToken` |
| adminops | `AdminAuditEvent`, `StaffRoleChangeRequest`, `SupportTicket`, `FeedbackEntry`, `SecurityControlEvidence`, `PenetrationTestAssessment` |
| cms | `CmsMediaAsset`, `CmsEntry`, `CmsRevision` |

## Enumerations that drive behaviour

- Campaign status: draft, submitted, under_review, changes_requested, rejected, approved, published, active, paused, completed, expired, cancelled.
- Campaign model: donation, reward, lending (disabled), equity (disabled).
- Staff roles: verification_reviewer, finance_reviewer, moderator, support, security_admin, administrator.
- Notification kind: campaign_update, comment, reply, new_follower, contribution, reward_order, fulfilment, system.

## Integrity rules (enforced in code or constraints)
- Ledger transactions and entries are immutable: model code raises on update or delete, corrections are reversals.
- A provider event id is processed once.
- Notifications are deduplicated by `(recipient, dedupe_key)`.
- A push token belongs to one user (unique token).
- Emails are unique in the database; display names are unique (case-insensitive) through a check in the registration and profile serializers, so concurrent sign-ups could still race (add a database constraint before launch).
- Money-moving records carry an `idempotency_key` (unique) so retries cannot double-post.
- Money fields use `Decimal`, never floats.

## Sensitive data
Shipping addresses and survey answers: encrypted fields. Evidence and organization documents: private files. Staff role grants: protected foreign keys so history cannot be deleted by removing a user.

Regenerate this overview from models after large changes: `python manage.py graph_models` is not installed; update by hand or add `django-extensions` in development.
