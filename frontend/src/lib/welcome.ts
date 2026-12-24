import { getPrefs } from "./prefs";
/** Small, strictly functional browser flags: the post-login welcome splash and the first-time tour state. */
const WELCOME = "cb:welcome";
const tourKey = (id: string) => `cb:tour:v1:${id}`;
const pendKey = (id: string) => `cb:tour:pending:${id}`;
const safe = <T,>(fn: () => T, fallback: T): T => { try { return fn(); } catch { return fallback; } };

/** Queue before the sign-in request resolves: the router can mount the dashboard as soon as the session user is set. */
export function queueWelcome(first: boolean) { safe(() => sessionStorage.setItem(WELCOME, JSON.stringify({ first })), undefined); }
export function cancelWelcome() { safe(() => sessionStorage.removeItem(WELCOME), undefined); }
export function takeWelcome(userId: string): { first: boolean } | null {
  return safe(() => {
    const raw = sessionStorage.getItem(WELCOME); if (!raw) return null;
    sessionStorage.removeItem(WELCOME);
    const d = JSON.parse(raw) as { first: boolean };
    if (d.first) localStorage.setItem(pendKey(userId), "1");
    return getPrefs().welcomeAnimation ? { first: !!d.first } : null;
  }, null);
}
export const tourDone = (id: string) => safe(() => !!localStorage.getItem(tourKey(id)), false);
export function markTourDone(id: string, how: "done" | "skipped") {
  safe(() => { localStorage.setItem(tourKey(id), how); localStorage.removeItem(pendKey(id)); }, undefined);
}
/** Auto-start only for new accounts: flagged at sign-up, or created within the last 48 hours. */
export function shouldAutoTour(user: { id: string; date_joined?: string }): boolean {
  if (tourDone(user.id)) return false;
  if (safe(() => !!localStorage.getItem(pendKey(user.id)), false)) return true;
  const t = user.date_joined ? Date.parse(user.date_joined) : NaN;
  return Number.isFinite(t) && Date.now() - t < 48 * 3600 * 1000;
}
