import { useEffect, useState } from "react";

export type HeroPhoto = { src: string; srcSet?: string; alt: string; credit: null | { text: string; href: string } };

/** Used only when /hero/photos.json lists nothing that loads. Single CC BY 4.0 photo, credited in the footer. */
const FALLBACK: HeroPhoto = {
  src: "https://upload.wikimedia.org/wikipedia/commons/thumb/2/25/Kathmandu,_Nepal,_Life_on_the_streets.jpg/1280px-Kathmandu,_Nepal,_Life_on_the_streets.jpg",
  alt: "Everyday life in Kathmandu, Nepal",
  credit: { text: "Photo: Vyacheslav Argenberg, CC BY 4.0", href: "https://commons.wikimedia.org/wiki/File:Kathmandu,_Nepal,_Life_on_the_streets.jpg" },
};

function probe(src: string): Promise<boolean> {
  return new Promise((ok) => { const i = new Image(); i.onload = () => ok(i.naturalWidth > 0); i.onerror = () => ok(false); i.referrerPolicy = "no-referrer"; i.src = src; });
}

function clean(raw: unknown): HeroPhoto[] {
  if (!Array.isArray(raw)) return [];
  const out: HeroPhoto[] = [];
  for (const r of raw.slice(0, 5)) {
    if (!r || typeof r !== "object") continue;
    const o = r as Record<string, unknown>;
    if (typeof o.src !== "string" || !/^(\/|https:\/\/)/.test(o.src)) continue;
    const c = o.credit as Record<string, unknown> | undefined;
    const credit = c && typeof c.text === "string" && typeof c.href === "string" && /^https:\/\//.test(c.href) ? { text: c.text, href: c.href } : null;
    const srcSet = typeof o.srcSet === "string" && /^[\w\/.\-, :%]+$/.test(o.srcSet) ? o.srcSet : undefined;
    out.push({ src: o.src, srcSet, alt: typeof o.alt === "string" ? o.alt : "", credit });
  }
  return out;
}

/** Photos that actually load, in manifest order. `null` while checking, [] if none (brand panel). */
export function useHeroPhotos(): HeroPhoto[] | null {
  const [list, setList] = useState<HeroPhoto[] | null>(null);
  useEffect(() => {
    let dead = false;
    (async () => {
      let manifest: HeroPhoto[] = [];
      try { const r = await fetch("/hero/photos.json", { cache: "no-cache" }); if (r.ok && (r.headers.get("content-type") || "").includes("json")) manifest = clean(await r.json()); } catch { /* no manifest */ }
      const ok = (await Promise.all(manifest.map((p) => probe(p.src)))).map((v, i) => (v ? manifest[i] : null)).filter(Boolean) as HeroPhoto[];
      if (dead) return;
      if (ok.length) return setList(ok);
      setList((await probe(FALLBACK.src)) ? [FALLBACK] : []);
    })();
    return () => { dead = true; };
  }, []);
  return list;
}
