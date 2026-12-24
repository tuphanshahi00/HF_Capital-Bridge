import { useSyncExternalStore } from "react";

/** Preferences that live on this device only (localStorage); nothing here is sent to the server. */
export type Prefs = { reduceMotion: boolean; welcomeAnimation: boolean };
const KEY = "cb:prefs:v1";
const DEFAULTS: Prefs = { reduceMotion: false, welcomeAnimation: true };
const listeners = new Set<() => void>();
let cache: Prefs | null = null;

function read(): Prefs {
  if (cache) return cache;
  try { cache = { ...DEFAULTS, ...(JSON.parse(localStorage.getItem(KEY) || "{}") as Partial<Prefs>) }; } catch { cache = { ...DEFAULTS }; }
  return cache;
}
export function getPrefs() { return read(); }
export function setPref<K extends keyof Prefs>(key: K, value: Prefs[K]) {
  cache = { ...read(), [key]: value };
  try { localStorage.setItem(KEY, JSON.stringify(cache)); } catch { /* storage blocked: keep in memory */ }
  applyPrefs(); listeners.forEach((l) => l());
}
export function applyPrefs() {
  document.documentElement.dataset.motion = read().reduceMotion ? "off" : "on";
}
export function usePrefs(): Prefs {
  return useSyncExternalStore((cb) => { listeners.add(cb); return () => { listeners.delete(cb); }; }, read, read);
}
