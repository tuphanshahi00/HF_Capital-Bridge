import { motion } from "framer-motion";
import { KeyRound, Laptop, LogOut, UserRound } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { del, get, post } from "../lib/api";
import { relative } from "../lib/format";
import { Link, navigate } from "../lib/router";
import { useSession } from "../lib/session";
import { useLoad } from "../lib/useLoad";
import { useToast } from "../components/Toast";
import { AppShell } from "../components/AppShell";

type SessionRow = { id: string; current?: boolean; user_agent?: string; ip_address?: string; created_at?: string; last_seen_at?: string; expires_at?: string };
export const TABS = [["profile", "Profile"], ["security", "Security"], ["sessions", "Sessions"]] as const;

function Gate({ children }: { children: (user: NonNullable<ReturnType<typeof useSession>["user"]>) => React.ReactNode }) {
  const { user, loading } = useSession();
  useEffect(() => { if (!loading && !user) navigate("/login?next=/account"); }, [loading, user]);
  if (loading || !user) return <main className="app-boot"><span className="spin" /></main>;
  return <>{children(user)}</>;
}

export function SpaceTabs({ base, tabs, current }: { base: string; tabs: readonly (readonly [string, string])[]; current: string }) {
  return (
    <nav className="space-tabs container" aria-label="Sections">
      {tabs.map(([k, label]) => (
        <Link key={k} to={`${base}/${k}`} className={current === k ? "on" : ""}>{label}{current === k && <motion.i layoutId={`st-${base}`} className="tab-ink" />}</Link>
      ))}
    </nav>
  );
}

export default function Account({ tab }: { tab?: string }) {
  const current = tab || "profile";
  const toast = useToast();
  const { updateProfile, refresh } = useSession();
  const [name, setName] = useState("");
  const [cur, setCur] = useState(""); const [next, setNext] = useState("");
  const [err, setErr] = useState("");
  const sessions = useLoad(async () => {
    if (current !== "sessions") return [] as SessionRow[];
    const r = await get<SessionRow[] | { results?: SessionRow[]; sessions?: SessionRow[] }>("/auth/sessions/");
    return Array.isArray(r) ? r : r.results || r.sessions || [];
  }, [current]);

  return (
    <Gate>{(user) => (
      <AppShell area="account" title="Account" nav={[["profile", "Profile", UserRound], ["security", "Security", KeyRound], ["sessions", "Sessions", Laptop]]} current={current} base="/account" subtitle={`${user.email} · ${user.email_verified ? "verified" : "unverified"}`}>
        <section className="acct-body">
          {current === "profile" && (
            <form className="panel stack" onSubmit={async (e: FormEvent) => { e.preventDefault(); try { await updateProfile(name || user.display_name); toast("Profile saved.", "ok"); } catch (x) { toast((x as Error).message, "err"); } }}>
              <label className="field"><input placeholder=" " defaultValue={user.display_name} onChange={(e) => setName(e.target.value)} maxLength={150} /><span>Display name</span></label>
              <button className="btn btn-primary">Save profile</button>
              {!user.email_verified && <div className="notice">Your email isn't verified. <button className="link-arrow" type="button" onClick={async () => { try { await post("/auth/resend-verification/", { email: user.email }); toast("Verification email sent.", "ok"); } catch (x) { toast((x as Error).message, "err"); } }}>Resend link</button></div>}
            </form>
          )}
          {current === "security" && (
            <form className="panel stack" onSubmit={async (e: FormEvent) => { e.preventDefault(); setErr(""); try { await post("/auth/password/change/", { current_password: cur, new_password: next }); setCur(""); setNext(""); toast("Password changed.", "ok"); await refresh(); } catch (x) { setErr((x as Error).message); } }}>
              {err && <div className="notice err">{err}</div>}
              <label className="field"><input type="password" placeholder=" " value={cur} onChange={(e) => setCur(e.target.value)} autoComplete="current-password" /><span>Current password</span></label>
              <label className="field"><input type="password" placeholder=" " value={next} onChange={(e) => setNext(e.target.value)} autoComplete="new-password" /><span>New password</span></label>
              <button className="btn btn-primary" disabled={!cur || !next}>Change password</button>
            </form>
          )}
          {current === "sessions" && (
            <div className="stack">
              {sessions.loading && <div className="skeleton" style={{ height: 120 }} />}
              {sessions.error && <div className="notice err">{sessions.error.message}</div>}
              {(sessions.data || []).map((s) => (
                <div key={s.id} className="panel session-row">
                  <Laptop size={24} />
                  <div><b>{s.user_agent || "Unknown device"}</b>{s.current && <span className="badge ok" style={{ marginLeft: 10 }}>This device</span>}<p className="mono muted">{s.ip_address || ""} {s.last_seen_at ? `· active ${relative(s.last_seen_at)}` : s.created_at ? `· signed in ${relative(s.created_at)}` : ""}</p></div>
                  {!s.current && <button className="btn btn-sm" onClick={async () => { try { await del(`/auth/sessions/${s.id}/`); toast("Session signed out.", "ok"); sessions.reload(); } catch (x) { toast((x as Error).message, "err"); } }}><LogOut size={14} /> Sign out</button>}
                </div>
              ))}
            </div>
          )}
        </section>
      </AppShell>
    )}</Gate>
  );
}
