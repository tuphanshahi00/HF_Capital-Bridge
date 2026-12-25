import { useEffect } from "react";
import seo from "../seo-routes.json";

type Meta = { title: string; description: string; keywords?: string; image?: string; noindex?: boolean; jsonLd?: object };
const PRIVATE = /^\/(dashboard|investor|admin|account|backer|studio|login|register|forgot-password|reset-password|verify-email|creator|invitations)(\/|$)/;

function setMeta(attr: "name" | "property", key: string, value: string) {
  let el = document.head.querySelector<HTMLMetaElement>(`meta[${attr}="${key}"]`);
  if (!el) { el = document.createElement("meta"); el.setAttribute(attr, key); document.head.appendChild(el); }
  el.setAttribute("content", value);
}

/** Per-route title, description, canonical, Open Graph and structured data. Private areas are marked noindex. */
export function useSeo(path: string, override?: Partial<Meta>, skip = false) {
  const defaults = (seo.routes as Record<string, Meta>)[path];
  const title = override?.title ?? defaults?.title;
  const description = override?.description ?? defaults?.description;
  const noindex = override?.noindex ?? (PRIVATE.test(path) || (!defaults && !override));
  const jsonLd = override?.jsonLd;
  useEffect(() => {
    if (skip) return;
    const url = `${window.location.origin}${path === "/" ? "/" : path}`;
    if (title) document.title = title;
    if (description) { setMeta("name", "description", description); setMeta("property", "og:description", description); setMeta("name", "twitter:description", description); }
    if (title) { setMeta("property", "og:title", title); setMeta("name", "twitter:title", title); }
    if (override?.keywords ?? defaults?.keywords) setMeta("name", "keywords", (override?.keywords ?? defaults?.keywords) as string);
    setMeta("property", "og:url", url);
    setMeta("name", "robots", noindex ? "noindex, nofollow" : "index, follow, max-image-preview:large");
    let link = document.head.querySelector<HTMLLinkElement>('link[rel="canonical"]');
    if (!link) { link = document.createElement("link"); link.rel = "canonical"; document.head.appendChild(link); }
    link.href = url;
    let ld = document.getElementById("ld-page") as HTMLScriptElement | null;
    if (jsonLd) {
      if (!ld) { ld = document.createElement("script"); ld.id = "ld-page"; ld.type = "application/ld+json"; document.head.appendChild(ld); }
      ld.textContent = JSON.stringify(jsonLd);
    } else ld?.remove();
  }, [path, title, description, noindex, jsonLd, skip]); // eslint-disable-line react-hooks/exhaustive-deps
}
