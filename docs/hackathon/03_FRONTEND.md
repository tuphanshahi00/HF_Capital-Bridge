# Frontend questions

## Stack and structure

**Q: What is the web stack?**
Say: React 18, Vite 6, TypeScript in strict mode, framer-motion for animation, Tailwind 3 scoped under a dashboard class (the public site uses hand-written CSS tokens), Recharts for dashboard charts (lazy-loaded), lucide icons.

**Q: Why a SPA and not Next.js?**
Say: The app is mostly behind login (dashboard, editor, admin) where server rendering does not help. For public pages we prerender per-route HTML shells at build time with title, description, canonical, Open Graph and JSON-LD, so search engines and link previews work, and we can host on any static host (ADR-014). If public content grows we can move those pages to SSR.

**Q: How is routing done?**
Say: A small custom router on the History API (path URLs such as `/discover`, `/dashboard/ideas`), with legacy `/#/` links redirected. Routes load lazily.

**Q: How do you manage state and API calls?**
Say: A session context for the signed-in user, a small `useLoad` hook with stale-while-revalidate (reloading keeps old data visible), and an API client that caches the CSRF token, retries once on a CSRF error, and retries GET once on gateway errors.

## Performance

**Q: How fast is it?**
Say: In local tests through the production Node server, home first paint was about 0.26 s and a headless scroll of the whole home page ran at a steady 60 fps with no dropped frames (*measured, local, headless*). Real-phone testing is still to do.

**Q: What did you do about scroll lag?**
Say: The parallax backgrounds used to be moved with JavaScript every frame. We moved them to CSS scroll-driven animations that run on the compositor, prefetch and decode background images about two screens ahead so decoding never blocks scrolling, reveal content 240 px before it enters view, and compressed the heaviest image.

**Q: Bundle size?**
Say: The initial app chunk is about 58 KB (about 19 KB gzipped). Charts (about 160 KB gzipped) load only on dashboard screens. Animation library about 46 KB gzipped. Pages are split per route.

**Q: Caching and delivery?**
Say: Precompressed Brotli and gzip assets, immutable caching on hashed files, responsive WebP images with srcset.

## UX and design

**Q: How did you design the interface?**
Say: One token-based theme (olive and forest greens, mint and amber accents, near-black ink) from the logo, a quiet hero with a real photo, scroll-linked motion, and a separate calm dashboard with no website nav or footer. Brand logos are used as supplied, not recolored.

**Q: Is there onboarding?**
Say: Yes: a first-time tour in the dashboard with a skip option, a welcome animation after sign-in, and an honest empty state when there are no projects.

**Q: How does project creation work?**
Say: From the dashboard, never from the public site. A guided editor with steps (basics, story, rewards, plan, media, evidence, updates, submit), a readiness progress bar, per-step save, and Back/Next navigation.

## Accessibility and quality

**Q: Is it accessible?**
Say: We ran automated axe-core checks on the main pages and fixed contrast and labelling issues; there are keyboard-reachable controls and reduced-motion handling. Automated checks catch only part of the problems; no screen-reader test with real users has been done.

**Q: Responsive?**
Say: Checked at 390, 768 and 1440 px for horizontal overflow on the main pages.

**Q: Internationalization?**
Say: An English and Nepali switch exists in the navigation, with Devanagari fonts loaded. Not all screens are translated yet.

## SEO

**Q: How do you handle SEO?**
Say: Per-route titles, descriptions, keywords, canonical URLs, Open Graph and Twitter tags, JSON-LD, a generated sitemap and robots.txt, `noindex` on private pages. A real domain must be set at build time (`SITE_URL`); we cannot promise Google rankings.

## Honest limits
- No end-to-end browser tests in the repo yet (checks were run manually with Playwright and axe).
- Performance numbers are from a developer machine.
- Some screens are not translated to Nepali.
