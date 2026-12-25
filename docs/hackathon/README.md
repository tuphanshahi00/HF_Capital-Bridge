# Hackathon Q&A pack

Prepared answers to questions judges and mentors are likely to ask about Capital Bridge. Every answer is tied to something that exists in this repository. Where something is **not done or not verified**, the answer says so, because a confident wrong answer costs more than an honest "not yet, and here is the plan".

| File | Covers |
|---|---|
| [01_PRODUCT_AND_BUSINESS.md](01_PRODUCT_AND_BUSINESS.md) | Problem, users, differentiation, trust, revenue, legal, impact, competition |
| [02_BACKEND.md](02_BACKEND.md) | Architecture, API design, auth, payments and ledger, review workflow, errors, scaling |
| [03_FRONTEND.md](03_FRONTEND.md) | React app, routing, performance, animation, accessibility, SEO, state and API client |
| [04_DATABASE.md](04_DATABASE.md) | Schema, PostgreSQL/Neon choice, migrations, integrity, encryption, backups, scale |
| [05_MOBILE.md](05_MOBILE.md) | Android app, guest mode, notifications, offline, what is unverified |
| [06_SECURITY_AND_TRUST.md](06_SECURITY_AND_TRUST.md) | Threats, controls, abuse, privacy, compliance, honest gaps |
| [07_DEVOPS_TESTING_AND_PROCESS.md](07_DEVOPS_TESTING_AND_PROCESS.md) | Tests, CI, deployment, monitoring, SDLC, team workflow |
| [08_DEMO_SCRIPT_AND_HONEST_LIMITS.md](08_DEMO_SCRIPT_AND_HONEST_LIMITS.md) | 5-minute demo flow, numbers you may quote, claims to avoid, tough-question handling |

## How to use it
1. Read file 08 first. It lists what you may claim and what you must not.
2. Each file is organised as **Question, short answer (say this), details (if they dig)**.
3. Numbers marked *measured* were measured on a developer machine, not on production. Say "in our local tests".
4. If a question is not covered, answer from the principle in `docs/PRD.md` section 4 and say what you would verify.

## Fast facts (checked against the repo)
- Stack: Django 6.1 + DRF, PostgreSQL (Neon), React 18 + Vite + TypeScript, Expo React Native.
- 10 backend apps, 131 URL patterns, 214 automated backend tests passing.
- About 11,400 lines of backend code (excluding tests and migrations), 3,700 lines of backend tests, about 5,000 lines of web TypeScript, about 1,600 lines of mobile TypeScript.
- Payments are **disabled**; the ledger, refunds, payouts and reconciliation are built against a mock provider.
