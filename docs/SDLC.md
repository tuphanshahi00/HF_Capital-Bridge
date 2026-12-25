# Software development life cycle (SDLC)

## Model in use: Agile, iterative and incremental (Scrumban), with gated releases

Capital Bridge is built in small vertical slices (database, API, web, mobile, tests, docs together), reviewed and released incrementally. Money, security and legal areas add **stage gates** because mistakes there are costly. This is a lightweight Agile process for a small team; it is not a Waterfall plan and not full Scrum ceremonies.

How the project got here: the first stages were delivered as numbered phases (identity, campaigns, finance, community, admin, UI) with a review at the end of each. Those phase reports have been retired. This document is the process going forward.

## Why this model
- Requirements change as real users and reviewers give feedback (Agile fits).
- Several areas need hard sign-off before real money or personal data are involved (gates).
- One small team, so a visible board and small batches beat heavy ceremony (Scrumban).

## Cadence

| Activity | Frequency | Output |
|---|---|---|
| Backlog refinement | Weekly, 30 min | Ordered backlog with acceptance criteria |
| Iteration planning | Every 2 weeks | Iteration goal and committed items |
| Daily check-in | Daily, async note is enough | Blockers visible |
| Review / demo | End of iteration | Working software shown against the goal |
| Retrospective | End of iteration | 1 to 3 concrete process changes |
| Release | When the gate checklist passes | Tagged version, changelog entry |

Work-in-progress limit: no more than 3 items in progress per developer.

## Work item flow

```mermaid
flowchart LR
  A[Idea / request] --> B[Refined: PRD ID, acceptance criteria]
  B --> C[Design note if it touches data, money or security]
  C --> D[Build on a branch: code + tests + docs]
  D --> E[Pull request + CI]
  E --> F[Review]
  F --> G[Merge to main]
  G --> H[Staging check]
  H --> I[Release]
  I --> J[Monitor, feedback]
  J --> A
```

## Definition of ready
A item can start when it has: a PRD requirement ID (or a stated reason), acceptance criteria, known dependencies, and for risky areas a short design note (what changes in data, permissions, failure modes).

## Definition of done
- Code merged through a pull request with a passing CI run.
- Tests added or updated (backend: `manage.py test`; web: `tsc` and build; mobile: `tsc` and `npm test`).
- Migrations generated, reviewed and reversible where possible.
- No new secret, no real personal data in code, fixtures or logs.
- User-facing text is honest: it states only what the backend confirmed.
- Docs updated (PRD status, API overview, data model, changelog) if behaviour changed.
- Accessibility and mobile-width check for UI changes.

## Environments

| Environment | Purpose | Data | Database |
|---|---|---|---|
| Local | Development | Fake only | SQLite (default) or a Postgres branch |
| CI | Automated checks | Fixtures | In-memory SQLite (add Postgres, see ROADMAP) |
| Staging | Pre-release checks, demos | Fake or anonymised | Separate Neon branch |
| Production | Real users | Real | Neon production with backups |

## Branching and releases
Trunk-based with short-lived branches: `main` is always releasable; feature branches are named `feat/…`, `fix/…`, `docs/…`; merges by squash. Versioning follows Semantic Versioning (`MAJOR.MINOR.PATCH`) for the web/API release and the Android `versionCode` increments on every store upload. Details in `CONTRIBUTING.md`.

## Stage gates

| Gate | Required before | Checklist |
|---|---|---|
| G1 Internal alpha | Inviting testers | Email works, migrations clean, admin created, smoke test passes |
| G2 Public beta (no money) | Public sign-ups | HTTPS and real domain, SMTP with SPF/DKIM, legal pages reviewed, backups and a restore test, error tracking, privacy policy |
| G3 Money enabled | Any live payment | Provider contract and merchant approval, legal structure confirmed, independent penetration test, reconciliation proven in staging, refund and payout runbooks, finance reviewers trained |
| G4 Store release | Play Store | Data-safety form, privacy policy URL, signed release build over HTTPS, device test matrix |

The in-app launch-readiness checklist (`/api/v1/admin/security/launch-readiness/`) tracks security evidence for G3.

## Quality practices
- Automated tests on every pull request; money, auth and permission code needs tests with it.
- Peer review by someone other than the author; security-sensitive changes need a second reviewer.
- Static checks: TypeScript strict for web and mobile, Django system checks, migration consistency check.
- Dependency updates reviewed monthly; security advisories handled within a week.
- Incident handling and post-incident review: see `DEPLOYMENT.md`.

## Roles (fill in names)
Product owner, tech lead, backend developer, frontend/mobile developer, QA (can be shared), operations/support lead, finance reviewer lead, legal advisor (external).
