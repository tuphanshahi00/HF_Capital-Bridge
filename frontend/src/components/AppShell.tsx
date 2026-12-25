import { AnimatePresence, motion } from "framer-motion";
import { Bell, ChevronDown, Compass, ExternalLink, HelpCircle, LogOut, Menu, Plus, Search, Settings, Shield, Wallet, Lightbulb, LayoutDashboard, X, type LucideIcon } from "lucide-react";
import { createContext, ReactNode, useContext, useEffect, useRef, useState } from "react";
import { get } from "../lib/api";
import { navigate, useRoute, Link } from "../lib/router";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";
import { markTourDone, shouldAutoTour } from "../lib/welcome";
import { MEMBER_STEPS, Tour } from "./Tour";
import { useToast } from "./Toast";
import { Avatar } from "./Avatar";

export type ShellNav = Array<[string, string, LucideIcon]>;
const TourCtx = createContext<{ start: () => void }>({ start() {} });
export const useTourControl = () => useContext(TourCtx);

type Props = {
  area: "member" | "creator" | "investor" | "admin" | "account";
  title: string; nav: ShellNav; current: string; base: string; subtitle?: string;
  /** Large heading in the header (defaults to the current section's name). */
  heading?: string; /** Small text on the right of the heading, such as a count. */ meta?: ReactNode;
  actions?: ReactNode; children: ReactNode;
  /** Enables the first-time tour on this page. */
  tour?: boolean; /** Hold the auto-start while the welcome splash is on screen. */ hold?: boolean;
};

const EASE = [0.22, 1, 0.36, 1] as const;

