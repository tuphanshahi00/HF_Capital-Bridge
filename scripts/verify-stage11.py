#!/usr/bin/env python3
"""Static integration and regression preflight for Capital Bridge Stage 11."""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
passed: list[str] = []
failed: list[str] = []

def check(condition: bool, label: str) -> None:
    (passed if condition else failed).append(label)

def read(path: str) -> str:
    return (ROOT / path).read_text(encoding='utf-8')

api = read('frontend/src/lib/api.ts')
session = read('frontend/src/lib/session.tsx')
settings = read('backend/config/settings/base.py')
prod = read('backend/config/settings/production.py')
accounts = read('backend/apps/accounts/tests.py')
campaigns = read('backend/apps/campaigns/tests.py')
admin = read('backend/apps/adminops/tests.py')
creator_ui = read('frontend/src/pages/Creator.tsx')
admin_ui = read('frontend/src/pages/Admin.tsx')
responsive = '\n'.join(p.read_text(encoding='utf-8', errors='replace') for p in (ROOT / 'frontend/src/styles').glob('*.css'))

check('credentials: "include"' in api, 'Frontend API sends credentialed requests')
check('cache: "no-store"' in api, 'Authenticated API responses are not cached by fetch')
check('csrfToken' in api and 'X-CSRFToken' in api, 'Frontend bootstraps and sends CSRF token')
check('normalizeApiPath' in api and 'normalizeApiBaseUrl' in api, 'Frontend constrains API origin and relative paths')
check('setUser(data.user)' in session and 'get<{ user: User }>("/auth/me/")' in session, 'Session provider hydrates and updates server-backed user')
check('CORS_ALLOW_CREDENTIALS = True' in settings, 'Django enables credentialed CORS')
check('SESSION_COOKIE_SAMESITE = "Lax"' in settings and 'CSRF_COOKIE_SAMESITE = "Lax"' in settings, 'Session and CSRF cookies retain same-site Lax policy')
check('SESSION_COOKIE_HTTPONLY = True' in settings and 'CSRF_COOKIE_HTTPONLY = True' in settings, 'Session and CSRF cookies are HttpOnly')
check('CSRF_TRUSTED_ORIGINS = env_csv' in settings and 'CORS_ALLOWED_ORIGINS = env_csv' in settings, 'CORS and CSRF origins are environment allow-listed')
check('DATABASE_URL' in prod and 'SECURE_SSL_REDIRECT' in prod, 'Production settings enforce database and HTTPS prerequisites')
check('test_csrf_bootstrap_returns_token_and_login_rejects_missing_csrf' in accounts, 'Backend tests cover CSRF bootstrap and login rejection')
check('test_login_current_user_profile_and_logout_use_server_session' in accounts, 'Backend tests cover server-side login, session and logout')
check('test_creator_can_submit_draft' in campaigns and 'test_creator_cannot_publish_without_finalized_creator_identity_verification' in campaigns, 'Backend tests cover creator submission and publish gate')
check('test_approval_does_not_enable_payments' in campaigns and 'test_campaign_approval_is_blocked_until_beneficiary_evidence_is_verified' in campaigns, 'Backend tests cover reviewer approval and evidence gate')
check('test_non_reviewer_cannot_access_review_queue' in campaigns and 'test_non_assignee_cannot_decide_assigned_case' in campaigns, 'Backend tests cover reviewer role and assignment boundaries')
check('test_non_staff_cannot_access_admin_dashboard' in admin and 'test_staff_user_can_access_admin_dashboard' in admin, 'Backend tests cover staff/non-staff authorization')
check('review-queue' in admin_ui and 'campaigns/review-queue' in admin_ui, 'Admin UI consumes campaign review queue')
check('campaigns/mine' in creator_ui and 'submit' in creator_ui, 'Creator UI consumes own campaigns and submission workflow')
check('@media (max-width:' in responsive and 'prefers-reduced-motion' in responsive, 'Responsive breakpoints and reduced-motion styles exist')
check('test:api' in json.loads(read('frontend/package.json'))['scripts'], 'Frontend API path tests are wired into npm scripts')

for label in passed:
    print(f'PASS: {label}')
for label in failed:
    print(f'FAIL: {label}')
print(f'\n{len(passed)} passed; {len(failed)} failed')
sys.exit(1 if failed else 0)
