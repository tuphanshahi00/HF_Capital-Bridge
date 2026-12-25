import { AnchorHTMLAttributes, MouseEvent, useEffect, useSyncExternalStore } from "react";

/** Path routing (crawlable URLs). Old `/#/path` links, including e-mails already sent, are rewritten to `/path` on load. */
export type Route = { path: string; query: URLSearchParams };

const NAV_EVENT = "cb:navigate";
if (typeof window !== "undefined" && window.location.hash.startsWith("#/")) {
  window.history.replaceState(null, "", window.location.hash.slice(1));
}

function snapshot(): string {
  return window.location.pathname + window.location.search;
}
function subscribe(cb: () => void) {
  window.addEventListener("popstate", cb);
  window.addEventListener(NAV_EVENT, cb);
  return () => { window.removeEventListener("popstate", cb); window.removeEventListener(NAV_EVENT, cb); };
}

export function useRoute(): Route {
  const raw = useSyncExternalStore(subscribe, snapshot, () => "/");
  const [path, search = ""] = raw.split("?");
  return { path: path.startsWith("/") ? path : `/${path}`, query: new URLSearchParams(search) };
}

export function navigate(to: string, opts: { replace?: boolean } = {}) {
  const target = (to.startsWith("#") ? to.slice(1) : to).startsWith("/") ? (to.startsWith("#") ? to.slice(1) : to) : `/${to}`;
  if (snapshot() !== target) window.history[opts.replace ? "replaceState" : "pushState"](null, "", target);
  window.dispatchEvent(new Event(NAV_EVENT));
}

export function Link({ to, onClick, children, ...rest }: { to: string } & AnchorHTMLAttributes<HTMLAnchorElement>) {
  const handle = (event: MouseEvent<HTMLAnchorElement>) => {
    onClick?.(event);
    if (event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0 || rest.target === "_blank") return;
    event.preventDefault();
    navigate(to);
  };
  return <a href={to} onClick={handle} {...rest}>{children}</a>;
}

export function useScrollTopOnRoute(path: string, scrollTo: (y: number) => void) {
  useEffect(() => { scrollTo(0); }, [path]); // eslint-disable-line react-hooks/exhaustive-deps
}

export type Match = { name: string; params: Record<string, string> };
const TABLE: Array<[string, RegExp]> = [
  ["home", /^\/$/],
  ["discover", /^\/discover$/],
  ["campaign", /^\/campaign\/([^/]+)$/],
  ["how", /^\/how-it-works$/],
  ["trust", /^\/trust$/],
  ["developer", /^\/developer$/],
  ["journal", /^\/journal$/],
  ["article", /^\/journal\/([^/]+)$/],
  ["cmspage", /^\/p\/([^/]+)$/],
  ["auth", /^\/(login|register|forgot-password|reset-password|verify-email)$/],
  ["account", /^\/account(?:\/([a-z]+))?$/],
  ["backer", /^\/backer(?:\/([a-z]+))?$/],
  ["investor", /^\/investor(?:\/([a-z]+)(?:\/([a-z]+))?)?$/],
  ["dashboard", /^\/dashboard(?:\/([a-z]+)(?:\/([a-z0-9-]+))?)?$/],
  ["admin", /^\/admin(?:\/([a-z]+))?$/],
  ["creator", /^\/creator(?:\/(overview|projects|new|updates|orders|notifications|verification|settings)(?:\/([^/]+))?)?$/],
  ["studio", /^\/studio(?:\/([a-z]+)(?:\/([0-9a-f-]{36}|new))?)?$/],
];
export function matchRoute(path: string): Match {
  for (const [name, re] of TABLE) {
    const m = re.exec(path);
    if (m) {
      const keys: Record<string, string> = {};
      m.slice(1).forEach((value, index) => { if (value) keys[`p${index + 1}`] = decodeURIComponent(value); });
      return { name, params: keys };
    }
  }
  return { name: "notfound", params: {} };
}
