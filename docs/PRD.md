# Product Requirements Document (PRD): Capital Bridge

| | |
|---|---|
| Status | Living document. Reflects the code in this repository. |
| Product | Capital Bridge, a crowdfunding platform for projects in Nepal |
| Surfaces | Web app (React), Android app (Expo), HTTP API (Django REST) |
| Owner | Product owner (to be named). Fill in before launch. |

Anything marked **Open** is a decision this repository cannot make (legal, commercial, provider contracts).

## 1. Problem

People and groups in Nepal who need funding for community, education, health, environment, livelihood, arts, technology or emergency projects have no trusted, local place to present a plan and let people follow it. Supporters have no easy way to judge whether a project is real, what the money is for, or what happened afterwards.

## 2. Vision and positioning

A Kickstarter-style platform where every project is **reviewed by a person before it is listed**, plans are shown up front (goal, budget, milestones, rewards, evidence), and progress is communicated through updates and discussion. Brand line: "Build • Grow • Prosper".

Non-goals for the current release: equity or investment offerings, lending, all-or-nothing funding claims, and any claim about money moving before payments are enabled (see section 9).

## 3. Users and roles

| Role | Who | Main needs |
|---|---|---|
| Guest | Anyone | Browse projects and content without an account |
| Backer / supporter | Registered, verified user | Follow projects, comment, vote in polls, (later) contribute and track reward orders |
| Creator | Registered user (or organization member) | Draft, submit, publish and update projects; answer questions; fulfil rewards |
| Organization member | Owner / member of a registered organization | Run projects under an organization; verified through evidence review |
| Staff | Verification reviewer, finance reviewer, moderator, support, security admin, administrator | Review projects, evidence, refunds, payouts; moderate comments; answer support; manage staff roles |
| Content editor | Staff with CMS access | Edit CMS pages and journal articles |

## 4. Product principles

1. **Honest by default.** The UI never claims something happened (email sent, payment taken, funds raised) unless the backend confirmed it. Fabricated stats, testimonials or social proof are not allowed.
2. **Reviewed before listed.** Publishing a project requires a reviewer decision.
3. **Guests can look, accounts can act.** Browsing needs no account; anything that changes data does.
4. **Private data stays private.** Evidence files and shipping addresses are access-controlled, and addresses and survey answers are encrypted at rest.
5. **Money paths are append-only and audited.** Ledger entries are never edited; staff actions are written to an audit log.

## 5. Functional requirements

Priority: **P0** needed for a safe launch, **P1** needed soon after, **P2** later. Status reflects the repository today: Done, Partial, Not started.

### 5.1 Accounts and identity
| ID | Requirement | Pri | Status |
|---|---|---|---|
| ACC-1 | Register with email, display name and password; reject duplicate emails and display names, disposable domains and weak passwords | P0 | Done |
| ACC-2 | Verify email with a 6-digit code that expires (10 min), with attempt lockout and resend cooldown | P0 | Done |
| ACC-3 | Sign in / out with server sessions and CSRF protection; rate-limited | P0 | Done |
| ACC-4 | Forgot / reset password by emailed link; honest delivery status | P0 | Done (needs real SMTP configured) |
| ACC-5 | Profile (name, bio, location, avatar), password change, list and revoke sessions, deactivate account | P1 | Done |
| ACC-6 | Staff roles with two-person approval for role changes; first administrator created with `create_admin` | P0 | Done |

### 5.2 Projects (campaigns)
| ID | Requirement | Pri | Status |
|---|---|---|---|
| CAM-1 | Create a draft and edit it in a guided dashboard editor (basics, story, rewards, plan, media, evidence, updates, submit) | P0 | Done (web); basic draft in Android |
| CAM-2 | Budget items, milestones, FAQs, reward tiers and add-ons | P0 | Done |
| CAM-3 | Cover and gallery media, evidence uploads (private) | P0 | Done |
| CAM-4 | Submit for review; reviewer approves, requests changes or rejects; publish | P0 | Done |
| CAM-5 | Team members with roles on a project; organizations with verification evidence | P1 | Done |
| CAM-6 | Public project page with progress, story, plan, updates | P0 | Done |
| CAM-7 | Creator posts updates to followers | P1 | Done |
| CAM-8 | Funding models: donation and reward. Lending and equity exist as disabled values pending legal review | P0 | Donation and reward Done; others deliberately disabled |

### 5.3 Discovery and content
| ID | Requirement | Pri | Status |
|---|---|---|---|
| DIS-1 | Search, category filter and sort | P0 | Done |
| DIS-2 | Home, How it works, Trust, Journal, legal pages, SEO per route | P0 | Done |
| DIS-3 | CMS for pages and articles with revisions | P1 | Done |
| DIS-4 | English and Nepali interface text | P1 | Web partial; Android not started |

