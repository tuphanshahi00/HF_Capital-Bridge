// Runs after `vite build`: per-route HTML shells with real titles/descriptions, sitemap.xml, robots.txt and pre-compressed assets.
import { brotliCompressSync, gzipSync, constants } from "node:zlib";
import { mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { dirname, extname, join } from "node:path";
import { fileURLToPath } from "node:url";

// Convert the file URL to a native filesystem path. URL.pathname is not
// Windows-safe (drive letters and spaces are encoded differently).
const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const seo = JSON.parse(readFileSync(new URL("../src/seo-routes.json", import.meta.url), "utf8"));
const host = process.env.SITE_URL || (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : process.env.VERCEL_URL ? `https://${process.env.VERCEL_URL}` : "");
const base = host.replace(/\/$/, "");
const abs = (p) => (base ? `${base}${p}` : p);
const esc = (v) => String(v).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
const template = readFileSync(join(dist, "index.html"), "utf8");

const org = { "@context": "https://schema.org", "@type": "Organization", name: seo.siteName, url: abs("/"), logo: abs("/logo-full.svg"), description: seo.routes["/"].description, areaServed: { "@type": "Country", name: "Nepal" } };
const site = { "@context": "https://schema.org", "@type": "WebSite", name: seo.siteName, url: abs("/"), inLanguage: ["en", "ne"], potentialAction: { "@type": "SearchAction", target: `${abs("/discover")}?q={search_term_string}`, "query-input": "required name=search_term_string" } };

function page(path, m) {
  let html = template
    .replace(/<title>[^<]*<\/title>/, `<title>${esc(m.title)}</title>`)
    .replace(/(<meta name="description" content=")[^"]*(")/, `$1${esc(m.description)}$2`)
    .replace(/(<meta name="keywords" content=")[^"]*(")/, `$1${esc(m.keywords || "")}$2`)
    .replace(/(<meta property="og:title" content=")[^"]*(")/, `$1${esc(m.title)}$2`)
    .replace(/(<meta property="og:description" content=")[^"]*(")/, `$1${esc(m.description)}$2`)
    .replace(/(<meta name="twitter:title" content=")[^"]*(")/, `$1${esc(m.title)}$2`);
  if (base) html = html.replace(/content="\/og-image\.png"/g, `content="${base}/og-image.png"`);
  const ld = path === "/" ? [org, site] : [];
  const head = [
    `<link rel="canonical" href="${esc(abs(path))}" />`,
    `<meta property="og:url" content="${esc(abs(path))}" />`,
    ...ld.map((o) => `<script type="application/ld+json">${JSON.stringify(o)}</script>`),
  ].join("\n    ");
  html = html.replace("<!--SEO_HEAD-->", head);
  const links = Object.entries(seo.routes).filter(([p]) => !p.startsWith("/p/")).map(([p, r]) => `<a href="${p}">${esc(r.h1)}</a>`).join(" · ");
  const noscript = `<noscript><main><h1>${esc(m.h1)}</h1><p>${esc(m.body)}</p><nav>${links}</nav><p>Capital Bridge needs JavaScript to run the dashboard and project pages.</p></main></noscript>`;
  return html.replace('<div id="root"></div>', `<div id="root"></div>\n    ${noscript}`);
}

for (const [path, m] of Object.entries(seo.routes)) {
  const out = path === "/" ? join(dist, "index.html") : join(dist, path, "index.html");
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, page(path, m));
}

const today = new Date().toISOString().slice(0, 10);
if (base) {
  const urls = Object.entries(seo.routes).map(([p, r]) => `  <url><loc>${abs(p)}</loc><lastmod>${today}</lastmod><priority>${r.priority.toFixed(1)}</priority></url>`).join("\n");
  writeFileSync(join(dist, "sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`);
} else console.warn("[seo] SITE_URL not set: sitemap.xml skipped. Set SITE_URL=https://your-domain (Vercel sets it automatically).");
writeFileSync(join(dist, "robots.txt"), ["User-agent: *", "Allow: /", "Disallow: /dashboard", "Disallow: /admin", "Disallow: /account", "Disallow: /studio", "Disallow: /api/", base ? `Sitemap: ${base}/sitemap.xml` : "", ""].filter((l, i, a) => l !== "" || i === a.length - 1).join("\n"));

// Pre-compress text assets so the Node server (or any static host) can send brotli/gzip without CPU cost per request.
let saved = 0;
(function walk(dir) {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) { walk(full); continue; }
    if (![".js", ".css", ".html", ".svg", ".json", ".webmanifest", ".xml", ".txt"].includes(extname(name))) continue;
    const buf = readFileSync(full);
    if (buf.length < 1024) continue;
    const br = brotliCompressSync(buf, { params: { [constants.BROTLI_PARAM_QUALITY]: 11 } });
    writeFileSync(`${full}.br`, br); writeFileSync(`${full}.gz`, gzipSync(buf, { level: 9 }));
    saved += buf.length - br.length;
  }
})(dist);
console.log(`[seo] ${Object.keys(seo.routes).length} route shells written${base ? `, host ${base}` : ""}; brotli saved ${(saved / 1024).toFixed(0)} KB`);
