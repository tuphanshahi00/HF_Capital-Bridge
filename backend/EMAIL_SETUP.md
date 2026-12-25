# Email setup for Capital Bridge

The Django API sends account verification codes, password-reset links, and organization invitations through the email backend configured in the repository-root `.env` file (the same folder that contains `backend/` and `frontend/`).

## Important: local console mode does not send inbox email

The default local-development configuration is intentionally:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST=
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
```

In this mode, Django prints the full email in the **backend PowerShell window**. No email is delivered to Gmail or any other inbox. After registration, find the message titled `<code> is your Capital Bridge verification code` in that backend window and use its six-digit code. A password-reset message is printed there too.

This is expected local behavior, not a live email service.

## Enable real email delivery with Gmail

1. Sign in to the Gmail account that will send Capital Bridge emails.
2. Enable Google 2-Step Verification.
3. Create an App Password at <https://myaccount.google.com/apppasswords>.
4. Open the repository-root `.env` file. Do not edit `backend/.env`.
5. Set the following values, replacing the example address and app password:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=15
EMAIL_HOST_USER=youraddress@gmail.com
EMAIL_HOST_PASSWORD=your-16-character-google-app-password
DEFAULT_FROM_EMAIL=Capital Bridge <youraddress@gmail.com>
FRONTEND_BASE_URL=http://127.0.0.1:5173
```

Use the Google App Password, not your normal Gmail password. Keep `.env` private; never upload it, commit it, or paste the App Password into a chat. `EMAIL_HOST_USER` and the address in `DEFAULT_FROM_EMAIL` should be the same Gmail account.

`EMAIL_USE_TLS` and `EMAIL_USE_SSL` must not both be enabled.

## Test email delivery before registering

Stop and restart the backend after changing `.env`, then open a second PowerShell window in the repository root and run:

```powershell
.\.venv\Scripts\python.exe backend\manage.py test_account_email your-own-email@example.com
```

- With the console backend, the diagnostic email prints in the terminal and does not reach an inbox.
- With SMTP, the command attempts to send a real message and reports connection/authentication errors without displaying the SMTP password.
- A successful SMTP handoff means the provider accepted the message; also check Inbox and Spam.

## Account email behavior

- Registration creates an unverified account and sends a six-digit code.
- Verification codes expire after 10 minutes and can only be used once.
- Resend verification issues a fresh code and invalidates the previous unused code.
- Password-reset links expire after one hour and are invalidated after a successful password change.
- Account email delivery errors are logged in the backend terminal. One-time tokens and message bodies are not written to application logs by the account-email helper.

For production, use a verified sending domain/provider, HTTPS frontend URL, secure environment secrets, and monitored email delivery. A local Gmail App Password is suitable for development/demo testing, not a substitute for production email operations.

## What the sign-up screen tells people

Registration reports what really happened. With the SMTP backend the screen says the mail server accepted the message for the masked address (it cannot prove inbox placement). With the console backend it says plainly that nothing was delivered and the code is in the backend console. If the mail server refuses or is unreachable, registration fails with a clear message and the new account is rolled back so the person can retry. A failed resend keeps the previous code valid.

## Why reset/verification emails do not reach Gmail

If `.env` has `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`, mail is only printed in the
backend terminal. To send real mail through Gmail:

1. Google account -> Security -> turn on 2-Step Verification, then create an **App Password**.
2. In `.env` set:
   ```
   EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_USE_TLS=True
   EMAIL_HOST_USER=you@gmail.com
   EMAIL_HOST_PASSWORD=<16-char app password>
   DEFAULT_FROM_EMAIL=Capital Bridge <you@gmail.com>
   FRONTEND_BASE_URL=http://127.0.0.1:5173   # use your public URL when deployed
   ```
3. Restart the backend, then run `python manage.py test_account_email you@gmail.com`.
4. `python manage.py doctor` reports the email mode, pending migrations and admin count.

## Commands
- Migrate: `python manage.py migrate`
- Create admin: `python manage.py create_admin --email you@example.com --name "Admin"` (prompts for password)
