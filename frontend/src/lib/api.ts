import { normalizeApiBaseUrl, normalizeApiPath } from "./apiPath.ts";

const env = import.meta.env;
let BASE = "";
let BASE_ERROR = "";
try {
  BASE = normalizeApiBaseUrl(env.VITE_API_BASE_URL || "", { production: env.PROD === true });
} catch (error) {
  BASE_ERROR = (error as Error)?.message || "The configured API origin is invalid.";
}

export class ApiError extends Error {
  status: number;
  data: unknown;
  constructor(message: string, status: number, data: unknown) {
    super(message);
    this.status = status;
    this.data = data;
  }
  /** Field-level messages from DRF, e.g. { slug: ["..."] }. */
  get fields(): Record<string, string> {
    const out: Record<string, string> = {};
    if (this.data && typeof this.data === "object" && !Array.isArray(this.data)) {
      for (const [key, value] of Object.entries(this.data as Record<string, unknown>)) {
        const text = Array.isArray(value) ? value.filter((v) => typeof v === "string").join(" ") : typeof value === "string" ? value : "";
        if (text) out[key] = text;
      }
    }
    return out;
  }
}

function readMessage(data: unknown, status: number): string {
  const d = data as Record<string, unknown> | null;
  const direct = d?.detail ?? d?.message ?? d?.error;
  if (typeof direct === "string" && direct.trim()) return direct.trim().slice(0, 500);
  if (Array.isArray(direct)) return direct.filter((i) => typeof i === "string").join(" ").slice(0, 500);
  const flat = Object.entries(d || {}).flatMap(([key, value]) => {
    const items = Array.isArray(value) ? value : [value];
    return items.filter((v) => typeof v === "string").map((v) => (key === "non_field_errors" ? v : `${key.replace(/_/g, " ")}: ${v}`));
  });
  return flat.join(" ").slice(0, 500) || `Request failed (${status})`;
}

async function parse(response: Response): Promise<unknown> {
  if (response.status === 204) return null;
  const raw = await response.text();
  if (!raw) return null;
  if ((response.headers.get("content-type") || "").includes("json")) {
    try { return JSON.parse(raw); } catch { return {}; }
  }
  return {};
}

async function request<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  if (BASE_ERROR) throw new Error(`API configuration error: ${BASE_ERROR}`);
  const headers = new Headers(init.headers || {});
  headers.set("Accept", "application/json");
  let body: BodyInit | null | undefined = init.body;
  if (init.json !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(init.json);
  }
  let response: Response;
  try {
    response = await fetch(`${BASE}/api/v1${normalizeApiPath(path)}`, {
      ...init, body, headers, credentials: "include", cache: "no-store", redirect: "error",
    });
  } catch (error) {
    if (error instanceof TypeError) throw new ApiError("Capital Bridge could not reach its API. Check that the backend is running.", 0, null);
    throw error;
  }
  const data = await parse(response);
  if (!response.ok) throw new ApiError(readMessage(data, response.status), response.status, data);
  return data as T;
}

let csrfInFlight: Promise<string> | null = null;
let csrfCached = "";
/** The backend sets HttpOnly CSRF cookies, so the token is fetched once from the bootstrap endpoint and reused (saves a round trip per write). */
export function csrfToken(force = false): Promise<string> {
  if (csrfCached && !force) return Promise.resolve(csrfCached);
  if (!csrfInFlight) {
    csrfInFlight = request<{ csrfToken: string }>("/auth/csrf/").then((d) => (csrfCached = d?.csrfToken || "")).finally(() => { csrfInFlight = null; });
  }
  return csrfInFlight;
}

const TRANSIENT = new Set([502, 503, 504]);
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
/** GETs are safe to repeat: one quiet retry covers a dropped database connection or a cold start. */
export const get = async <T>(path: string): Promise<T> => {
  try { return await request<T>(path); }
  catch (e) {
    if (e instanceof ApiError && (TRANSIENT.has(e.status) || e.status === 0)) { await wait(600); return request<T>(path); }
    throw e;
  }
};

async function write<T>(method: string, path: string, json?: unknown, extra: Record<string, string> = {}): Promise<T> {
  const send = async (force: boolean) => request<T>(path, { method, json, headers: { "X-CSRFToken": await csrfToken(force), ...extra } });
  try { const r = await send(false); if (/\/auth\/(login|logout|verify-email)/.test(path)) csrfCached = ""; return r; }
  catch (e) {
    // A stale cached token (for example after sign-in) is refreshed once, then the write is repeated.
    if (e instanceof ApiError && e.status === 403 && /csrf/i.test(e.message)) return send(true);
    throw e;
  }
}
export const post = <T>(path: string, json?: unknown, headers?: Record<string, string>) => write<T>("POST", path, json ?? {}, headers);
export const patch = <T>(path: string, json: unknown) => write<T>("PATCH", path, json);
export const del = <T = null>(path: string, json?: unknown) => write<T>("DELETE", path, json);

export async function upload<T>(path: string, form: FormData): Promise<T> {
  const token = await csrfToken();
  return request<T>(path, { method: "POST", body: form, headers: { "X-CSRFToken": token } });
}

export const apiOrigin = () => BASE;
/** URL of a CMS media asset served by the backend. */
export const mediaUrl = (path?: string | null) => {
  if (!path) return "";
  if (/^https?:\/\//i.test(path)) {
    // DRF returns absolute URLs for some files; re-root them on the configured API origin (works with the dev proxy).
    try { const u = new URL(path); return `${BASE}${u.pathname}${u.search}`; } catch { return ""; }
  }
  return `${BASE}${path}`;
};
