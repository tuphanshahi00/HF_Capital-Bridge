// @ts-nocheck
const API_ORIGIN_SENTINEL = "https://capital-bridge-api.invalid";
const CONTROL_CHARS = /[\u0000-\u001F\u007F]/;

/**
 * Normalize an API-relative path before it is combined with the configured API
 * origin. API clients must never accept absolute or protocol-relative URLs.
 */
export function normalizeApiPath(value) {
  if (typeof value !== "string") throw new TypeError("API path must be a string.");
  const path = value.trim();
  if (!path || !path.startsWith("/") || path.startsWith("//")) {
    throw new TypeError("API paths must be same-origin paths beginning with one '/'.");
  }
  if (path.includes("\\") || path.includes("#") || CONTROL_CHARS.test(path)) {
    throw new TypeError("API path contains an invalid character.");
  }

  const rawPath = path.split("?", 1)[0];
  if (rawPath.includes("//")) throw new TypeError("API path cannot contain empty path segments.");

  for (const rawSegment of rawPath.split("/")) {
    let segment = rawSegment;
    try {
      // Decode repeatedly to reject double-encoded traversal and separators.
      for (let count = 0; count < 3; count += 1) {
        const decoded = decodeURIComponent(segment);
        if (decoded === segment) break;
        segment = decoded;
      }
    } catch {
      throw new TypeError("API path contains malformed percent-encoding.");
    }
    if (segment === "." || segment === ".." || segment.includes("/") || segment.includes("\\") || CONTROL_CHARS.test(segment)) {
      throw new TypeError("API path contains an unsafe path segment.");
    }
  }

  let parsed;
  try {
    parsed = new URL(path, API_ORIGIN_SENTINEL);
  } catch {
    throw new TypeError("API path is invalid.");
  }
  if (parsed.origin !== API_ORIGIN_SENTINEL || parsed.username || parsed.password) {
    throw new TypeError("API path must remain on the configured API origin.");
  }
  return `${parsed.pathname}${parsed.search}`;
}

/**
 * The API base is an origin only. HTTP is allowed for local development hosts;
 * deployed builds must use HTTPS for remote APIs.
 */
export function normalizeApiBaseUrl(value, { production = false } = {}) {
  const raw = String(value || "").trim();
  if (!raw) return "";

  let parsed;
  try {
    parsed = new URL(raw);
  } catch {
    throw new TypeError("VITE_API_BASE_URL must be a valid absolute URL.");
  }

  if (!new Set(["https:", "http:"]).has(parsed.protocol) || parsed.username || parsed.password
    || parsed.pathname !== "/" || parsed.search || parsed.hash) {
    throw new TypeError("VITE_API_BASE_URL must contain only an HTTP(S) origin without credentials, path, query or fragment.");
  }

  const localHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
  if (parsed.protocol !== "https:" && (production || !localHosts.has(parsed.hostname.toLowerCase()))) {
    throw new TypeError("A remote API must use HTTPS. HTTP is allowed only for local development.");
  }
  return parsed.origin;
}
