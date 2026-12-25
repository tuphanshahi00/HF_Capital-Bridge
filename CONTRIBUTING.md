# Contributing

## Setup
See `README.md` (Windows scripts or manual steps). Use fake data only.

## Workflow
1. Pick or create an item with an ID from `docs/PRD.md` and acceptance criteria.
2. Branch from `main`: `feat/short-name`, `fix/short-name`, `docs/short-name`.
3. Commit in small steps using Conventional Commits: `feat(campaigns): ...`, `fix(auth): ...`, `docs: ...`, `test: ...`, `chore: ...`.
4. Run the checks in `docs/TESTING.md`.
5. Open a pull request using the template. Squash-merge after one approval (two for auth, money, permissions, migrations on production data).
6. Add a line to `CHANGELOG.md` under "Unreleased".

## Rules
- Never commit `.env`, databases, uploads, `node_modules`, `.venv`, build output.
- Never put real user or beneficiary data in code, fixtures, logs or screenshots.
- Money code: Decimal only, idempotency keys on every write, append-only ledger, tests with it.
- Row locks use `select_for_update(of=("self",))`.
- Migrations: generate with Django, read them, never edit a migration that was applied anywhere shared; add a new one.
- UI text must be honest: do not say an email was sent, money moved or a number is real unless the API returned it.
- Keep functions small and name things after the domain.

## Review checklist
Correctness, permissions, failure paths, migration safety, tests, text honesty, accessibility, performance of new queries (use `select_related` / `prefetch_related`), docs.

## Reporting security issues
See `SECURITY.md`. Do not open public issues for vulnerabilities.
