import { useSyncExternalStore } from "react";
export type Credit = { text: string; href: string } | null;
let current: Credit = null;
const subs = new Set<() => void>();
/** The hero reports which photo is showing so the footer can credit it only when it is the licensed one. */
export function setPhotoCredit(c: Credit) { if (current?.href === c?.href) return; current = c; subs.forEach((f) => f()); }
export function usePhotoCredit(): Credit { return useSyncExternalStore((cb) => { subs.add(cb); return () => { subs.delete(cb); }; }, () => current, () => null); }
