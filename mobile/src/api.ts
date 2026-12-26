import { API_ORIGIN, API_URL } from "./config";

export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string, public body?: unknown) { super(message); }
}

let csrf = "";
type Listener = (offline: boolean) => void;
const listeners = new Set<Listener>();
let offline = false;
export const onConnectivity = (l: Listener) => { listeners.add(l); l(offline); return () => { listeners.delete(l); }; };
const setOffline = (v: boolean) => { if (v !== offline) { offline = v; listeners.forEach((l) => l(v)); } };
async function raw(path: string, init: RequestInit & { json?: unknown } = {}): Promise<Response> {
  const headers: Record<string, string> = { Accept: "application/json", ...(init.headers as Record<string, string> | undefined) };
  let body = init.body as BodyInit | undefined;
  if (init.json !== undefined) { headers["Content-Type"] = "application/json"; body = JSON.stringify(init.json); }
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 20000);
  try {
    const r = await fetch(`${API_URL}${path}`, { ...init, headers, body, credentials: "include", signal: ctl.signal });
    setOffline(false);
    return r;
  } catch {
    setOffline(true);
    throw new ApiError(0, "Can't reach Capital Bridge. Check your connection and try again.", "network");
  } finally { clearTimeout(timer); }
}

async function parse<T>(res: Response): Promise<T> {
  const text = await res.text();
  let data: any = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = null; }
  if (!res.ok) {
    const detail = (data && (data.detail || firstFieldError(data))) || `Request failed (${res.status})`;
    throw new ApiError(res.status, String(detail), data?.code, data);
  }
  return data as T;
}
function firstFieldError(d: any): string | null {
  if (!d || typeof d !== "object") return null;
  for (const v of Object.values(d)) {
    if (typeof v === "string") return v;
    if (Array.isArray(v) && typeof v[0] === "string") return v[0];
  }
  return null;
}

async function token(force = false): Promise<string> {
  if (csrf && !force) return csrf;
  const d = await parse<{ csrfToken: string }>(await raw("/auth/csrf/"));
  csrf = d.csrfToken || "";
  return csrf;
}

export async function get<T>(path: string): Promise<T> {
  try { return await parse<T>(await raw(path)); }
  catch (e) {
    if (e instanceof ApiError && (e.status === 0 || e.status >= 502)) { await new Promise((r) => setTimeout(r, 600)); return parse<T>(await raw(path)); }
    throw e;
  }
}

async function send<T>(method: string, path: string, json?: unknown, retried = false): Promise<T> {
  const t = await token(retried);
  try {
    const r = await parse<T>(await raw(path, { method, json, headers: { "X-CSRFToken": t } }));
    if (/\/auth\/(login|logout|verify-email)/.test(path)) csrf = "";
    return r;
  } catch (e) {
    if (!retried && e instanceof ApiError && e.status === 403 && /csrf/i.test(e.message)) return send<T>(method, path, json, true);
    throw e;
  }
}
export const post = <T>(path: string, json?: unknown) => send<T>("POST", path, json ?? {});
export const patch = <T>(path: string, json?: unknown) => send<T>("PATCH", path, json ?? {});
export const del = <T>(path: string) => send<T>("DELETE", path);

export const mediaUrl = (p?: string | null): string => {
  if (!p) return "";
  if (/^https?:\/\//i.test(p)) { try { const u = new URL(p); return `${API_ORIGIN}${u.pathname}${u.search}`; } catch { return ""; } }
  return `${API_ORIGIN}${p}`;
};

/** XHR reports how much has been sent; fetch cannot. */
export async function uploadWithProgress(path: string, form: FormData, onProgress: (pct: number) => void): Promise<void> {
  const t = await token();
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_URL}${path}`);
    xhr.withCredentials = true;
    xhr.timeout = 120000;
    xhr.setRequestHeader("Accept", "application/json");
    xhr.setRequestHeader("X-CSRFToken", t);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(Math.round((e.loaded / e.total) * 100)); };
    xhr.onerror = xhr.ontimeout = () => reject(new ApiError(0, "Photo upload failed. Check your connection and try again.", "network"));
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) { resolve(); return; }
      let data: any = null;
      try { data = JSON.parse(xhr.responseText); } catch { data = null; }
      reject(new ApiError(xhr.status, String(data?.detail || firstFieldError(data) || `Upload failed (${xhr.status})`), data?.code, data));
    };
    xhr.send(form);
  });
}

/** multipart upload (avatar etc.). Don't set Content-Type: fetch adds the boundary. */
export async function upload<T>(path: string, form: FormData): Promise<T> {
  const t = await token();
  return parse<T>(await raw(path, { method: "POST", body: form, headers: { "X-CSRFToken": t } }));
}
