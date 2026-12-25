import { motion } from "framer-motion";
import { Camera, Check, Globe, KeyRound, Laptop, LogOut, MapPin, Palette, Trash2, UserRound, ShieldAlert, Sparkles, Upload } from "lucide-react";
import { FormEvent, ReactNode, useRef, useState } from "react";
import { del, get, post } from "../lib/api";
import { relative } from "../lib/format";
import { usePrefs, setPref } from "../lib/prefs";
import { Link, navigate } from "../lib/router";
import { useSession, type User } from "../lib/session";
import { useLoad } from "../lib/useLoad";
import { Avatar } from "./Avatar";
import { AvatarCropper } from "./AvatarCropper";
import { useTourControl } from "./AppShell";
import { useToast } from "./Toast";

const TABS = [["profile", "Profile", UserRound], ["security", "Security", KeyRound], ["devices", "Devices", Laptop], ["preferences", "Preferences", Palette], ["account", "Account", ShieldAlert]] as const;
type SessionRow = { id: string; current?: boolean; user_agent?: string; ip_address?: string; last_seen_at?: string; created_at?: string };

const strength = (u: User) => {
  const parts = [!!u.display_name, !!u.avatar_url, !!u.bio, !!u.location, !!u.website, u.email_verified];
  return Math.round((parts.filter(Boolean).length / parts.length) * 100);
};

function Card({ title, text, children }: { title: string; text?: string; children: ReactNode }) {
  return <section className="set-card"><header><h3>{title}</h3>{text && <p>{text}</p>}</header>{children}</section>;
}
function Switch({ on, onChange, label, hint }: { on: boolean; onChange: (v: boolean) => void; label: string; hint: string }) {
  return (
    <div className="set-row">
      <div><b>{label}</b><p>{hint}</p></div>
      <button role="switch" aria-checked={on} aria-label={label} className={`switch ${on ? "on" : ""}`} onClick={() => onChange(!on)}><i /></button>
    </div>
  );
}

function ProfileTab({ user }: { user: User }) {
  const { updateProfile, uploadAvatar, removeAvatar } = useSession();
  const toast = useToast();
  const pick = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [drag, setDrag] = useState(false);
  const [f, setF] = useState({ display_name: user.display_name || "", bio: user.bio || "", location: user.location || "", website: user.website || "" });
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<Record<string, string>>({});
  const dirty = (Object.keys(f) as (keyof typeof f)[]).some((k) => f[k] !== (user[k] || ""));
  const pct = strength(user);

  const choose = (list: FileList | null) => {
    const file = list?.[0]; if (!file) return;
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) { toast("Choose a JPG, PNG or WebP image.", "err"); return; }
    if (file.size > 12 * 1024 * 1024) { toast("That image is very large. Choose one under 12 MB.", "err"); return; }
    setFile(file);
  };
  const save = async (e: FormEvent) => {
    e.preventDefault(); setSaving(true); setErr({});
    try { await updateProfile({ ...f, display_name: f.display_name.trim() }); toast("Profile saved.", "ok"); }
    catch (x) { const fields = (x as { fields?: Record<string, string> }).fields || {}; setErr(fields); toast(Object.keys(fields).length ? "Please fix the highlighted fields." : (x as Error).message, "err"); }
    finally { setSaving(false); }
  };

  return (
    <>
      <Card title="Profile photo" text="Shown in the dashboard and next to your comments and projects.">
        <div className={`photo ${drag ? "drag" : ""}`} onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={(e) => { e.preventDefault(); setDrag(false); choose(e.dataTransfer.files); }}>
          <button className="photo-av" onClick={() => pick.current?.click()} aria-label="Change profile photo">
            <Avatar user={user} size={98} /><span className="photo-cam"><Camera size={19} /></span>
          </button>
          <div className="photo-copy">
            <b>{user.avatar_url ? "Looking good." : "Add a photo"}</b>
            <p>JPG, PNG or WebP. Drag an image here or choose one. You can crop it next.</p>
            <div className="photo-btns">
              <button className="btn btn-primary btn-sm" onClick={() => pick.current?.click()}><Upload size={13} /> {user.avatar_url ? "Change photo" : "Upload photo"}</button>
              {user.avatar_url && <button className="btn btn-sm" onClick={async () => { try { await removeAvatar(); toast("Photo removed.", "ok"); } catch (x) { toast((x as Error).message, "err"); } }}><Trash2 size={13} /> Remove</button>}
            </div>
          </div>
          <input ref={pick} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={(e) => { choose(e.target.files); e.target.value = ""; }} />
        </div>
      </Card>

      <AvatarCropper file={file} busy={busy} onCancel={() => !busy && setFile(null)}
        onSave={async (cropped) => { setBusy(true); try { await uploadAvatar(cropped); setFile(null); toast("Profile photo updated.", "ok"); } catch (x) { toast((x as Error).message, "err"); } finally { setBusy(false); } }} />

      <Card title="About you" text="Tell backers who you are. Your email stays private.">
        <form className="stack" onSubmit={save}>
          <label className={`field ${err.display_name ? "bad" : ""}`}><input placeholder=" " value={f.display_name} maxLength={150} onChange={(e) => setF({ ...f, display_name: e.target.value })} /><span>Display name</span>{err.display_name && <small className="ferr">{err.display_name}</small>}</label>
          <label className={`field ta ${f.bio ? "filled" : ""} ${err.bio ? "bad" : ""}`}><textarea placeholder=" " rows={3} value={f.bio} maxLength={300} onChange={(e) => setF({ ...f, bio: e.target.value })} /><span>Short bio</span><em className="count">{f.bio.length}/300</em></label>
          <div className="set-two">
            <label className={`field ${err.location ? "bad" : ""}`}><input placeholder=" " value={f.location} maxLength={80} onChange={(e) => setF({ ...f, location: e.target.value })} /><span>Location</span><MapPin size={14} className="field-ic" /></label>
            <label className={`field ${err.website ? "bad" : ""}`}><input placeholder=" " inputMode="url" value={f.website} maxLength={200} onChange={(e) => setF({ ...f, website: e.target.value })} /><span>Website</span><Globe size={14} className="field-ic" />{err.website && <small className="ferr">{err.website}</small>}</label>
          </div>
          <div className="set-actions"><button className="btn btn-primary" disabled={!dirty || saving || !f.display_name.trim()}>{saving ? "Saving…" : "Save changes"}</button>{!dirty && <span className="muted"><Check size={12} /> All changes saved</span>}</div>
        </form>
      </Card>

      <aside className="set-side">
        <div className="set-preview">
          <Avatar user={{ ...user, display_name: f.display_name }} size={63} />
          <b>{f.display_name || "Your name"}</b>
          <small>{f.location || "Add your location"}</small>
          <p>{f.bio || "Your short bio appears here."}</p>
        </div>
        <div className="set-strength">
          <div><b>Profile strength</b><span>{pct}%</span></div>
          <div className="meter"><motion.i initial={false} animate={{ width: `${pct}%` }} transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }} /></div>
          <small>{pct === 100 ? "Complete. Backers trust profiles with a photo and a bio." : "Add a photo, bio, location and website to complete your profile."}</small>
        </div>
      </aside>
    </>
  );
}

