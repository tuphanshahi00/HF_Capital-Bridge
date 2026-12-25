/** Convert nested Django REST Framework validation payloads into readable messages.
 * DRF commonly returns nested objects for list serializers and submission requirements;
 * a shallow formatter silently turns those useful details into "Request failed (400)".
 */
export function flattenApiErrors(value: unknown, prefix = ""): string[] {
  if (typeof value === "string") {
    const message = value.trim();
    return message ? [prefix ? `${prefix.replace(/_/g, " ")}: ${message}` : message] : [];
  }
  if (typeof value === "number" || typeof value === "boolean") return [];
  if (Array.isArray(value)) {
    return value.flatMap((item, index) => {
      const itemPrefix = item && typeof item === "object" ? (prefix ? `${prefix}.${index}` : String(index)) : prefix;
      return flattenApiErrors(item, itemPrefix);
    });
  }
  if (value && typeof value === "object") {
    return Object.entries(value as Record<string, unknown>).flatMap(([key, child]) => {
      const path = prefix ? `${prefix}.${key}` : key;
      return flattenApiErrors(child, path);
    });
  }
  return [];
}

export function apiErrorMessage(data: unknown, status: number): string {
  if (data && typeof data === "object" && !Array.isArray(data)) {
    const record = data as Record<string, unknown>;
    for (const key of ["detail", "message", "error"]) {
      const direct = record[key];
      if (typeof direct === "string" && direct.trim()) return direct.trim().slice(0, 500);
      if (Array.isArray(direct)) {
        const joined = flattenApiErrors(direct).join(" ");
        if (joined) return joined.slice(0, 500);
      }
    }
  }
  const messages = flattenApiErrors(data);
  return messages.join(" · ").slice(0, 500) || `Request failed (${status})`;
}

export function apiErrorFields(data: unknown): Record<string, string> {
  if (!data || typeof data !== "object" || Array.isArray(data)) return {};
  return Object.fromEntries(Object.entries(data as Record<string, unknown>).flatMap(([key, value]) => {
    const messages = flattenApiErrors(value, key);
    return messages.length ? [[key, messages.join(" ")]] : [];
  }));
}
