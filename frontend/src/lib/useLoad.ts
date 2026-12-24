import { DependencyList, useCallback, useEffect, useRef, useState } from "react";

export function useLoad<T>(fn: () => Promise<T>, deps: DependencyList) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [loading, setLoading] = useState(true);
  const seq = useRef(0);
  const has = useRef(false);
  const run = useCallback(() => {
    const id = ++seq.current;
    if (!has.current) setLoading(true);  // reloads keep the current data on screen (stale-while-revalidate)
    fn().then((d) => { if (id === seq.current) { has.current = true; setData(d); setError(null); } })
      .catch((e: Error) => { if (id === seq.current) setError(e); })
      .finally(() => { if (id === seq.current) setLoading(false); });
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { run(); return () => { seq.current++; }; }, [run]);
  return { data, error, loading, reload: run, setData };
}
