import { UploadTray } from "./components/UploadTray";
import { PageSkeleton } from "./components/Skeleton";
import { useSeo } from "./lib/seo";
import { MotionConfig } from "framer-motion";
import { Component, lazy, ReactNode, Suspense, useEffect, useState } from "react";
import { Footer } from "./components/Footer";
import { Nav } from "./components/Nav";
import { CookieBanner } from "./components/CookieBanner";
import { CrashPage, GlobalErrorWatch, OfflineBar } from "./components/ErrorViews";
import { ToastProvider } from "./components/Toast";
import { ConsentProvider } from "./lib/consent";
import { matchRoute, navigate, Route, useRoute } from "./lib/router";
import { applyPrefs, usePrefs } from "./lib/prefs";
import { SessionProvider } from "./lib/session";
import { PageTransition, ScrollProgress, SmoothScroll, useScroller } from "./motion/primitives";

const Home = lazy(() => import("./pages/Home"));
const Discover = lazy(() => import("./pages/Discover"));
const CampaignPage = lazy(() => import("./pages/CampaignPage"));
const How = lazy(() => import("./pages/HowItWorks"));
const Trust = lazy(() => import("./pages/Trust"));
const Journal = lazy(() => import("./pages/Journal"));
const CmsPage = lazy(() => import("./pages/CmsPage"));
const Auth = lazy(() => import("./pages/Auth"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Investor = lazy(() => import("./pages/Investor"));
const CreatorPanel = lazy(() => import("./pages/CreatorPanel"));
const Admin = lazy(() => import("./pages/Admin"));
const Developer = lazy(() => import("./pages/Developer"));
const NotFound = lazy(() => import("./pages/NotFound"));
const Studio = lazy(() => import("./studio/Studio"));

class Boundary extends Component<{ children: ReactNode; resetKey: string }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidCatch(error: Error) { console.error(error); }
  componentDidUpdate(prev: { resetKey: string }) { if (prev.resetKey !== this.props.resetKey && this.state.error) this.setState({ error: null }); }
  render() {
    if (!this.state.error) return this.props.children;
    return <CrashPage error={this.state.error} onReset={() => this.setState({ error: null })} />;
  }
}

function Redirect({ to }: { to: string }) { useEffect(() => { navigate(to); }, [to]); return null; }

function PageView({ route }: { route: Route }) {
  const m = matchRoute(route.path);
  const p1 = m.params.p1, p2 = m.params.p2;
  switch (m.name) {
    case "home": return <Home />;
    case "discover": return <Discover query={route.query} />;
    case "campaign": return <CampaignPage slug={p1} />;
    case "how": return <How />;
    case "trust": return <Trust />;
    case "developer": return <Developer />;
    case "journal": return <Journal />;
    case "article": return <Journal slug={p1} />;
    case "cmspage": return <CmsPage slug={p1} />;
    case "auth": return <Auth mode={p1 as never} query={route.query} />;
    case "account": return <Redirect to={`/dashboard/settings/${p1 === "sessions" ? "devices" : p1 || "profile"}`} />;
    case "backer": return <Redirect to={`/dashboard/${p1 === "contributions" ? "backing" : p1 || "overview"}`} />;
    case "investor": return <Investor tab={p1} sub={p2} />;
    case "dashboard": return <Dashboard tab={p1} sub={p2} />;
    case "admin": return <Admin tab={p1} />;
    case "creator": return <CreatorPanel tab={p1} sub={p2} />;
    case "studio": return <Studio section={p1} id={p2} />;
    default: return <NotFound />;
  }
}


const REVEAL = ".section-head, .page-head, .panel, .jcard, .table-card, .kpis > *, .dash-cols > *, .notice, .p-head, .cat-grid + *, .faq > *";
function useSiteMotion(path: string) {
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (/^\/(admin|dashboard|creator|investor|studio)(\/|$)/.test(path)) return; // workspaces have their own motion
    const io = new IntersectionObserver((entries) => entries.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("rv-in"); io.unobserve(e.target); } }), { rootMargin: "0px 0px 240px 0px", threshold: 0.08 });
    const seen = new WeakSet<Element>();
    const scan = (root: ParentNode = document) => {
      if (root instanceof Element && root.matches(REVEAL)) observe(root);
      root.querySelectorAll?.(REVEAL).forEach(observe);
    };
    const observe = (el: Element) => {
      if (seen.has(el) || el.closest("[style*='opacity']")) return;
      seen.add(el); el.classList.add("rv"); io.observe(el);
    };
    const t = window.setTimeout(() => scan(), 60);
    let scanFrame = 0;
    const mo = new MutationObserver((records) => {
      // Only inspect newly inserted subtrees; avoid rescanning the entire page
      // for every text/style mutation produced by animated components.
      const roots = records.flatMap((record) => Array.from(record.addedNodes)).filter((node): node is Element => node instanceof Element);
      if (!roots.length || scanFrame) return;
      scanFrame = requestAnimationFrame(() => { scanFrame = 0; roots.forEach((root) => scan(root)); });
    }); mo.observe(document.getElementById("main") || document.body, { childList: true, subtree: true });
    let frame = 0;
    const spot = (e: PointerEvent) => {
      const el = (e.target as Element | null)?.closest?.(".spot, .panel, .step-card, .ccard, .jcard, .cat-tile");
      if (!el || frame) return;
      const { clientX, clientY } = e;
      frame = requestAnimationFrame(() => {
        frame = 0; const r = el.getBoundingClientRect();
        (el as HTMLElement).style.setProperty("--mx", `${clientX - r.left}px`); (el as HTMLElement).style.setProperty("--my", `${clientY - r.top}px`);
      });
    };
    window.addEventListener("pointermove", spot, { passive: true });
    return () => { clearTimeout(t); if (scanFrame) cancelAnimationFrame(scanFrame); io.disconnect(); mo.disconnect(); window.removeEventListener("pointermove", spot); };
  }, [path]);
}

