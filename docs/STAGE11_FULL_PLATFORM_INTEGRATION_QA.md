# Stage 11 — Full Platform Integration & Quality Assurance

## Scope and outcome

This stage audits the separate Vercel frontend/backend architecture, session and CSRF flow, API origin handling, role boundaries, campaign lifecycle, loading/error UI conventions, responsive CSS, and earlier-stage regression evidence. It adds repeatable frontend API-path tests and a repository-level integration preflight. It does not claim a live browser or production-domain test where deployment credentials/domains are not available.

## Integration findings

### Authentication and domains

- Frontend requests use `credentials: "include"`, `cache: "no-store"`, a CSRF bootstrap endpoint, and an `X-CSRFToken` header for writes.
- Django uses server-side `SessionAuthentication`, HttpOnly session and CSRF cookies, `SameSite=Lax`, and secure cookies when `DJANGO_ENV=production`.
- CORS credentials are enabled, but origins are allow-listed through `CORS_ALLOWED_ORIGINS`; CSRF origins are separately allow-listed through `CSRF_TRUSTED_ORIGINS`.
- **Deployment constraint:** frontend and backend should use custom hostnames under the same registrable domain, e.g. `app.example.com` and `api.example.com`. Unrelated `*.vercel.app` hostnames are cross-site; Lax cookies are not sent on cross-site fetches. CORS does not override cookie SameSite policy. No cookie policy was weakened to conceal this constraint.
- A real login/session persistence check still requires the actual two deployed origins, browser, and production environment variables.

### API and campaign lifecycle

- API paths reject absolute/protocol-relative URLs, encoded traversal, backslashes, duplicate path separators, and malformed percent encoding.
- Existing backend tests cover registration/email verification, CSRF enforcement, login/current-user/logout, creator submission requirements, review queue permissions, reviewer assignment, evidence review, approval evidence gates, and creator publication verification gates.
- Approval is not publication: creator publication remains separately gated by finalized creator verification and required campaign content. Payment eligibility remains disabled at approval.

### Roles, errors, loading, responsive web

- Existing backend tests assert non-staff denial, staff dashboard access, reviewer-only queue access, non-assignee decision denial, and admin assignment boundaries.
- Frontend API errors are normalized into `ApiError`; 401 has a user-facing session-expired mapping; transient GET failures retry once. Creator/Admin views expose loading skeletons and error states.
- Styles include tablet/mobile breakpoints and reduced-motion handling. This is a source-level audit only; no real-device visual test was possible in this environment.

## Verification run in this Stage 11 environment

| Check | Result | Evidence / limitation |
|---|---|---|
| Stage 11 static integration preflight | PASS | `python scripts/verify-stage11.py` — 20 checks passed after the final update. |
| Vercel split-deployment preflight | PASS | `python scripts/verify-vercel-deployment.py` — 12 checks passed. |
| Frontend API-path tests | PASS | `node --experimental-strip-types --test scripts/*.test.mjs` — 5 passed, 0 failed. |
| Python syntax compilation | PASS | `python -m compileall -q backend` and `scripts`. |
| JSON manifests/config | PASS | `frontend/package.json` and `frontend/vercel.json` parsed successfully. |
| Frontend dependency install/typecheck/build | NOT RUN TO COMPLETION | `npm ci --no-audit --no-fund` timed out at 300 seconds. Consequently `tsc`, Vite build and browser rendering were not verified. |
| Django test suite | NOT RUN | Django is not installed in the build environment. Backend runtime tests were not represented as passed. |
| Prior user-run targeted backend tests | PASS (historical) | User reported Stage 7 targeted `apps.accounts apps.adminops apps.campaigns`: 120 tests, OK. This is prior evidence, not a Stage 11 rerun and did not include `apps.core`. |
| Stage 8 core tests and full backend suite | PENDING | User has not supplied a run result for `python manage.py test apps.core` or the full suite. |
| Live Vercel login/session, API, role and campaign E2E | NOT VERIFIED | Requires deployed frontend/backend URLs, configured same-site custom domains, environment variables, and browser session. |
| Real-device mobile responsiveness | NOT VERIFIED | CSS/source inspection only; no browser/device automation available here. |

## Required release-candidate checks on the deployed domains

1. Confirm frontend and backend are same-site custom domains (for example `app.example.com` and `api.example.com`). If retaining unrelated `vercel.app` domains, stop and redesign/test cross-site auth before release.
2. Set exact HTTPS frontend origin in backend `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`; set backend origin in frontend `VITE_API_BASE_URL`; redeploy frontend after changing the Vite variable.
3. In a clean browser profile, register, verify email, sign in, reload, open a protected page, perform a protected write, sign out, and confirm `/auth/me/` returns unauthenticated afterwards. Inspect cookies and Network panel for CORS, cookie, or CSRF failures.
4. Verify Visitor/Investor cannot access Admin APIs; Creator can manage own drafts but cannot review campaigns; only assigned reviewers can decide; Admin can assign reviewers; unrelated users cannot read private evidence.
5. Submit a complete campaign, verify it appears in the review queue, have an authorized reviewer verify beneficiary evidence and approve it, then verify creator publication remains blocked until creator verification is finalized and required cover/content are present. Confirm public visibility only after publish succeeds.
6. Exercise empty, loading, API 400/401/403/404/429/5xx, offline and retry states at 360px, 390px, 768px and desktop widths.
7. Run on Windows: `python manage.py test apps.core`, then `python manage.py test --settings=config.settings.test`, and `npm ci`, `npm test`, `npm run build` in `frontend`.

## Release-readiness decision

**Not production-release-ready yet.** The static integration/security preflights and API-path tests pass, and existing backend test coverage is present. However, complete backend suite, frontend typecheck/build, live cross-domain authentication/API workflows, and real-device checks remain unverified. Keep payment collection, payouts, KYC-provider submissions and equity transactions disabled. Do not describe the platform as fully end-to-end tested until the pending checks above are completed.
