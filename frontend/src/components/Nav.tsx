import { setLang, useLang } from "../lib/lang";
import { AnimatePresence, motion } from "framer-motion";
import { Bell, ChevronDown, Search, LayoutDashboard, LogOut, Menu, PenLine, Settings, Shield, UserRound, X, Heart } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { ScrollProgress } from "../motion/primitives";
import { PromoBar } from "./PromoBar";

const LINKS = [
  { to: "/discover", label: "Discover" },
  { to: "/how-it-works", label: "How it works" },
  { to: "/journal", label: "Journal" },
];
const CATS = ["education", "health", "community", "environment", "livelihood", "arts", "technology", "emergency"];

export function useTheme() { return { theme: "light" as const, toggle: () => {} }; }

function LangSwitch() {
  const lang = useLang();
  return (
    <div className="lang-sw" role="group" aria-label="Language">
      <button type="button" className={lang === "en" ? "on" : ""} aria-pressed={lang === "en"} onClick={() => setLang("en")} lang="en">EN</button>
      <button type="button" className={lang === "ne" ? "on" : ""} aria-pressed={lang === "ne"} onClick={() => setLang("ne")} lang="ne">नेपाली</button>
    </div>
  );
}

export function Logo({ dark = false }: { dark?: boolean }) {
  const sfx = dark ? "-white" : "";
  return (
    <Link to="/" className={`logo ${dark ? "on-dark" : ""}`} aria-label="Capital Bridge home">
      <img className="logo-full" src={`/logo-horizontal${sfx}.svg`} alt="Capital Bridge" width={256} height={40} />
      <img className="logo-sym" src={`/symbol${sfx}.svg`} alt="" aria-hidden width={88} height={40} />
    </Link>
  );
}

export function Nav({ path }: { path: string }) {
  const { user, logout, isStaff } = useSession();
    const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const [q, setQ] = useState("");
  const [scrolled, setScrolled] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => { setOpen(false); setMenu(false); }, [path]);
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  useEffect(() => {
    const close = (e: MouseEvent) => { if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenu(false); };
    document.addEventListener("pointerdown", close);
    return () => document.removeEventListener("pointerdown", close);
  }, []);
  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    return () => { document.body.style.overflow = ""; };
  }, [open]);

  const active = (to: string) => path === to || path.startsWith(`${to}/`);
  const initial = (user?.display_name || user?.email || "?").slice(0, 1).toUpperCase();

  return (
    <>
      <PromoBar />
      <header className={`nav ${scrolled ? "scrolled" : ""}`}>
        <ScrollProgress />
        <div className="nav-pill">
          <Logo />
          <nav className="nav-links" aria-label="Primary">
            {LINKS.map((l) => (
              <Link key={l.to} to={l.to} className={active(l.to) ? "on" : ""}>
                {l.label}
                {active(l.to) && <motion.i layoutId="nav-underline" className="nav-underline" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
              </Link>
            ))}
          </nav>
          <form className="nav-search" role="search" onSubmit={(e) => { e.preventDefault(); navigate(`/discover${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`); setOpen(false); }}>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search anything" aria-label="Search projects" />
            <button type="submit" className="nav-search-go" aria-label="Search"><Search size={13} /></button>
          </form>
          <div className="nav-actions">
            <LangSwitch />
            <Link to={user ? "/creator/new" : "/register"} className="btn btn-sm nav-login">Start a project</Link>
            {user ? (
              <div className="account" ref={menuRef}>
                <button className="account-btn" onClick={() => setMenu((v) => !v)} aria-expanded={menu} aria-haspopup="menu">
                  <span className="avatar">{initial}</span>
                  <ChevronDown size={12} style={{ transition: "transform .3s", transform: menu ? "rotate(180deg)" : "none" }} />
                </button>
                <AnimatePresence>
                  {menu && (
                    <motion.div className="account-menu" role="menu" initial={{ opacity: 0, y: -10, scale: 0.96 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -8, scale: 0.97 }} transition={{ duration: 0.2 }}>
                      <div className="account-id"><b>{user.display_name || "Member"}</b><small>{user.email}</small></div>
                      <Link to="/dashboard" role="menuitem"><LayoutDashboard size={14} /> Dashboard</Link>
                      <Link to="/creator" role="menuitem"><PenLine size={14} /> Creator workspace</Link>
                      <Link to="/creator/projects" role="menuitem"><PenLine size={14} /> My projects</Link>
                      <Link to="/backer/notifications" role="menuitem"><Bell size={14} /> Notifications</Link>
                      {isStaff && <Link to="/admin" role="menuitem"><Shield size={14} /> Admin panel</Link>}{isStaff && <Link to="/studio" role="menuitem"><PenLine size={14} /> Content studio</Link>}
                      <Link to="/account" role="menuitem"><Settings size={14} /> Account</Link>
                      <button role="menuitem" onClick={async () => { setMenu(false); await logout(); navigate("/"); }}><LogOut size={14} /> Sign out</button>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            ) : (
              <>
                <Link to="/login" className="btn btn-ghost btn-sm nav-login">Sign in</Link>
                <Link to="/register" className="btn btn-primary btn-sm">Sign up</Link>
              </>
            )}
            <button className="btn btn-sm btn-icon nav-burger" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={16} /></button>
          </div>
        </div>
        <div className="catbar"><div className="catbar-in" aria-label="Categories">
          {[["", "All projects"], ...CATS.map((c) => [c, c])].map(([c, label]) => {
            const on = c ? location.search.includes(`category=${c}`) : path === "/discover" && !location.search.includes("category");
            return (
              <Link key={c || "all"} to={c ? `/discover?category=${c}` : "/discover"} className={on ? "on" : ""}>
                {label}
                {on && <motion.i layoutId="cat-underline" className="cat-underline" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
              </Link>
            );
          })}
        </div></div>
      </header>

      <AnimatePresence>
        {open && (
          <motion.div className="mobile-menu" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.15 }}>
            <div className="mobile-top"><Logo /><button className="btn btn-icon" onClick={() => setOpen(false)} aria-label="Close menu"><X size={18} /></button></div>
            <form className="mobile-search" onSubmit={(e) => { e.preventDefault(); navigate(`/discover${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`); setOpen(false); }}><Search size={16} /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search projects" aria-label="Search projects" /></form>
            <div className="mobile-lang"><LangSwitch /></div>
            <nav>
              {[{ to: "/", label: "Home" }, ...LINKS, { to: user ? "/creator/new" : "/register", label: "Start a project" }, user ? { to: "/dashboard", label: "Dashboard" } : { to: "/login", label: "Sign in" }].map((l, i) => (
                <motion.div key={l.to} initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 + i * 0.05 }}>
                  <Link to={l.to} className="mobile-link"><span className="mono">0{i + 1}</span>{l.label}</Link>
                </motion.div>
              ))}
              {isStaff && <Link to="/admin" className="mobile-link">Admin panel</Link>}
              {user && <button className="mobile-link" onClick={async () => { setOpen(false); await logout(); navigate("/"); }}><span className="mono"><UserRound size={14} /></span>Sign out</button>}
            </nav>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
