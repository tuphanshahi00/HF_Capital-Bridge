import AsyncStorage from "@react-native-async-storage/async-storage";
import { useCallback, useEffect, useRef, useState } from "react";

/** Stale-while-revalidate loader with request ordering and cache-key guards. */
export function useLoad<T>(fn: () => Promise<T>, deps: unknown[] = [], cacheKey?: string) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const alive = useRef(true);
  const requestSequence = useRef(0);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      requestSequence.current += 1;
    };
  }, []);

  // A cache read for a previous key must not overwrite the current screen.
  useEffect(() => {
    let active = true;
    if (!cacheKey) return () => { active = false; };
    void AsyncStorage.getItem(`cb.cache.${cacheKey}`).then((value) => {
      if (active && alive.current && value) {
        try {
          setData((current) => current ?? (JSON.parse(value) as T));
          setLoading(false);
        } catch {
          // Ignore malformed or outdated cached data and fetch a fresh copy.
        }
      }
    }).catch(() => {});
    return () => { active = false; };
  }, [cacheKey]);

  const run = useCallback(async (pull = false) => {
    const requestId = ++requestSequence.current;
    if (pull) setRefreshing(true);
    try {
      const result = await fn();
      if (alive.current && requestId === requestSequence.current) {
        setData(result);
        setError(null);
        if (cacheKey) {
          void AsyncStorage.setItem(`cb.cache.${cacheKey}`, JSON.stringify(result)).catch(() => {});
        }
      }
    } catch (requestError) {
      if (alive.current && requestId === requestSequence.current) {
        setError(requestError instanceof Error ? requestError.message : "Something went wrong.");
      }
    } finally {
      if (alive.current && requestId === requestSequence.current) {
        setLoading(false);
        setRefreshing(false);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    setLoading(true);
    void run();
    return () => { requestSequence.current += 1; };
  }, [run]);

  return { data, error, loading, refreshing, reload: () => run(true) };
}
