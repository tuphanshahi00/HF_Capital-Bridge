import { useSyncExternalStore } from "react";

export type Lang = "en" | "ne";
const KEY = "cb:lang";
const subs = new Set<() => void>();
let current: Lang = (() => { try { return localStorage.getItem(KEY) === "ne" ? "ne" : "en"; } catch { return "en"; } })();

/** Device-local language for the homepage hero copy (English by default). */
export function setLang(l: Lang) { if (l === current) return; current = l; try { localStorage.setItem(KEY, l); } catch { /* storage blocked */ } subs.forEach((f) => f()); }
export function useLang(): Lang { return useSyncExternalStore((cb) => { subs.add(cb); return () => { subs.delete(cb); }; }, () => current, () => "en" as Lang); }

const DEV = "०१२३४५६७८९";
export const digits = (s: string | number, lang: Lang): string => (lang === "ne" ? String(s).replace(/\d/g, (d) => DEV[Number(d)]) : String(s));
