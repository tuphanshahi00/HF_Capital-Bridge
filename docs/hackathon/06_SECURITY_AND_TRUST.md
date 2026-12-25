# Security and trust questions

**Q: What are the main threats and how do you handle them?**
| Threat | Control in the code |
|---|---|
| Credential stuffing, brute force | Login throttle, Argon2, 12-character minimum, session list and revoke |
| Fake accounts | Email verification with expiry and lockout, disposable-domain block, register throttle, reserved names |
| CSRF | Django CSRF on all unsafe requests, `SameSite=Lax`, `Secure` cookies in production |
| XSS | React escapes output; no raw HTML rendering of user text; security headers (nosniff, same-origin referrer) |
| IDOR / broken access control | Permission classes per endpoint, creator/team/staff checks, tests that unauthorized users are refused |
| File upload abuse | Type and size validation, files stored outside public paths for evidence, served only through authorized endpoints |
| Insider risk | Staff roles, maker-checker on refunds, payouts and role changes, audit log |
| Double charge or lost money | Idempotency keys, immutable ledger, event de-duplication, reconciliation |
| PII exposure | Encrypted shipping addresses and survey answers, private evidence, minimal data, consent banner |
| Database mistakes | Gated migration scripts, backup confirmation variable, separate migration URL |
| Spam and harassment | Comment reporting, moderation queue, comment/poll/follow throttles |

**Q: How do you protect secrets?**
Say: Everything is read from environment variables; `.env` is git-ignored; the backend refuses to start without a real `SECRET_KEY`; production requires an SMTP email backend. Rotate anything exposed (`SECURITY.md`).

**Q: Have you had a penetration test?**
Say: **No.** We track penetration-test assessments and security-control evidence in the admin area and treat an independent test as a requirement before live payments (gate G3). Do not claim the platform is "secure" or "certified"; say it follows a baseline and has controls tested by unit tests.

**Q: What security tests exist?**
Say: Among the 214 backend tests are checks for authentication rules, rate-limit scopes, permission denials, verification lockout, password reset, private file access and ledger immutability. No automated vulnerability scanner or dependency audit is wired into CI yet.

**Q: How do you handle privacy?**
Say: Collect only what each feature needs, keep private files private, encrypt sensitive fields, show a consent banner, let users deactivate accounts. Legal documents are drafts and retention periods are not fixed yet.

**Q: What happens if an account is compromised?**
Say: The user can see and end other sessions and change the password; staff can suspend an account from the admin panel, and the action is audited.

**Q: How do you ensure reviewers do not abuse power?**
Say: Role separation, second approval for sensitive actions, immutable audit events, and review history on every project.

**Q: How do you handle a data breach?**
Say: Incident steps are in `docs/DEPLOYMENT.md` (contain, communicate honestly, fix, post-incident review). Legal notification duties must be confirmed with counsel.

**Q: What is not secure yet?**
Say: Be candid:
- No independent penetration test.
- Local-disk media; no virus scanning of uploads.
- No error tracking or alerting yet.
- Mobile dev config allows cleartext HTTP; release must be HTTPS only.
- Display-name uniqueness has no database constraint.
- Backups and restores have not been drilled.
