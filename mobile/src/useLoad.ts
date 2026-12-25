import AsyncStorage from "@react-native-async-storage/async-storage";
import { useCallback, useEffect, useRef, useState } from "react";

/** Stale-while-revalidate loader: reloading keeps the old data on screen. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[] = [], cacheKey?: string) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  // Show the last good copy instantly (and offline), then refresh over it.
  useEffect(() => {
    if (!cacheKey) return;
    void AsyncStorage.getItem(`cb.cache.${cacheKey}`).then((v) => { if (v && alive.current) { try { setData((d) => d ?? (JSON.parse(v) as T)); setLoading(false); } catch { /* ignore */ } } }).catch(() => {});
  }, [cacheKey]);
  const run = useCallback(async (pull = false) => {
    if (pull) setRefreshing(true);
    try { const d = await fn(); if (alive.current) { setData(d); setError(null); if (cacheKey) void AsyncStorage.setItem(`cb.cache.${cacheKey}`, JSON.stringify(d)).catch(() => {}); } }
    catch (e) { if (alive.current) setError(e instanceof Error ? e.message : "Something went wrong."); }
    finally { if (alive.current) { setLoading(false); setRefreshing(false); } }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => { setLoading(true); void run(); }, [run]);
  return { data, error, loading, refreshing, reload: () => run(true) };
}
