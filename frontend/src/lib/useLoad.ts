import { DependencyList, useCallback, useEffect, useRef, useState } from "react";
import { seen } from "./api";

export function useLoad<T>(fn: () => Promise<T>, deps: DependencyList, cacheKey?: string) {
  const cached = cacheKey ? (seen.get(cacheKey) as T | undefined) : undefined;
  const [data, setData] = useState<T | null>(cached ?? null);
  const [error, setError] = useState<Error | null>(null);
  const [loading, setLoading] = useState(cached === undefined);
  const seq = useRef(0);
  const has = useRef(cached !== undefined);
  const run = useCallback(() => {
    const id = ++seq.current;
    if (cacheKey && seen.has(cacheKey)) { has.current = true; setData(seen.get(cacheKey) as T); setError(null); setLoading(false); }
    if (!has.current) setLoading(true);  // reloads keep the current data on screen (stale-while-revalidate)
    fn().then((d) => { if (id === seq.current) { has.current = true; if (cacheKey) seen.set(cacheKey, d); setData(d); setError(null); } })
      .catch((e: Error) => { if (id === seq.current) setError(e); })
      .finally(() => { if (id === seq.current) setLoading(false); });
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { run(); return () => { seq.current++; }; }, [run]);
  return { data, error, loading, reload: run, setData };
}
