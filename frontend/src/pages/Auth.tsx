import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, ArrowRight, Check, Eye, EyeOff, Lightbulb, MailCheck, ShieldCheck, Bell, Rocket, Wallet } from "lucide-react";
import { ClipboardEvent, FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import { usePlatformStats } from "../lib/usePlatformStats";
import { nprShort } from "../lib/format";
import { Logo } from "../components/Nav";
import { ApiError, get, post } from "../lib/api";
import { Link, navigate } from "../lib/router";
import { queueWelcome, cancelWelcome } from "../lib/welcome";
import { useSession } from "../lib/session";

type Mode = "login" | "register" | "forgot-password" | "reset-password" | "verify-email";
type Intent = "back" | "post";

const RULES: Array<[string, (p: string) => boolean]> = [
  ["At least 10 characters", (p) => p.length >= 10],
  ["Upper and lower case letters", (p) => /[a-z]/.test(p) && /[A-Z]/.test(p)],
  ["A number", (p) => /\d/.test(p)],
];

function Field({ label, error, children, ...props }: { label: string; error?: string; children?: React.ReactNode } & React.InputHTMLAttributes<HTMLInputElement>) {
  return <label className={`field ${error ? "has-error" : ""}`}><input placeholder=" " {...props} /><span>{label}</span>{children}{error && <small role="alert">{error}</small>}</label>;
}
function Password({ label, value, onChange, autoComplete, error }: { label: string; value: string; onChange: (v: string) => void; autoComplete: string; error?: string }) {
  const [show, setShow] = useState(false);
  return (
    <Field label={label} type={show ? "text" : "password"} value={value} onChange={(e) => onChange(e.target.value)} autoComplete={autoComplete} required error={error}>
      <button type="button" className="pw-toggle" onClick={() => setShow(!show)} aria-label={show ? "Hide password" : "Show password"}>{show ? <EyeOff size={16} /> : <Eye size={16} />}</button>
    </Field>
  );
}

function OtpInput({ value, onChange, disabled }: { value: string; onChange: (v: string) => void; disabled?: boolean }) {
  const refs = useRef<Array<HTMLInputElement | null>>([]);
  const digits = Array.from({ length: 6 }, (_, i) => value[i] || "");
  const set = (next: string, focus: number) => { onChange(next.replace(/\D/g, "").slice(0, 6)); refs.current[Math.min(Math.max(focus, 0), 5)]?.focus(); };
  const onKey = (i: number, e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace" && !digits[i]) { e.preventDefault(); set(value.slice(0, Math.max(i - 1, 0)), i - 1); }
    else if (e.key === "ArrowLeft") refs.current[Math.max(i - 1, 0)]?.focus();
    else if (e.key === "ArrowRight") refs.current[Math.min(i + 1, 5)]?.focus();
  };
  const onPaste = (e: ClipboardEvent<HTMLInputElement>) => { e.preventDefault(); const t = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6); if (t) set(t, t.length >= 6 ? 5 : t.length); };
  return (
    <div className="otp" role="group" aria-label="Six-digit verification code">
      {digits.map((d, i) => (
        <input key={i} ref={(el) => { refs.current[i] = el; }} className={d ? "filled" : ""} inputMode="numeric" autoComplete={i === 0 ? "one-time-code" : "off"} maxLength={1} value={d} disabled={disabled} aria-label={`Digit ${i + 1}`}
          onChange={(e) => { const c = e.target.value.replace(/\D/g, "").slice(-1); if (!c) { set(value.slice(0, i) + value.slice(i + 1), i); return; } set(value.slice(0, i) + c + value.slice(i + 1), i + 1); }}
          onKeyDown={(e) => onKey(i, e)} onPaste={onPaste} onFocus={(e) => e.target.select()} />
      ))}
    </div>
  );
}

const TITLES: Record<Mode, [string, string]> = {
  login: ["Sign in", "Welcome back. Pick up where you left off."],
  register: ["Create your account", "It takes a minute. You can back projects or start your own."],
  "forgot-password": ["Reset your password", "Enter your email and we'll send you a reset link."],
  "reset-password": ["Choose a new password", "Use at least 10 characters."],
  "verify-email": ["Verifying your email", "One moment."],
};

