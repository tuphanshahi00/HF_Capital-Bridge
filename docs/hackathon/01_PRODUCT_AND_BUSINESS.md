# Product and business questions

## Problem and users

**Q: What problem are you solving?**
Say: People and groups in Nepal with a credible community, education, health, livelihood or environment project have no trusted local place to present a plan, and supporters cannot easily judge whether a project is real or what happened to it.
Details: See `docs/PRD.md` section 1. We do not claim to have measured the size of the gap; it is our starting hypothesis, to be tested with creators and reviewers.

**Q: Who are your users?**
Say: Four groups: guests who browse, supporters who follow and discuss, creators (individuals and verified organizations) who run projects, and staff who review and moderate. Roles are implemented: guest, user, creator, organization member, and six staff roles (verification reviewer, finance reviewer, moderator, support, security admin, administrator).

**Q: Why would a creator choose you over Facebook posts or a bank-transfer appeal?**
Say: A structured plan (budget, milestones, rewards, evidence), human review that gives supporters a reason to trust it, updates and discussion in one place, and a record of what was promised. That is the product promise; we have not yet proven preference with real users.

**Q: What makes it different from Kickstarter or GoFundMe?**
Say: Local focus and local review before listing, Nepali-language support (partial today), organization verification with evidence, and money controls designed for a regulated environment (append-only ledger, two-person refunds and payouts). Be careful: we are not claiming a bigger feature set; we are claiming a local, review-first trust model.

## Trust

**Q: How do you stop fake or fraudulent projects?**
Say: Nothing goes public without a human reviewer. Reviewers can approve, request changes or reject; they see budget, milestones and uploaded evidence, and every decision is recorded in a review history. Organizations go through evidence verification. The community can report comments; moderators act on reports. Refunds and payouts need a second reviewer.
Honest limit: reviewers can be fooled; there is no automated identity verification and no external KYC provider yet.

**Q: How do supporters know money is used properly?**
Say: Projects show a budget and milestones, creators post updates to followers, and payouts are tied to review. When payments go live, every movement is a ledger entry that cannot be edited, only reversed, and reconciled against provider reports.
Honest limit: payments are not live, so none of this has handled real money.

**Q: Why is online payment not enabled?**
Say: A deliberate decision (ADR-006). It needs a provider contract, merchant approval and legal confirmation of how funds are collected and settled. We built and tested the money machinery against a mock provider so integration is the remaining step, and the interface never claims money moved.

## Business model

**Q: How do you make money?**
Say: Not decided. The expected model is a platform fee on successfully funded projects plus provider fees passed through, but fees are listed as an open question in the PRD and the website says fees are not published. Do not quote a percentage.

**Q: What are your unit economics?**
Say: We have not measured them. Costs today are hosting (a small API instance, Neon database, static web hosting) and email; review labour is the main variable cost. We would measure review hours per approved project first.

**Q: What is your go-to-market?**
Say: Start with verified organizations and local community groups where trust already exists, run a small number of reviewed projects, and publish their outcomes. Not yet executed.

## Legal and compliance

**Q: Is this legal in Nepal?**
Say: We do not give legal conclusions. The platform deliberately excludes equity and lending (the model values exist but are disabled), keeps payments off, and marks legal pages as drafts pending review by a lawyer. Crowdfunding, payments and KYC rules must be confirmed with counsel and the central bank's requirements before money is enabled.

**Q: What about personal data and privacy?**
Say: Minimal data collected, a consent banner, shipping addresses and survey answers encrypted at rest, evidence files private, staff actions audited. A privacy policy draft exists; retention periods are an open question.

## Impact and sustainability

**Q: What impact do you expect?**
Say: We have no impact numbers because there are no live projects with money. Metrics we would track: submitted-to-approved rate, review turnaround, follows per project, update frequency, funded share, and fulfilment rate (see PRD section 7).

**Q: What are the biggest risks?**
Say: Fraud, legal exposure, payment-provider onboarding, reviewer capacity, and email deliverability. The full list with mitigations is `docs/RISK_REGISTER.md`.

**Q: What would you do with another month?**
Say: Verify the Android app on devices, real email and HTTPS deployment, Postgres in CI, error tracking, one real payment provider in staging, and a pilot with 3 to 5 real projects. See `docs/ROADMAP.md`.

## Product decisions

**Q: Why can guests browse but not follow or comment?**
Say: To remove friction for discovery while keeping accountability for actions. Web and Android both let guests browse everything; follow, comment, create and back prompt sign-in with a reason.

**Q: Why human review instead of automation?**
Say: Trust is the product. Automation can assist later (duplicate detection, risk flags), but the decision stays with a person.

**Q: Why donation and reward models only?**
Say: They are the least regulated forms. Lending and equity are intentionally disabled until legal review.
