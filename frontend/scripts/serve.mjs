// Dependency-free production server: serves dist/ with brotli/gzip, long-lived caching, SPA fallback and an /api proxy to Django.
// Usage: node scripts/serve.mjs   (env: PORT=5173, BACKEND_URL=http://127.0.0.1:8000)
import http from "node:http";
import { createReadStream, existsSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const dist = fileURLToPath(new URL("../dist/", import.meta.url)); // Windows-safe
const port = Number(process.env.PORT || 5173);
const backend = new URL(process.env.BACKEND_URL || "http://127.0.0.1:8000");
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml", ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".ico": "image/x-icon", ".woff2": "font/woff2", ".woff": "font/woff", ".webmanifest": "application/manifest+json", ".xml": "application/xml", ".txt": "text/plain; charset=utf-8" };
const PROXY = /^\/(api|health)(\/|$|\?)/;

function proxy(req, res) {
  const up = http.request({ host: backend.hostname, port: backend.port, path: req.url, method: req.method, headers: { ...req.headers, host: backend.host } }, (r) => { res.writeHead(r.statusCode || 502, r.headers); r.pipe(res); });
  up.on("error", () => { if (!res.headersSent) res.writeHead(502, { "content-type": "application/json" }); res.end(JSON.stringify({ detail: "The API server is not reachable." })); });
  req.pipe(up);
}

function send(req, res, file, status = 200) {
  const ext = extname(file);
  const accept = String(req.headers["accept-encoding"] || "");
  let enc = "";
  if (accept.includes("br") && existsSync(`${file}.br`)) enc = ".br"; else if (accept.includes("gzip") && existsSync(`${file}.gz`)) enc = ".gz";
  const target = file + enc;
  const web = file.replaceAll("\\", "/");
  const hashed = web.includes("/assets/");
  const headers = {
    "content-type": TYPES[ext] || "application/octet-stream",
    "content-length": statSync(target).size,
    "cache-control": hashed || web.includes("/bg/") ? "public, max-age=31536000, immutable" : ext === ".html" ? "no-cache" : "public, max-age=86400",
    vary: "Accept-Encoding",
    "x-content-type-options": "nosniff",
  };
  if (enc) headers["content-encoding"] = enc === ".br" ? "br" : "gzip";
  res.writeHead(status, headers);
  if (req.method === "HEAD") return res.end();
  createReadStream(target).pipe(res);
}

http.createServer((req, res) => {
  if (PROXY.test(req.url || "")) return proxy(req, res);
  const pathname = decodeURIComponent((req.url || "/").split("?")[0]);
  let file = normalize(join(dist, pathname));
  if (!file.startsWith(dist)) { res.writeHead(403); return res.end(); }
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  if (existsSync(file) && statSync(file).isFile()) return send(req, res, file);
  if (extname(pathname)) { res.writeHead(404); return res.end("Not found"); }
  send(req, res, join(dist, "index.html"));  // client-side route (dashboard, campaign pages…)
}).listen(port, "0.0.0.0", () => console.log(`Capital Bridge on http://127.0.0.1:${port}  (API → ${backend.origin})`));