export default function Auth({ mode, query }: { mode: Mode; query: URLSearchParams }) {
  const { login, refresh } = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [intent, setIntent] = useState<Intent>("back");
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [done, setDone] = useState<null | "sent" | "reset">(null);
  const [needsVerify, setNeedsVerify] = useState(false);
  const [step, setStep] = useState<1 | 2>(1);
  const [codeEmail, setCodeEmail] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [cooldown, setCooldown] = useState(0);
  const [resent, setResent] = useState(false);
  type Delivery = { status: "accepted" | "console"; to: string; message: string };
  const [delivery, setDelivery] = useState<Delivery | null>(null);
  type Avail = { available: boolean; code?: string; message?: string };
  const [avail, setAvail] = useState<{ email?: Avail; display_name?: Avail }>({});

  useEffect(() => { setError(""); setFields({}); setDone(null); setNeedsVerify(false); setStep(1); setCode(""); if (mode !== "verify-email") setCodeEmail(null); }, [mode]);
  useEffect(() => { if (mode === "verify-email") { const e = query.get("email"); if (e) { setEmail(e); setCodeEmail(e); } } }, [mode, query]);
  useEffect(() => { if (cooldown <= 0) return; const t = window.setTimeout(() => setCooldown((c) => c - 1), 1000); return () => clearTimeout(t); }, [cooldown]);
  useEffect(() => {
    if (mode !== "register" || step !== 1) return;
    const e = email.trim(), n = name.trim();
    const emailOk = /^\S+@\S+\.\S+$/.test(e);
    if (!emailOk && n.length < 3) { setAvail({}); return; }
    const ctl = new AbortController();
    const t = window.setTimeout(async () => {
      try {
        const q = new URLSearchParams();
        if (emailOk) q.set("email", e);
        if (n.length >= 3) q.set("display_name", n);
        const r = await get<{ email?: Avail; display_name?: Avail }>(`/auth/availability/?${q}`);
        if (!ctl.signal.aborted) setAvail({ email: emailOk ? r.email : undefined, display_name: n.length >= 3 ? r.display_name : undefined });
      } catch { if (!ctl.signal.aborted) setAvail({}); }
    }, 450);
    return () => { ctl.abort(); window.clearTimeout(t); };
  }, [email, name, mode, step]);
  const run = async (fn: () => Promise<void>) => {
    setBusy(true); setError(""); setFields({});
    try { await fn(); }
    catch (e) {
      if (e instanceof ApiError) { const f = { ...e.fields }; for (const k of ["detail", "non_field_errors", "code", "retry_after", "debug"]) delete f[k]; setFields(f); setError(Object.keys(f).length ? (f.email || f.display_name ? e.message : "Please fix the highlighted fields.") : e.message); if (f.email || f.display_name) setStep(1); const c = (e.data as { code?: string } | null)?.code; if ((e.status === 403 && /verif/i.test(e.message)) || c === "email_unverified") setNeedsVerify(true); const ra = (e.data as { retry_after?: number } | null)?.retry_after; if (ra) setCooldown(ra); }
      else setError((e as Error).message);
    } finally { setBusy(false); }
  };
  const passOk = RULES.every(([, ok]) => ok(password));
  const strength = RULES.filter(([, ok]) => ok(password)).length + (password.length >= 14 ? 1 : 0);
  const next = () => {
    setError(""); setFields({});
    if (name.trim().length < 2) { setFields({ display_name: "Enter your name." }); return; }
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) { setFields({ email: "Enter a valid email address." }); return; }
    if (avail.display_name && !avail.display_name.available) { setFields({ display_name: avail.display_name.message || "That name can't be used." }); return; }
    if (avail.email && !avail.email.available) { setFields({ email: avail.email.message || "That email can't be used." }); if (avail.email.code === "email_unverified") setNeedsVerify(true); return; }
    setStep(2);
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (mode === "register" && step === 1) { next(); return; }
    void run(async () => {
      if (mode === "login") { queueWelcome(false); try { await login(email.trim(), password); } catch (err) { cancelWelcome(); throw err; } navigate(query.get("next") || "/dashboard"); }
      else if (mode === "register") {
        if (!passOk) throw new Error("Your password doesn't meet the rules below.");
        if (!agree) throw new Error("Please accept the terms to continue.");
        const r = await post<{ delivery: Delivery }>("/auth/register/", { email: email.trim(), display_name: name.trim(), password });
        try { sessionStorage.setItem("cb:intent", intent); } catch { /* ignore */ }
        setDelivery(r.delivery); setCode(""); setCodeEmail(email.trim()); setCooldown(60);
      }
      else if (mode === "forgot-password") { const r = await post<{ delivery: Delivery; retry_after?: number }>("/auth/password/reset/request/", { email: email.trim() }); setDelivery(r.delivery); setCooldown(r.retry_after ?? 60); setDone("sent"); }
      else if (mode === "reset-password") { await post("/auth/password/reset/confirm/", { uid: query.get("uid"), token: query.get("token"), new_password: password }); setDone("reset"); }
    });
  };
  const resend = () => run(async () => { const r = await post<{ delivery: Delivery; retry_after?: number }>("/auth/resend-verification/", { email: (codeEmail || email).trim() }); setDelivery(r.delivery); setResent(true); setCooldown(r.retry_after ?? 60); setCode(""); });
  const startCode = () => run(async () => { const r = await post<{ delivery: Delivery; retry_after?: number }>("/auth/resend-verification/", { email: email.trim() }); setDelivery(r.delivery); setCodeEmail(email.trim()); setCode(""); setCooldown(r.retry_after ?? 60); setNeedsVerify(false); });
  const verifyCode = (e?: FormEvent) => {
    e?.preventDefault();
    if (code.length !== 6) { setError("Enter the six-digit code from your email."); return; }
    void run(async () => {
      queueWelcome(true);
      try { await post("/auth/verify-email/", { email: (codeEmail || email).trim(), token: code }); } catch (err) { cancelWelcome(); setCode(""); throw err; }
      await refresh();
      let intent: string | null = null;
      try { intent = sessionStorage.getItem("cb:intent"); sessionStorage.removeItem("cb:intent"); } catch { /* ignore */ }
      navigate(query.get("next") || (intent === "post" ? "/dashboard/ideas/new" : "/dashboard"));
    });
  };
  useEffect(() => { if (code.length === 6 && codeEmail !== null && !busy) verifyCode(); }, [code]); // eslint-disable-line react-hooks/exhaustive-deps

  const showTabs = (mode === "login" || mode === "register") && codeEmail === null;
  const codeStage = mode === "verify-email" || codeEmail !== null;
  const stats = usePlatformStats();
  const PANELS: Record<string, { key: string; kicker: string; title: string; points: [typeof Rocket, string, string][] }> = {
    login: { key: "login", kicker: "Welcome back", title: "Pick up right where you left off.", points: [[Rocket, "Your drafts are saved", "Every step of a project is stored as you go."], [ShieldCheck, "Reviewer feedback in one place", "See what to fix before you resubmit."], [Bell, "Backers and updates", "Orders, follows and notifications together."]] },
    register: { key: "register", kicker: "Build · Grow · Prosper", title: "Bring your project to life, with Nepal behind you.", points: [[Rocket, "Plan it step by step", "Goal, story, budget, milestones and rewards in a guided editor."], [ShieldCheck, "Get it reviewed", "A reviewer checks it before it goes public."], [Bell, "Keep backers close", "Post updates and follow every pledge and order."]] },
    recover: { key: "recover", kicker: "Account recovery", title: "Back into your account, safely.", points: [[ShieldCheck, "Links expire after 60 minutes", "And each link works only once."], [Check, "We never email passwords", "You always choose a new one yourself."], [Bell, "Didn't get it?", "Check spam, or request another after 60 seconds."]] },
  };
  const panel = mode === "login" ? PANELS.login : mode === "register" ? PANELS.register : PANELS.recover;
  return (
    <main className="auth">
      <aside className="auth-art auth-art2">
        <img className="aa-img" src="/bg/mountains-1280.webp" srcSet="/bg/mountains-1280.webp 1280w, /bg/mountains-1920.webp 1920w" sizes="50vw" alt="" aria-hidden decoding="async" />
        <div className="aa-veil" aria-hidden />
        <div className="aa-top"><Logo dark /></div>
        <div className="aa-body">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={panel.key} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}>
              <p className="aa-kicker">{panel.kicker}</p>
              <h2>{panel.title}</h2>
              <ul className="aa-list">
                {panel.points.map(([Icon, t, d], i) => {
                  const I = Icon as typeof Rocket;
                  return <motion.li key={t as string} initial={{ opacity: 0, x: -12 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.12 + i * 0.09, duration: 0.4 }}><span><I size={16} /></span><div><b>{t as string}</b><small>{d as string}</small></div></motion.li>;
                })}
              </ul>
            </motion.div>
          </AnimatePresence>
        </div>
        <div className="aa-foot">
          {stats && stats.supporters > 0 ? <div className="aa-stats"><div><b>{stats.projects}</b><small>projects</small></div><div><b>{stats.supporters}</b><small>supporters</small></div><div><b>{nprShort(Number(stats.raised_npr), "en")}</b><small>raised</small></div></div> : null}
          <p><ShieldCheck size={13} /> Every project is reviewed by a person before it goes live.</p>
        </div>
      </aside>
      <section className="auth-card">
        <div className="auth-top"><div className="auth-mobile-logo"><Logo /></div><Link to="/" className="auth-home"><ArrowLeft size={13} /> Back to home</Link></div>
        <div className="auth-box">
          {showTabs && (
            <div className="auth-tabs" role="tablist">
              <Link to="/login" className={mode === "login" ? "on" : ""} role="tab" aria-selected={mode === "login"}>{mode === "login" && <motion.i layoutId="auth-pill" className="auth-pill" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}<span>Sign in</span></Link>
              <Link to="/register" className={mode === "register" ? "on" : ""} role="tab" aria-selected={mode === "register"}>{mode === "register" && <motion.i layoutId="auth-pill" className="auth-pill" transition={{ type: "spring", stiffness: 420, damping: 34 }} />}<span>Create account</span></Link>
            </div>
          )}
          {codeStage ? (
            <form onSubmit={verifyCode} noValidate className="stack">
              <span className="done-icon"><MailCheck size={23} /></span>
              <div><h1 className="h1">Check your email</h1><p className="muted" style={{ marginTop: 4 }}>{codeEmail ? <>Enter the six-digit code for <b>{codeEmail}</b>. It expires in 10 minutes.</> : "Enter your email and the six-digit code we sent you."}</p></div>
              {delivery && <div className={`notice ${delivery.status === "accepted" ? "" : "warn"}`} role="status">{delivery.message}</div>}
              {error && <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="notice err" role="alert">{error}</motion.div>}
              {resent && !error && <div className="notice" role="status">A new code is on its way. The previous one no longer works.</div>}
              {!codeEmail && <Field label="Email address" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required error={fields.email} />}
              <OtpInput value={code} onChange={(v) => { setCode(v); setError(""); }} disabled={busy} />
              <button className="btn btn-primary btn-lg shine" disabled={busy || code.length !== 6}>{busy ? "Verifying…" : "Verify and continue"}{!busy && <ArrowRight size={16} />}</button>
              <div className="auth-row">
                <button type="button" className="link-arrow" disabled={busy || cooldown > 0 || !(codeEmail || email)} onClick={resend}>{cooldown > 0 ? `Resend code in ${cooldown}s` : "Resend code"}</button>
                <button type="button" className="link-arrow" onClick={() => { setCodeEmail(null); setCode(""); setError(""); navigate("/login"); }}>Use a different email</button>
              </div>
            </form>
          ) : done ? (
            <div className="stack">
              <span className="done-icon"><MailCheck size={23} /></span>
              <h1 className="h1">{done === "reset" ? "Password updated" : "Check your email"}</h1>
              <p className="lead">{done === "sent" ? (delivery?.message ?? "A reset link was requested.") : "You can sign in with your new password."}</p>
              {done === "sent" && delivery?.status === "accepted" && <p className="muted small">The link is valid for 60 minutes. If it is not in your inbox after a minute, check spam, then request another.</p>}
              {done === "sent" && delivery?.status === "console" && <div className="notice warn" role="status">Developer note: set up SMTP in <code>.env</code> (see backend/EMAIL_SETUP.md). Until then the link only appears in the backend terminal.</div>}
              <Link to="/login" className="btn btn-primary btn-lg">Go to sign in</Link>
            </div>
          ) : (
            <form onSubmit={submit} noValidate className="stack">
              <AnimatePresence mode="wait" initial={false}><motion.div key={mode + step} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.2 }}><h1 className="h1">{mode === "register" ? (step === 1 ? "Create your account" : "Secure your account") : TITLES[mode][0]}</h1><p className="muted" style={{ marginTop: 4 }}>{mode === "register" ? (step === 1 ? "Back projects or start your own. It takes a minute." : `Almost there${name.trim() ? ", " + name.trim().split(" ")[0] : ""}. Choose a password.`) : TITLES[mode][1]}</p></motion.div></AnimatePresence>
              {mode === "register" && <div className="steps-bar" aria-label={`Step ${step} of 2`}><motion.i animate={{ width: step === 1 ? "50%" : "100%" }} transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }} /><small>Step {step} of 2</small></div>}
              {error && <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="notice err" role="alert">{error}</motion.div>}
              <AnimatePresence mode="wait" initial={false}>
                <motion.div key={mode + step} className="stack tight" initial={{ opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -24 }} transition={{ duration: 0.25 }}>
                  {mode === "register" && step === 1 && (
                    <>
                      <fieldset className="intent">
                        <legend>I'm here to</legend>
                        <button type="button" className={intent === "back" ? "on" : ""} onClick={() => setIntent("back")}><Wallet size={16} /><b>Back projects</b><small>Follow and support</small></button>
                        <button type="button" className={intent === "post" ? "on" : ""} onClick={() => setIntent("post")}><Lightbulb size={16} /><b>Start a project</b><small>Find backers</small></button>
                      </fieldset>
                      <Field label="Full name" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required error={fields.display_name || (avail.display_name && !avail.display_name.available ? avail.display_name.message : undefined)}>{avail.display_name?.available && !fields.display_name && <em className="avail-ok"><Check size={13} /> Available</em>}</Field>
                      <Field label="Email address" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required error={fields.email || (avail.email && !avail.email.available ? avail.email.message : undefined)}>{avail.email?.available && !fields.email && <em className="avail-ok"><Check size={13} /> Available</em>}</Field>
                    </>
                  )}
                  {mode === "register" && step === 2 && (
                    <>
                      <Password label="Password" value={password} onChange={setPassword} autoComplete="new-password" error={fields.password} />
                      <div className="strength" data-s={strength}><i /><i /><i /><i /></div>
                      <ul className="rules">{RULES.map(([t, ok]) => <li key={t} className={ok(password) ? "ok" : ""}><Check size={13} /> {t}</li>)}</ul>
                      <label className="check"><input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} /> <span>I agree to the <Link to="/p/terms" className="link-arrow">terms</Link> and <Link to="/p/privacy" className="link-arrow">privacy policy</Link>.</span></label>
                    </>
                  )}
                  {mode !== "register" && (
                    <>
                      {mode !== "reset-password" && <Field label="Email address" type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required error={fields.email} />}
                      {mode !== "forgot-password" && <Password label={mode === "reset-password" ? "New password" : "Password"} value={password} onChange={setPassword} autoComplete={mode === "login" ? "current-password" : "new-password"} error={fields.password || fields.new_password} />}
                      {mode === "reset-password" && <ul className="rules">{RULES.map(([t, ok]) => <li key={t} className={ok(password) ? "ok" : ""}><Check size={13} /> {t}</li>)}</ul>}
                      {mode === "login" && <div className="auth-row"><span /><Link to="/forgot-password" className="link-arrow">Forgot password?</Link></div>}
                    </>
                  )}
                </motion.div>
              </AnimatePresence>
              <div className="auth-actions">
                {mode === "register" && step === 2 && <button type="button" className="btn btn-lg" onClick={() => setStep(1)}><ArrowLeft size={16} /> Back</button>}
                <button className="btn btn-primary btn-lg grow shine" disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Sign in" : mode === "register" ? (step === 1 ? "Continue" : "Create account") : mode === "forgot-password" ? "Send reset link" : "Update password"}{!busy && <ArrowRight size={16} />}</button>
              </div>
              {needsVerify && <button type="button" className="btn" onClick={startCode} disabled={busy || !email}>Enter verification code</button>}
              {(mode === "forgot-password" || mode === "reset-password") && <Link to="/login" className="link-arrow">← Back to sign in</Link>}
            </form>
          )}
        </div>
      </section>
    </main>
  );
}
