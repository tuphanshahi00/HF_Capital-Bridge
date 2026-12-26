import { useEffect, useRef, useState } from "react";
import { patch } from "../../lib/api";

type Values = Record<string, unknown>;
export type SaveState = "idle" | "saving" | "saved" | "error";

/** Saves changed fields after a short pause. A value of undefined means "not complete yet, don't send". */
export function useAutosave<R>(enabled: boolean, url: string, values: Values, onSaved: (r: R) => void) {
  const [state, setState] = useState<SaveState>("idle");
  const [error, setError] = useState("");
  const base = useRef<Record<string, string> | null>(null);
  const latest = useRef(values); latest.current = values;
  const chain = useRef<Promise<boolean>>(Promise.resolve(true));
  const changed = () => Object.entries(latest.current).filter(([k, v]) => base.current && v !== undefined && JSON.stringify(v) !== base.current[k]);
  const flush = () => (chain.current = chain.current.then(async () => {
    const diff = enabled ? changed() : [];
    if (!diff.length) return true;
    setState("saving");
    try {
      const r = await patch<R>(url, Object.fromEntries(diff));
      diff.forEach(([k, v]) => { base.current![k] = JSON.stringify(v); });
      onSaved(r); setState("saved"); setError(""); return true;
    } catch (e) { setState("error"); setError((e as Error).message); return false; }
  }));
  const reset = (v: Values) => { base.current = Object.fromEntries(Object.entries(v).map(([k, x]) => [k, JSON.stringify(x)])); };
  const key = JSON.stringify(values);
  useEffect(() => { if (!enabled) return; const t = window.setTimeout(() => void flush(), 1000); return () => clearTimeout(t); }, [key, enabled]); // eslint-disable-line react-hooks/exhaustive-deps
  const last = useRef(flush); last.current = flush;
  useEffect(() => {
    const warn = (e: BeforeUnloadEvent) => { if (enabled && changed().length) e.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => { window.removeEventListener("beforeunload", warn); void last.current(); };
  }, [enabled]); // eslint-disable-line react-hooks/exhaustive-deps
  return { state, error, flush, reset };
}
