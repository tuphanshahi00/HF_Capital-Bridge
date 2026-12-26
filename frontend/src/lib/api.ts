import { normalizeApiBaseUrl, normalizeApiPath } from "./apiPath.ts";
import { apiErrorFields, apiErrorMessage } from "./apiErrors";
import { addUpload, dismissUpload, updateUpload } from "./uploads";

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
    return apiErrorFields(this.data);
  }
}

function readMessage(data: unknown, status: number): string {
  return apiErrorMessage(data, status);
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
/** Last results for instant tab switches; emptied on every write (including logout). */
export const seen = new Map<string, unknown>();
const inflight = new Map<string, Promise<unknown>>();
/** Identical GETs running at the same time share one request. */
export const get = <T>(path: string): Promise<T> => {
  let p = inflight.get(path) as Promise<T> | undefined;
  if (!p) {
    const next = load<T>(path);
    inflight.set(path, next);
    const done = () => { if (inflight.get(path) === next) inflight.delete(path); };
    next.then(done, done);
    p = next;
  }
  return p;
};
const load = async <T>(path: string): Promise<T> => {
  try { return await request<T>(path); }
  catch (e) {
    if (e instanceof ApiError && (TRANSIENT.has(e.status) || e.status === 0)) { await wait(600); return request<T>(path); }
    throw e;
  }
};

async function write<T>(method: string, path: string, json?: unknown, extra: Record<string, string> = {}): Promise<T> {
  seen.clear();
  inflight.clear(); // never reuse a read that started before this write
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

/** XHR instead of fetch: fetch cannot report how much of the request body has been sent. */
function send<T>(path: string, form: FormData, token: string, xhr: XMLHttpRequest, onProgress: (loaded: number, total: number) => void): Promise<T> {
  return new Promise((resolve, reject) => {
    if (BASE_ERROR) { reject(new Error(`API configuration error: ${BASE_ERROR}`)); return; }
    xhr.open("POST", `${BASE}/api/v1${normalizeApiPath(path)}`);
    xhr.withCredentials = true;
    xhr.setRequestHeader("Accept", "application/json");
    xhr.setRequestHeader("X-CSRFToken", token);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(e.loaded, e.total); };
    xhr.onerror = () => reject(new ApiError("Upload failed: the connection dropped.", 0, null));
    xhr.onabort = () => reject(new ApiError("Upload cancelled.", 0, null));
    xhr.onload = () => {
      let data: unknown = null;
      try { data = xhr.responseText ? JSON.parse(xhr.responseText) : null; } catch { data = {}; }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data as T);
      else reject(new ApiError(readMessage(data, xhr.status), xhr.status, data));
    };
    xhr.send(form);
  });
}

export async function upload<T>(path: string, form: FormData): Promise<T> {
  const file = Array.from(form.values()).find((v): v is File => v instanceof File);
  let xhr = new XMLHttpRequest();
  let cancelled = false;
  const id = file ? addUpload(file, () => { cancelled = true; xhr.abort(); }) : 0;
  const attempt = async (force: boolean) => {
    const token = await csrfToken(force);
    if (cancelled) throw new ApiError("Upload cancelled.", 0, null);
    xhr = new XMLHttpRequest();
    return send<T>(path, form, token, xhr, (loaded, total) => updateUpload(id, { loaded, total, state: loaded >= total ? "processing" : "uploading" }));
  };
  seen.clear();
  inflight.clear();
  try {
    let result: T;
    try { result = await attempt(false); }
    catch (e) {
      if (e instanceof ApiError && e.status === 403 && /csrf/i.test(e.message)) result = await attempt(true);
      else throw e;
    }
    seen.clear();
    updateUpload(id, { state: "done" });
    setTimeout(() => dismissUpload(id), 4000);
    return result;
  } catch (e) {
    if (cancelled) dismissUpload(id);
    else updateUpload(id, { state: "error", error: (e as Error).message });
    throw e;
  }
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
