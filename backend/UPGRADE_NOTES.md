# Capital Bridge local demo setup

This archive contains the supplied backend with a configurable password-reset frontend route and reset-email expiry text tied to the configured timeout, plus a Server-Timing response header for measuring backend processing time. It is not a production readiness certification. No frontend is included.

## Windows PowerShell

Extract backend into the project root next to frontend. From the project root:

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r backend\\requirements.txt
notepad .env
```

Use Python compatible with the pinned Django version (check installation errors if your Python is older). Create a secret locally with:
```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Paste the generated value into the root .env (do not share or commit it). Example local configuration:
```dotenv
SECRET_KEY=replace-with-generated-value
DJANGO_ENV=development
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
FRONTEND_BASE_URL=http://127.0.0.1:5173
PASSWORD_RESET_FRONTEND_PATH=/#/reset-password
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_HOST_USER=YOUR_GMAIL@gmail.com
EMAIL_HOST_PASSWORD=YOUR_GOOGLE_APP_PASSWORD
DEFAULT_FROM_EMAIL=YOUR_GMAIL@gmail.com
```
Replace placeholders. Google account must support app passwords; enable 2-Step Verification and create an app password at https://myaccount.google.com/apppasswords . Use the app password, not your normal password. Keep .env private. If your frontend uses history routing instead of hash routing, use /reset-password. The frontend must implement that page and read uid and token from the URL (for hash routing, parse the query inside the hash), then POST uid, token, new_password to /api/v1/auth/password/reset/confirm/. Backend alone cannot create the page.

For local SQLite only, ensure DATABASE_URL and DATABASE_MIGRATION_URL are absent from .env and your shell. Do not migrate a shared database without team approval.
```powershell
cd backend
python manage.py check
python manage.py migrate
python manage.py test apps.accounts --settings=config.settings.test
python manage.py test_account_email YOUR_RECEIVING_EMAIL@gmail.com
python manage.py runserver
```
Start frontend separately using its own instructions. Use the same host (127.0.0.1) in browser and configuration. Restart backend after editing .env. For offline demo use EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend and remove EMAIL_HOST; messages print in terminal, not Gmail. SMTP acceptance does not guarantee inbox placement. No live email delivery or frontend integration was verified here.

## Existing functionality
Account registration, verification, login, password reset, campaigns, organizations, finance, payments, community, fulfilment, admin operations and CMS are present in the supplied code. Check tests and actual frontend integration before presenting. Payment processing is not a live-money authorization; use sandbox/demo only. Button responsiveness also requires frontend loading states and request handling; backend changes alone cannot guarantee instant UI.