function SecurityTab() {
  const toast = useToast();
  const [cur, setCur] = useState(""); const [next, setNext] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  return (
    <Card title="Change password" text="Use a long, unique password. You will stay signed in on this device.">
      <form className="stack" onSubmit={async (e) => { e.preventDefault(); setErr(""); setBusy(true); try { await post("/auth/password/change/", { current_password: cur, new_password: next }); setCur(""); setNext(""); toast("Password changed.", "ok"); } catch (x) { setErr((x as Error).message); } finally { setBusy(false); } }}>
        {err && <div className="notice err">{err}</div>}
        <label className="field"><input type="password" placeholder=" " value={cur} onChange={(e) => setCur(e.target.value)} autoComplete="current-password" /><span>Current password</span></label>
        <label className="field"><input type="password" placeholder=" " value={next} onChange={(e) => setNext(e.target.value)} autoComplete="new-password" /><span>New password</span></label>
        <div className="set-actions"><button className="btn btn-primary" disabled={!cur || !next || busy}>{busy ? "Updating…" : "Update password"}</button></div>
      </form>
    </Card>
  );
}

function DevicesTab() {
  const toast = useToast();
  const sessions = useLoad(async () => {
    const r = await get<SessionRow[] | { results?: SessionRow[]; sessions?: SessionRow[] }>("/auth/sessions/");
    return Array.isArray(r) ? r : r.results || r.sessions || [];
  }, []);
  return (
    <Card title="Where you're signed in" text="Sign out any device you don't recognise.">
      {sessions.loading && <div className="skeleton" style={{ height: 96 }} />}
      {sessions.error && <div className="notice err">{sessions.error.message}</div>}
      <div className="stack">
        {(sessions.data || []).map((s) => (
          <div key={s.id} className="set-device">
            <Laptop size={19} />
            <div><b>{s.user_agent || "Unknown device"}</b>{s.current && <span className="badge ok" style={{ marginLeft: 10 }}>This device</span>}<p className="mono muted">{s.ip_address || ""}{s.last_seen_at ? ` · active ${relative(s.last_seen_at)}` : ""}</p></div>
            {!s.current && <button className="btn btn-sm" onClick={async () => { try { await del(`/auth/sessions/${s.id}/`); toast("Device signed out.", "ok"); sessions.reload(); } catch (x) { toast((x as Error).message, "err"); } }}><LogOut size={12} /> Sign out</button>}
          </div>
        ))}
      </div>
    </Card>
  );
}

