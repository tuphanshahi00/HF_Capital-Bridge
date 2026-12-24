import { motion } from "framer-motion";
import { AlertTriangle, Check, Copy, Home, Lock, RefreshCw, WifiOff } from "lucide-react";
import { useEffect, useState } from "react";
import { friendlyError, isChunkError } from "../lib/errors";
import { Link } from "../lib/router";
import { useToast } from "./Toast";

/** Small inline error with optional Retry, for a section that failed to load. */
export function ErrorState({ error, onRetry, compact }: { error: unknown; onRetry?: () => void; compact?: boolean }) {
  const f = friendlyError(error);
  return (
    <div className={`es ${compact ? "compact" : ""}`} role="alert">
      <span className="es-ic"><AlertTriangle size={compact ? 18 : 24} /></span>
      <div><b>{f.title}</b><p>{f.message}</p></div>
      {onRetry && f.retry && <button className="btn btn-sm" onClick={onRetry}><RefreshCw size={12} /> Try again</button>}
    </div>
  );
}

/** Full-page error shown by the error boundary. Raw error text is shown only in development. */
export function CrashPage({ error, onReset }: { error: Error; onReset: () => void }) {
  const stale = isChunkError(error);
  const [copied, setCopied] = useState(false);
  const ref = `${Date.now().toString(36).toUpperCase()}`;
  const details = `Capital Bridge error ${ref}\n${location.href}\n${new Date().toISOString()}\n${navigator.userAgent}\n\n${error.name}: ${error.message}`;
  const copy = async () => { try { await navigator.clipboard.writeText(details); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { /* ignore */ } };
  return (
    <main className="container center-page crash">
      <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}>
        <span className="crash-ic"><AlertTriangle size={26} /></span>
        <h1 className="h1">{stale ? "A new version is available" : "Something went wrong"}</h1>
        <p className="lead">{stale ? "The site was updated while you were using it. Reload to get the latest version." : "This page hit an unexpected problem. Your data is safe. Try again, or head back home."}</p>
        <div className="crash-btns">
          <button className="btn btn-primary btn-lg" onClick={() => (stale ? location.reload() : onReset())}><RefreshCw size={15} /> {stale ? "Reload page" : "Try again"}</button>
          <Link to="/" className="btn btn-lg"><Home size={15} /> Home</Link>
          {!stale && <button className="btn btn-lg" onClick={copy}>{copied ? <Check size={15} /> : <Copy size={15} />} {copied ? "Copied" : "Copy details"}</button>}
        </div>
        <small className="muted">Reference {ref}. If this keeps happening, send the copied details to support.</small>
        {import.meta.env.DEV && <pre className="crash-dev">{error.stack || error.message}</pre>}
      </motion.div>
    </main>
  );
}

export function Forbidden({ area }: { area: string }) {
  return (
    <main className="container center-page crash">
      <span className="crash-ic"><Lock size={24} /></span>
      <span className="eyebrow">403</span>
      <h1 className="h1">You don't have access to {area}.</h1>
      <p className="lead">This area is for authorised staff. If you think this is a mistake, contact the team.</p>
      <div className="crash-btns"><Link to="/dashboard" className="btn btn-primary btn-lg">Go to your dashboard</Link><Link to="/" className="btn btn-lg">Home</Link></div>
    </main>
  );
}

/** Sticky banner while the browser reports no connection, plus a toast when it comes back. */
export function OfflineBar() {
  const [off, setOff] = useState(typeof navigator !== "undefined" && navigator.onLine === false);
  const toast = useToast();
  useEffect(() => {
    const down = () => setOff(true);
    const up = () => { setOff(false); toast("You're back online.", "ok"); };
    window.addEventListener("offline", down); window.addEventListener("online", up);
    return () => { window.removeEventListener("offline", down); window.removeEventListener("online", up); };
  }, [toast]);
  if (!off) return null;
  return <div className="offbar" role="status"><WifiOff size={13} /> You're offline. Some things may not load until you reconnect.</div>;
}

/** Surfaces promises nobody caught as a friendly toast instead of failing silently. */
export function GlobalErrorWatch() {
  const toast = useToast();
  useEffect(() => {
    const onRej = (e: PromiseRejectionEvent) => { if (isChunkError(e.reason)) return; console.error(e.reason); toast(friendlyError(e.reason).message, "err"); };
    window.addEventListener("unhandledrejection", onRej);
    return () => window.removeEventListener("unhandledrejection", onRej);
  }, [toast]);
  return null;
}
