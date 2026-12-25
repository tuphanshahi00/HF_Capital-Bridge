# Testing strategy

| Level | Tool | Where | What it proves |
|---|---|---|---|
| Unit and API | Django `TestCase` / DRF `APITestCase` | `backend/apps/*/tests.py` | Models, permissions, flows, error shapes, ledger rules |
| Script checks | `unittest` | `scripts/tests/` | Setup scripts keep their safety gates, docs referenced by tests exist |
| Type checks | `tsc --noEmit` (strict) | `frontend/`, `mobile/` | Contracts between components |
| Build | `npm run build`, `expo export` | CI | The app bundles |
| Mobile unit | Node test runner via `tsx` | `mobile/tests/` | Formatting and progress helpers |
| Browser | Playwright + axe-core (ad hoc, not yet in the repo) | local | Flows, overflow at 390/768/1440 px, accessibility |

## Run everything
```bash
# backend (rate limits raised so repeated sign-ups in tests are not throttled)
cd backend
AUTH_REGISTER_RATE=1000/hour AUTH_EMAIL_VERIFICATION_RATE=1000/hour AUTH_LOGIN_RATE=1000/min AUTH_PASSWORD_RESET_RATE=1000/hour \
  python manage.py test --settings=config.settings.test
# script checks
python -m unittest discover -s scripts/tests -p "test_*.py"
# web
cd ../frontend && npx tsc --noEmit && npm run build
# mobile
cd ../mobile && npx tsc --noEmit && npm test
```

## What each change must test
- Permission rules: one test that an unauthorized user is refused.
- State changes: one test per allowed and per refused transition.
- Money: balanced entries, idempotent retries, reversals.
- Errors: the response code and body shape.
- UI: the keyboard path and the mobile width for any new screen.

## Gaps (tracked in ROADMAP)
1. Tests run on SQLite only. Postgres-only failures (such as `FOR UPDATE` over an outer join) are invisible. Add a Postgres service to CI.
2. No end-to-end browser tests in the repository.
3. No Android device tests; the app has not been run on a device yet.
4. No load test.
5. The setup script's test step may need raised rate limits as shown above.

## Manual smoke test before every release
1. Register, receive the code, verify, sign in, sign out.
2. Forgot password: link arrives and works.
3. Create a project, fill every step, submit.
4. As reviewer: approve and publish.
5. As guest: find the project, follow it (sign-in prompt appears), as user follow works.
6. Comment, report a comment, moderate it.
7. Admin: Users table shows names and emails; audit log shows the actions.
8. Mobile: first launch shows splash, onboarding, welcome; guest browsing; sign in; notification arrives.
