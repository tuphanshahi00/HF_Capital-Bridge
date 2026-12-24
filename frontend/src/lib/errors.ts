import { ApiError } from "./api";

export function friendlyError(e: unknown): { title: string; message: string; retry: boolean } {
  if (typeof navigator !== "undefined" && navigator.onLine === false) return { title: "You're offline", message: "Check your internet connection and try again.", retry: true };
  if (e instanceof ApiError) {
    if (e.status === 401) return { title: "Please sign in", message: "Your session has ended. Sign in again to continue.", retry: false };
    if (e.status === 403) return { title: "No access", message: "Your account doesn't have permission to do that.", retry: false };
    if (e.status === 404) return { title: "Not found", message: "We couldn't find what you were looking for. It may have been moved or removed.", retry: false };
    if (e.status === 429) return { title: "Too many requests", message: "Please wait a moment and try again.", retry: true };
    if (e.status >= 500) return { title: "Server problem", message: "Something went wrong on our side. Please try again shortly.", retry: true };
    return { title: "Request failed", message: e.message || "The request could not be completed.", retry: true };
  }
  const msg = e instanceof Error ? e.message : "";
  if (/failed to fetch|networkerror|load failed|network request/i.test(msg)) return { title: "Can't reach the server", message: "The connection failed. Check your internet and try again.", retry: true };
  return { title: "Something went wrong", message: "An unexpected problem occurred. Please try again.", retry: true };
}
export const isChunkError = (e: unknown) => e instanceof Error && /dynamically imported module|importing a module script|Loading chunk|Failed to fetch dynamically/i.test(e.message);
