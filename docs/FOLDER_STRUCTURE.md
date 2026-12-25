# Folder structure

```text
capital-bridge/
├── README.md                  Start here: what it is, how to run it
├── CONTRIBUTING.md            Branching, commits, review, definition of done
├── CHANGELOG.md               Release notes
├── SECURITY.md                How to report a vulnerability, secret handling
├── .env.example               Every environment variable, with safe defaults
├── start.cmd                  Windows double-click launcher
├── .github/
│   ├── workflows/ci.yml       Backend tests, web build, mobile typecheck
│   └── pull_request_template.md
├── docs/                      Product and engineering documents (index in docs/README.md)
│   └── brand/                 Logo pack and visual guidelines
├── scripts/                   Windows setup, start and migration scripts, script tests
├── backend/                   Django API
│   ├── manage.py
│   ├── requirements.txt
│   ├── Dockerfile             gunicorn image
│   ├── EMAIL_SETUP.md         SMTP and Gmail App Password setup
│   ├── config/                settings (base, development, production, test), urls, wsgi, error handler
│   ├── apps/
│   │   ├── core/              health checks, doctor command
│   │   ├── accounts/          users, auth views, emails, tokens, create_admin
│   │   ├── organizations/
│   │   ├── campaigns/         projects, review workflow, updates
│   │   ├── finance/           ledger, refunds, payouts, reconciliation
│   │   ├── payments/          quotes, attempts, provider events
│   │   ├── fulfilment/        reward orders and surveys
│   │   ├── community/         follows, comments, polls, notifications, push
│   │   ├── adminops/          staff tools, audit, support, security evidence
│   │   └── cms/               pages and articles
│   └── private-media/         uploaded files (git-ignored content)
├── frontend/                  React web app
│   ├── index.html, vite.config.ts, tailwind.config.js, vercel.json
│   ├── public/                static assets (logos, /bg images, robots)
│   ├── scripts/               postbuild.mjs (SEO shells, sitemap), serve.mjs (production server)
│   └── src/
│       ├── main.tsx, App.tsx  entry and route switch
│       ├── pages/             one file per top-level page
│       ├── components/        shared UI; components/dash/ holds dashboard parts
│       ├── studio/            CMS studio
│       ├── motion/            animation primitives, parallax
│       ├── lib/               api client, router, session, seo, formatting
│       ├── config/            site and developer settings
│       ├── content/           legal text
│       ├── styles/            CSS layers (theme, dash, parallax load last)
│       └── seo-routes.json    per-route SEO data
└── mobile/                    Android app (Expo, React Native)
    ├── App.tsx, index.ts, app.json, eas.json
    ├── assets/                icons, onboarding images
    ├── src/
    │   ├── screens/           Splash, Onboarding, Welcome, Home, Discover, Campaign, Auth, Profile, ...
    │   ├── components/        shared UI, offline banner, comments
    │   ├── api.ts, session.tsx, push.tsx, toast.tsx, storage.ts, theme.ts
    └── tests/                 unit tests (node test runner)
```

## Rules
- A new backend feature is a Django app only if it has its own models and rules. Otherwise extend an existing app.
- Each backend app keeps: `models.py`, `serializers.py`, `views.py`, `urls.py`, `tests.py`, `migrations/`.
- Business rules live in services or model methods, not in views.
- Frontend pages stay thin; shared logic goes to `lib/`, shared UI to `components/`.
- Never commit `.env`, `*.sqlite3`, `node_modules/`, `dist/`, `.venv/` or uploaded files.
- Documents that describe the system live in `docs/`; setup notes for one component live next to it.
