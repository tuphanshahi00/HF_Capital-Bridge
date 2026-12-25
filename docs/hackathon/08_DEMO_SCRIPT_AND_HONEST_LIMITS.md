# Demo script and honest limits

## 1. Before you present (15 minutes)
- [ ] Backend and web running from the production-style build (`npm run serve` in `frontend`), not the dev server.
- [ ] Demo admin and one demo creator account created with fake data (`create_admin`); one project already approved and published; one draft ready.
- [ ] SMTP configured, **or** say clearly that codes print in the backend console in demo mode. Do not pretend an email was sent.
- [ ] Phone or emulator with the Android app installed and the API URL pointing at your machine (`mobile/README.md`).
- [ ] Browser zoom 100 percent, notifications off, a second browser profile for the guest view.
- [ ] A fallback: screenshots or a short screen recording if the network fails.

## 2. Five-minute flow

| Time | Show | Say |
|---|---|---|
| 0:00 | Home page, scroll once | The problem in one sentence; every project is reviewed by a person before it goes live |
| 0:45 | Discover: search and filter, open a project | Plan, budget, milestones, rewards, updates in one place |
| 1:30 | Guest taps Follow, sign-in prompt appears | Guests browse freely, accounts act |
| 2:00 | Register, show availability check, enter the code | Honest delivery messages; no "sent" unless it was |
| 2:30 | Dashboard, guided project editor, readiness bar, submit | Creation happens inside the dashboard, step by step |
| 3:15 | Admin: review queue, approve, audit log | Human review and an audit trail; staff roles and two-person approval |
| 3:45 | Android app: splash, onboarding, browse as guest, follow requires sign-in, notification with sound | Same API as the web app |
| 4:30 | Close: what is built, what is not | Payments are off by design; ledger and refunds are built on a mock provider; next steps |

Rehearse once with the clock. If time is short, cut the Android section to 30 seconds.

## 3. Numbers you may quote

| Claim | Value | Basis |
|---|---|---|
| Automated backend tests | 214, all passing | Last full run in a clean environment |
| Backend apps / URL patterns | 10 / 131 | Counted from the repo |
| Database tables | about 55 | Counted from models |
| Backend code | about 11,400 lines (without tests and migrations) | `wc -l` |
| Web code | about 5,000 lines TypeScript | `wc -l` |
| Mobile code | about 1,600 lines TypeScript | `wc -l` |
| Home first paint | about 0.26 s | Measured locally through the production server |
| Home scroll | steady 60 fps, no dropped frames | Headless Chromium, local; not a real phone |
| Initial web chunk | about 58 KB (19 KB gzipped) | Production build |

Say "in our local tests" every time. Do not round up.

## 4. Claims you must NOT make

| Do not say | Say instead |
|---|---|
| "Users can donate" / "we process payments" | "Payments are intentionally off until provider and legal approval; the ledger and refund flow are built on a mock provider" |
| "The app is on the Play Store" / "fully tested on Android" | "The Android app is built and type-checked; device testing is the next step" |
| "Push notifications work when the app is closed" | "Notifications with sound work while the app is open; closed-app push is implemented but needs Firebase and EAS setup" |
| "It is secure" / "penetration tested" | "It follows a security baseline with controls covered by tests; an independent penetration test is planned before money is enabled" |
| "It is legal / compliant" | "Legal pages are drafts; we will confirm requirements with counsel before launch" |
| "We have X users / raised X rupees" | Nothing, unless it is true. There are no live projects with money |
| "It scales to millions" | "The API is stateless and can scale out; we have not load-tested" |
| "Verified creators" for real people | "The verification workflow exists; the demo data is fake" |
| Any testimonials, partner logos or statistics | Do not show invented ones. Use real feedback or none |
| "Production ready" | "Pre-launch: ready for a closed beta once email, HTTPS and the legal review are done" |

## 5. Handling hard questions
- **"You do not know?"** Say: "We have not measured that. Here is how we would find out." Then give the method.
- **"Why did you not do X?"** Name the trade-off and where it sits on the roadmap.
- **"Is this real data?"** "All demo data is fake."
- **"Did AI write this?"** Answer plainly about the tools used and how output was verified (tests, type checks, builds). See file 07.
- **Money questions** Always return to: off by design, built and tested on a mock, needs provider and legal.
- **If something breaks live** Say what broke in one sentence, switch to the recording, continue. Do not improvise fixes on stage.

## 6. Your 30-second pitch (edit to your voice)
"Capital Bridge is a Kickstarter-style platform for Nepal where every project is reviewed by a person before it goes live. Creators build a plan with budget, milestones and evidence; supporters can follow, discuss and get updates; staff review and moderate with an audit trail. It runs on a Django API shared by a React web app and an Android app. Payments are off by design until provider and legal approval, but the ledger, refunds and payouts are already built and tested. Next: real email and HTTPS, a device-tested app, and a pilot with a few real projects."

## 7. Questions to ask the judges and mentors
1. Which payment providers do you see working best for projects in Nepal?
2. What should a minimum viable verification look like for health and emergency projects?
3. Who could pilot the first five projects?
4. What legal contacts or sandbox programs exist for crowdfunding in Nepal?