function RailItem({ to, label, Icon, on, id, badge, tour }: { to: string; label: string; Icon: LucideIcon; on: boolean; id: string; badge?: number; tour?: string }) {
  return (
    <Link to={to} aria-label={label} aria-current={on ? "page" : undefined} data-tour={tour} className="group relative grid h-11 w-11 place-items-center rounded-full outline-none transition-colors duration-200 hover:bg-canvas focus-visible:ring-2 focus-visible:ring-forest">
      {on && <motion.span layoutId={id} className="absolute inset-0 rounded-full bg-charcoal" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
      <Icon size={19} strokeWidth={1.9} className={`relative z-10 ${on ? "text-white" : "text-mute group-hover:text-ink"}`} />
      {!!badge && badge > 0 && <span className="absolute right-1.5 top-1.5 z-10 h-2 w-2 rounded-full bg-sage ring-2 ring-white" />}
      <span className="pointer-events-none absolute left-full z-50 ml-3 whitespace-nowrap rounded-lg bg-charcoal px-2.5 py-1 text-xs font-medium text-white opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-focus-visible:opacity-100">{label}</span>
    </Link>
  );
}

export function AppShell({ area, title, nav, current, base, subtitle, heading, meta, actions, children, tour, hold }: Props) {
  const { user, logout, isStaff } = useSession();
  const homePath = area === "admin" ? "/admin" : area === "investor" ? "/investor" : area === "creator" ? "/creator" : "/dashboard";
  const { path } = useRoute();
  const toast = useToast();
  const [drawer, setDrawer] = useState(false);
  const [menu, setMenu] = useState(false);
  const [tourOpen, setTourOpen] = useState(false);
  const [q, setQ] = useState("");
  const menuRef = useRef<HTMLDivElement>(null);
  const verified = !!user?.email_verified;
  const unread = useLoad(async () => (verified ? (await get<{ unread_count: number }>("/community/notifications/")).unread_count : 0), [user?.id, verified]);
  const badge = unread.data ?? 0;
  const label = nav.find(([k]) => k === current)?.[1] || title;
  const top = nav.filter(([k]) => k !== "settings");
  const hasSettings = nav.some(([k]) => k === "settings");
  const settingsTo = hasSettings ? `${base}/settings` : `${homePath}/settings`;

  useEffect(() => { setDrawer(false); setMenu(false); }, [path]);
  useEffect(() => {
    const close = (e: MouseEvent) => { if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenu(false); };
    document.addEventListener("pointerdown", close); return () => document.removeEventListener("pointerdown", close);
  }, []);
  useEffect(() => { document.body.style.overflow = drawer ? "hidden" : ""; return () => { document.body.style.overflow = ""; }; }, [drawer]);

  // first-time tour: only on the member overview, only for new accounts, and only after the welcome splash
  useEffect(() => {
    if (!tour || hold || !user || current !== "overview" || !shouldAutoTour(user)) return;
    const t = window.setTimeout(() => setTourOpen(true), 700);
    return () => clearTimeout(t);
  }, [tour, hold, user, current]);

  const startTour = () => {
    setMenu(false); setDrawer(false);
    if (area !== "member" || current !== "overview") { navigate("/dashboard/overview"); window.setTimeout(() => setTourOpen(true), 900); return; }
    setTourOpen(true);
  };
  const closeTour = (how: "done" | "skipped") => {
    window.scrollTo({ top: 0, behavior: "smooth" });
    setTourOpen(false);
    if (user) markTourDone(user.id, how);
    toast(how === "skipped" ? "Tour skipped. You can replay it any time from your profile menu." : "Tour complete. Replay it any time from your profile menu.", "ok");
  };
  const submitSearch = (e: React.FormEvent) => { e.preventDefault(); navigate(q.trim() ? `/discover?q=${encodeURIComponent(q.trim())}` : "/discover"); };

  return (
    <TourCtx.Provider value={{ start: startTour }}>
      <div className={`cbd app-${area} `}>
        <a href="#app-main" className="skip">Skip to content</a>
        <div className="cbd-window relative flex min-h-screen gap-0 rounded-none border-0 border-line bg-canvas sm:min-h-[calc(100vh-24px)] sm:rounded-2xl sm:border">
          {/* floating rail (desktop) */}
          <aside className="sticky top-3 z-40 ml-3 mt-3 hidden h-[calc(100vh-48px)] w-16 shrink-0 flex-col items-center justify-between self-start rounded-full border border-line bg-white py-3 lg:flex" aria-label="Sections">
            <div className="flex flex-col items-center gap-2">
              <Link to={homePath} aria-label="Capital Bridge" className="mb-2 grid h-11 w-11 place-items-center rounded-full bg-mint"><img src="/symbol.svg" alt="" className="h-6 w-6 object-contain" /></Link>
              <nav className="flex flex-col items-center gap-2" data-tour="nav" aria-label={title}>
                {top.map(([k, text, Icon]) => <RailItem key={k} to={`${base}/${k}`} label={text} Icon={Icon} on={current === k} id={`rail-${area}`} badge={k === "notifications" ? badge : 0} />)}
              </nav>
            </div>
            <div className="flex flex-col items-center gap-2">
              <RailItem to="/discover" label="Browse projects" Icon={Compass} on={false} id="rail-x" tour="discover" />
              <RailItem to={settingsTo} label="Settings" Icon={Settings} on={current === "settings"} id={`rail-${area}`} />
            </div>
          </aside>

          {/* mobile drawer */}
          <AnimatePresence>
            {drawer && (
              <>
                <motion.div className="fixed inset-0 z-[90] bg-charcoal/40 lg:hidden" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => setDrawer(false)} />
                <motion.aside className="fixed inset-y-0 left-0 z-[95] flex w-[272px] max-w-[85vw] flex-col gap-1 rounded-r-3xl border-r border-line bg-white p-4 lg:hidden" aria-label="Sections" initial={{ x: -300 }} animate={{ x: 0 }} exit={{ x: -300 }} transition={{ duration: 0.28, ease: EASE }}>
                  <div className="mb-3 flex items-center justify-between"><Link to={homePath} aria-label="Capital Bridge"><img src="/logo-horizontal.svg" alt="Capital Bridge" height={30} className="h-[30px]" /></Link><button className="grid h-9 w-9 place-items-center rounded-full border border-line" onClick={() => setDrawer(false)} aria-label="Close menu"><X size={16} /></button></div>
                  {top.concat(hasSettings ? nav.filter(([k]) => k === "settings") : []).map(([k, text, Icon]) => {
                    const on = current === k;
                    return (
                      <Link key={k} to={`${base}/${k}`} aria-current={on ? "page" : undefined} className={`relative flex items-center gap-3 rounded-full px-3 py-2.5 text-sm font-semibold ${on ? "text-white" : "text-mute"}`}>
                        {on && <motion.span layoutId={`drawer-${area}`} className="absolute inset-0 rounded-full bg-charcoal" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
                        <Icon size={18} className="relative z-10" /><span className="relative z-10">{text}</span>
                        {k === "notifications" && badge > 0 && <b className="relative z-10 ml-auto rounded-full bg-mint px-2 text-xs text-forest">{badge}</b>}
                      </Link>
                    );
                  })}
                  <div className="mt-2 border-t border-line pt-2">
                    <Link to="/discover" className="flex items-center gap-3 rounded-full px-3 py-2.5 text-sm font-semibold text-mute"><Compass size={18} />Browse projects</Link>
                    <a href="/" target="_blank" rel="noreferrer" className="flex items-center gap-3 rounded-full px-3 py-2.5 text-sm font-semibold text-mute"><ExternalLink size={18} />Visit website</a>
                    {area === "member" && <button className="flex w-full items-center gap-3 rounded-full px-3 py-2.5 text-sm font-semibold text-mute" onClick={startTour}><HelpCircle size={18} />Take the tour</button>}
                  </div>
                </motion.aside>
              </>
            )}
          </AnimatePresence>

          <div className="flex min-w-0 flex-1 flex-col px-4 pb-8 pt-4 sm:px-6 lg:pl-5">
            <header className="mb-5 flex flex-wrap items-center gap-x-4 gap-y-3">
              <button className="grid h-10 w-10 place-items-center rounded-full border border-line bg-white lg:hidden" onClick={() => setDrawer(true)} aria-label="Open menu"><Menu size={18} /></button>
              <div className="min-w-0 flex-1 basis-48">
                <h1 className="m-0 truncate text-2xl font-bold leading-tight tracking-tight text-ink" style={{ fontFamily: "var(--font-display)" }}>{heading ?? label}</h1>
                {subtitle && <p className="m-0 mt-0.5 truncate text-sm text-mute">{subtitle}</p>}
              </div>
              {meta && <span className="order-last text-sm font-semibold tabular-nums text-ink sm:order-none">{meta}</span>}
              <div className="ml-auto flex items-center gap-2.5">
                {actions}
                <form onSubmit={submitSearch} role="search" className="hidden h-11 w-[300px] items-center rounded-full border border-line bg-white pl-4 pr-1 md:flex xl:w-[360px]">
                  <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search anything" aria-label="Search projects" className="h-full min-w-0 flex-1 border-0 bg-transparent text-sm text-ink outline-none placeholder:text-mute" style={{ boxShadow: "none" }} />
                  <button type="submit" aria-label="Search" className="grid h-9 w-9 place-items-center rounded-full bg-charcoal text-white"><Search size={15} /></button>
                </form>
                {(area === "member" || area === "creator") && <Link to="/creator/new" data-tour="start" className="inline-flex h-11 items-center gap-1.5 rounded-full bg-forest px-4 text-sm font-semibold text-white transition-transform duration-200 hover:-translate-y-0.5"><Plus size={15} /><span className="hidden sm:inline">Start a project</span></Link>}
                <Link to={`${homePath}/notifications`} data-tour="bell" aria-label={`Notifications${badge ? `, ${badge} unread` : ""}`} className={`relative h-11 w-11 place-items-center rounded-full border border-line bg-white text-ink ${area === "admin" ? "hidden" : "grid"}`}>
                  <Bell size={17} />{badge > 0 && <span className="absolute right-2.5 top-2.5 h-2 w-2 rounded-full bg-sage ring-2 ring-white" />}
                </Link>
                <div className="relative" ref={menuRef} data-tour="profile">
                  <button className="flex h-11 items-center gap-1 rounded-full border border-line bg-white pl-1 pr-2" onClick={() => setMenu((v) => !v)} aria-expanded={menu} aria-haspopup="menu" aria-label="Account menu"><Avatar user={user} size={34} /><ChevronDown size={12} className="text-mute transition-transform duration-200" style={{ transform: menu ? "rotate(180deg)" : "none" }} /></button>
                  <AnimatePresence>
                    {menu && (
                      <motion.div className="account-menu" role="menu" initial={{ opacity: 0, y: -8, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.16 }}>
                        <div className="account-id"><Avatar user={user} size={32} /><span><b>{user?.display_name || "Member"}</b><small>{user?.email}</small></span></div>
                        <Link to={`${homePath}/settings`} role="menuitem"><Settings size={14} /> Settings</Link>
                        <Link to="/discover" role="menuitem"><Compass size={14} /> Browse projects</Link>
                        {area === "member" && <Link to="/investor" role="menuitem"><Wallet size={14} /> Investor panel</Link>}
                        {(area === "member" || area === "investor") && <Link to="/creator" role="menuitem"><Lightbulb size={14} /> Creator workspace</Link>}
                        {area === "creator" && <Link to="/investor" role="menuitem"><Wallet size={14} /> Investor panel</Link>}
                        {area === "creator" && <Link to="/dashboard" role="menuitem"><LayoutDashboard size={14} /> Personal dashboard</Link>}
                        {isStaff && <Link to="/admin" role="menuitem"><Shield size={14} /> Admin panel</Link>}
                        {area === "member" && <button role="menuitem" onClick={startTour}><HelpCircle size={14} /> Take the tour</button>}
                        <button role="menuitem" onClick={async () => { setMenu(false); await logout(); navigate("/"); }}><LogOut size={14} /> Sign out</button>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>
            </header>
            <main className="app-main min-w-0 flex-1" id="app-main" tabIndex={-1}>
              <AnimatePresence mode="wait" initial={false}>
                <motion.div key={current} className="app-page" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.14, ease: EASE }}>
                  {children}
                </motion.div>
              </AnimatePresence>
            </main>
          </div>
        </div>
      </div>
      {tour && <Tour steps={MEMBER_STEPS} open={tourOpen} onClose={closeTour} onNavigate={navigate} />}
    </TourCtx.Provider>
  );
}