function PreferencesTab() {
  const prefs = usePrefs();
  const tour = useTourControl();
  return (
    <>
      <Card title="Appearance and motion" text="Saved on this device only.">
        <Switch on={!prefs.reduceMotion} onChange={(v) => setPref("reduceMotion", !v)} label="Animations" hint="Page transitions, counters and background motion. Turn off for a calmer interface." />
        <Switch on={prefs.welcomeAnimation} onChange={(v) => setPref("welcomeAnimation", v)} label="Welcome animation" hint="Play the short welcome screen after you sign in." />
      </Card>
      <Card title="Help" text="Walk through the dashboard again whenever you like.">
        <div className="set-actions"><button className="btn" onClick={tour.start}><Sparkles size={13} /> Replay the product tour</button></div>
      </Card>
    </>
  );
}

function AccountTab({ user }: { user: User }) {
  const { logout } = useSession();
  const toast = useToast();
  const [open, setOpen] = useState(false); const [pw, setPw] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  return (
    <>
      <Card title="Account details">
        <dl className="set-dl">
          <div><dt>Email</dt><dd>{user.email} <span className={`badge ${user.email_verified ? "ok" : ""}`}>{user.email_verified ? "Verified" : "Not verified"}</span></dd></div>
          <div><dt>Member since</dt><dd>{user.date_joined ? new Date(user.date_joined).toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" }) : "—"}</dd></div>
        </dl>
        {!user.email_verified && <div className="notice">Your email isn't verified. <button className="link-arrow" type="button" onClick={async () => { try { await post("/auth/resend-verification/", { email: user.email }); toast("Verification code sent.", "ok"); navigate(`/verify-email?email=${encodeURIComponent(user.email)}`); } catch (x) { toast((x as Error).message, "err"); } }}>Send a new code</button></div>}
      </Card>
      <Card title="Sign out" text="End your session on this device.">
        <div className="set-actions"><button className="btn" onClick={async () => { await logout(); navigate("/"); }}><LogOut size={13} /> Sign out</button></div>
      </Card>
      <Card title="Deactivate account" text="Your account is closed and you are signed out. Your projects and orders are kept for the platform's records.">
        {!open ? <div className="set-actions"><button className="btn btn-danger" onClick={() => setOpen(true)}><Trash2 size={13} /> Deactivate my account</button></div> : (
          <form className="stack" onSubmit={async (e) => { e.preventDefault(); setErr(""); setBusy(true); try { await post("/auth/deactivate/", { current_password: pw }); await logout(); navigate("/"); } catch (x) { setErr((x as Error).message); setBusy(false); } }}>
            {err && <div className="notice err">{err}</div>}
            <label className="field"><input type="password" placeholder=" " value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="current-password" autoFocus /><span>Confirm with your password</span></label>
            <div className="set-actions"><button className="btn btn-danger" disabled={!pw || busy}>{busy ? "Working…" : "Yes, deactivate"}</button><button type="button" className="btn" onClick={() => { setOpen(false); setPw(""); setErr(""); }}>Keep my account</button></div>
          </form>
        )}
      </Card>
    </>
  );
}

export function Settings({ sub, basePath = "/dashboard/settings" }: { sub?: string; basePath?: string }) {
  const { user } = useSession();
  const current = TABS.some(([k]) => k === sub) ? (sub as string) : "profile";
  if (!user) return null;
  return (
    <div className="settings">
      <nav className="set-tabs" aria-label="Settings sections">
        {TABS.map(([k, label, Icon]) => (
          <Link key={k} to={`${basePath}/${k}`} className={current === k ? "on" : ""} aria-current={current === k ? "page" : undefined}>
            {current === k && <motion.i layoutId="set-pill" className="set-pill" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}
            <Icon size={14} /><span>{label}</span>
          </Link>
        ))}
      </nav>
      <motion.div key={current} className={`set-body ${current === "profile" ? "with-side" : ""}`} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}>
        {current === "profile" && <ProfileTab user={user} />}
        {current === "security" && <SecurityTab />}
        {current === "devices" && <DevicesTab />}
        {current === "preferences" && <PreferencesTab />}
        {current === "account" && <AccountTab user={user} />}
      </motion.div>
    </div>
  );
}
