import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { ApiError, get, patch, post } from "./api";
import { User } from "./types";

type SessionStatus = "checking" | "authenticated" | "anonymous" | "unavailable";
type Session = {
  user: User | null;
  loading: boolean;
  status: SessionStatus;
  refreshError: string | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  updateProfile: (f: Partial<Pick<User, "display_name" | "bio" | "location" | "website">>) => Promise<void>;
};
const Ctx = createContext<Session | null>(null);

/**
 * Keep an existing in-memory session during transient network/server failures.
 * Django REST Framework's SessionAuthentication may report anonymous requests
 * as 403 (rather than 401), so both statuses are treated as an auth rejection
 * for the dedicated /auth/me/ probe only.
 */
function isAuthenticationFailure(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 401 || error.status === 403);
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<SessionStatus>("checking");
  const [refreshError, setRefreshError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const response = await get<{ user: User }>("/auth/me/");
      setUser(response.user);
      setStatus("authenticated");
      setRefreshError(null);
    } catch (error) {
      if (isAuthenticationFailure(error)) {
        setUser(null);
        setStatus("anonymous");
        setRefreshError(null);
      } else {
        // Do not log users out because of offline mode, timeout or 5xx failures.
        setStatus("unavailable");
        setRefreshError(error instanceof Error ? error.message : "Session status is temporarily unavailable.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const value = useMemo<Session>(() => ({
    user,
    loading,
    status,
    refreshError,
    refresh,
    login: async (email, password) => {
      const response = await post<{ user: User }>("/auth/login/", { email, password });
      setUser(response.user);
      setStatus("authenticated");
      setRefreshError(null);
    },
    logout: async () => {
      try {
        await post("/auth/logout/", {});
      } finally {
        setUser(null);
        setStatus("anonymous");
        setRefreshError(null);
      }
    },
    updateProfile: async (fields) => {
      const response = await patch<{ user: User }>("/auth/me/", fields);
      setUser(response.user);
    },
  }), [user, loading, status, refreshError, refresh]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useSession = () => {
  const value = useContext(Ctx);
  if (!value) throw new Error("SessionProvider missing");
  return value;
};