function Shell() {
  const route = useRoute();
  const { scrollTo } = useScroller();
  const [shown, setShown] = useState<Route>(route);

  useEffect(() => { setShown(route); if (route.path !== shown.path) scrollTo(0); }, [route.path, route.query.toString()]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const m = matchRoute(shown.path);
    const titles: Record<string, string> = { home: "", discover: "Discover", how: "How it works", trust: "Trust & safety", developer: "Developer", notfound: "Page not found", journal: "Journal", auth: "Account", account: "Account", dashboard: "Dashboard", investor: "Investor panel", admin: "Admin panel", creator: "Creator workspace", studio: "Content studio" };
    const t = titles[m.name];
    document.title = t ? `${t} · Capital Bridge` : "Capital Bridge — Build. Grow. Prosper.";
  }, [shown.path]);

  useSiteMotion(shown.path);
  useSeo(shown.path, undefined, ["campaign", "article"].includes(matchRoute(shown.path).name));
  const name = matchRoute(shown.path).name;
  const studio = name === "studio";
  const bare = studio || name === "auth" || name === "dashboard" || name === "investor" || name === "creator" || name === "admin" || name === "account";
  return (
    <>
      <a href="#main" className="skip" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }}>Skip to content</a>
      <OfflineBar /><GlobalErrorWatch />
      {!bare && <ScrollProgress />}
      {!bare && <Nav path={shown.path} />}
      <div id="main" tabIndex={-1} className="page">
        <Boundary resetKey={shown.path}>
          <Suspense fallback={<PageSkeleton />}>
            <PageTransition pathKey={name === "auth" ? "auth" : name === "dashboard" || name === "investor" || name === "creator" || name === "admin" ? name : shown.path}><PageView route={shown} /></PageTransition>
          </Suspense>
        </Boundary>
      </div>
      {!bare && <Footer />}
      <CookieBanner />
      <UploadTray />
    </>
  );
}

export function App() {
  const prefs = usePrefs();
  useEffect(() => { applyPrefs(); }, []);
  return (
    <SessionProvider>
      <ToastProvider>
        <ConsentProvider><MotionConfig reducedMotion={prefs.reduceMotion ? "always" : "user"}><SmoothScroll><Shell /></SmoothScroll></MotionConfig></ConsentProvider>
      </ToastProvider>
    </SessionProvider>
  );
}