### 5.4 Community
| ID | Requirement | Pri | Status |
|---|---|---|---|
| COM-1 | Follow projects; feed of updates | P1 | Done |
| COM-2 | Comments with replies, reporting and moderation queue | P1 | Done |
| COM-3 | Polls on a project | P2 | Done (API) |
| COM-4 | Notifications in app, plus push with sound on Android | P1 | In-app Done; push needs EAS and Firebase setup |

### 5.5 Money (disabled by design)
| ID | Requirement | Pri | Status |
|---|---|---|---|
| FIN-1 | Donation intents, payment quotes and attempts, provider events (mock provider only) | P0 | Built against a mock; **no live provider** |
| FIN-2 | Double-entry ledger accounts, transactions and entries | P0 | Built |
| FIN-3 | Refunds and payouts with maker-checker review | P0 | Built |
| FIN-4 | Settlement reconciliation | P1 | Built |
| FIN-5 | Real provider integration (e.g. eSewa, Khalti, bank) | P0 for launch with money | **Open**: provider contract, merchant approval, legal structure |
| FIN-6 | Rewards fulfilment: orders, surveys, shipping, status events | P1 | Done |

### 5.6 Administration and trust
| ID | Requirement | Pri | Status |
|---|---|---|---|
| ADM-1 | Admin dashboard, users, creators, campaigns, organizations, payments, refunds, payouts, reports | P0 | Done (flow refinement pending) |
| ADM-2 | Audit log of staff actions | P0 | Done |
| ADM-3 | Support tickets and feedback inbox | P1 | Done |
| ADM-4 | Security control evidence, penetration-test tracking, launch-readiness checklist | P1 | Done |
| ADM-5 | Analytics overview | P2 | Done (basic) |

## 6. Non-functional requirements

| Area | Requirement | Current state |
|---|---|---|
| Performance | Home first paint under 1 s on broadband through the production server; smooth scrolling (no main-thread parallax) | Measured locally ~0.26 s first paint; headless scroll at 60 fps. Real-device testing pending |
| Availability | Health endpoints for liveness and readiness | `/health/live`, `/health/ready` |
| Security | OWASP ASVS-style baseline: sessions, CSRF, rate limits, Argon2 passwords, private media, encrypted PII, audit log | See `SECURITY_BASELINE.md`. Independent pen test not done |
| Privacy | Minimal personal data; consent banner; draft legal pages | Legal text is a draft and needs review |
| Accessibility | WCAG 2.1 AA target | axe checks on main web pages were clean; Android not audited |
| SEO | Per-route titles, descriptions, canonical, sitemap, JSON-LD | Done; needs the real domain (`SITE_URL`) |
| Reliability | Honest error handling, no silent failures | Structured API error format `{code, detail, ref}` |
| Portability | Same API for web and mobile | Yes |
| Maintainability | Tests, typed frontend, documented decisions | 214 backend tests, TypeScript strict |

## 7. Success metrics (proposed, none measured yet)

- Activation: share of registered users who verify email within 24 h.
- Creator conversion: drafts started to projects submitted; submitted to approved.
- Review turnaround: median hours from submit to decision.
- Engagement: follows per published project; comment response time by creators.
- Quality: share of approved projects that post at least one update.
- Reliability: API error rate, p95 latency, email delivery success.

## 8. Scope by release

| Release | Contents |
|---|---|
| Current (pre-launch) | Everything marked Done above, payments disabled |
| R1 launch (no money) | Real SMTP, HTTPS deployment, real domain, legal review of policies, Play Store listing |
| R2 payments | One live provider, reconciliation in production, refund and payout operations, finance runbook |
| R3 growth | Nepali on all surfaces, push notifications, creator analytics, referrals |

## 9. Constraints and assumptions

- Online payments are off. No screen may suggest otherwise.
- No equity, lending or "all-or-nothing" claims until legal sign-off (**Open**).
- Fees are not published (**Open**); the UI says so.
- Legal pages are drafts; support email is empty until set in `frontend/src/config/site.ts`.
- Hero and marketing photos must be owned or licensed.

## 10. Risks

See `RISK_REGISTER.md`.

## 11. Open questions

1. Which payment providers and which legal entity will collect and settle funds?
2. What platform fee, and who pays provider fees?
3. Which categories need extra verification (health, emergency)?
4. Data retention periods for evidence files and closed accounts.
5. Support staffing and review SLAs.
