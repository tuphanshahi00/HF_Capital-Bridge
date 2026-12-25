# DevOps, testing and process questions

**Q: How do you test?**
Say: 214 automated backend tests (SQLite in memory) covering models, permissions, flows and error shapes; script tests for the setup scripts' safety gates; TypeScript strict checks and production builds for web and mobile; unit tests for mobile helpers. Browser checks with Playwright and axe were run manually. Commands: `docs/TESTING.md`.

**Q: What is the test coverage?**
Say: We have not measured line coverage. We can say what areas have tests (auth, campaigns, finance, community, fulfilment, admin, CMS) and name the gaps: no Postgres CI job, no end-to-end browser tests in the repository, no device tests, no load tests.

**Q: Do you have CI/CD?**
Say: A GitHub Actions workflow is written (backend checks and tests, script tests, web typecheck and build, mobile typecheck and tests). It has not run on GitHub yet. Deployment is documented but not automated.

**Q: How do you deploy?**
Say: API as a gunicorn Docker image on any container host, Neon PostgreSQL, Redis for shared throttling, web on Vercel or the included Node server. Steps, environment variables and a runbook are in `docs/DEPLOYMENT.md`. Not yet deployed to a real production environment.

**Q: What is your development process?**
Say: Agile with Scrumban and stage gates (`docs/SDLC.md`): two-week iterations, small vertical slices, trunk-based branching, pull requests with a checklist, definition of done, and gates for public beta, live money and the Play Store. Early development was done in numbered phases with reviews; those reports were retired.

**Q: How do you manage environments?**
Say: Local (SQLite, fake data), CI, staging (separate Neon branch) and production. Configuration only through environment variables (`.env.example` lists them all).

**Q: Monitoring?**
Say: Health endpoints (`/health/live`, `/health/ready`), a `doctor` command, and error references in logs. Error tracking, metrics and alerts are planned, not set up.

**Q: How do you handle database changes in releases?**
Say: Backward-compatible migrations first (add before use, remove later), backup confirmation gate, separate migration connection, deploy API then web, roll back the app image but not data-writing migrations.

**Q: What would you automate next?**
Say: Postgres in CI, Playwright and axe in CI, dependency and secret scanning, automated deploy to staging, OpenAPI client generation.

**Q: How did you work as a team / split the work?**
Say: Describe your real split. Suggested neutral framing: backend and data, web experience, mobile, and product/documentation. Do not invent roles; say who actually did what.

**Q: How did you use AI tools?**
Say: Be honest and specific. If asked, say AI-assisted development was used for code and documentation drafting, and that outputs were checked with tests, type checks and builds; known unverified areas are listed in file 08. Judges generally value transparency here more than concealment.

**Q: What did you learn / what would you do differently?**
Say: Test on the production database engine early (a Postgres-only locking bug slipped through SQLite tests), measure performance on real devices, and verify email delivery before building flows that depend on it.
