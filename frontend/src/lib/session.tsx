import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { get, post, patch, del, upload } from "./api";

export type User = {
  id: string; email: string; display_name: string; email_verified: boolean;
  is_staff: boolean; is_superuser: boolean; roles: string[]; date_joined?: string;
  bio?: string; location?: string; website?: string; avatar_url?: string | null;
};

type Session = {
  user: User | null;
  loading: boolean;
  refresh: () => Promise<User | null>;
  login: (email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  updateProfile: (fields: string | Partial<Pick<User, "display_name" | "bio" | "location" | "website">>) => Promise<void>;
  uploadAvatar: (file: File) => Promise<void>;
  removeAvatar: () => Promise<void>;
  isStaff: boolean;
};

const Ctx = createContext<Session | null>(null);
// React Strict Mode intentionally replays mount effects in development. Share
// the bootstrap request so that replay does not double-hit /auth/me/.
let sessionRefreshInFlight: Promise<User | null> | null = null;

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(() => {
    if (sessionRefreshInFlight) return sessionRefreshInFlight;
    const request = (async (): Promise<User | null> => {
      try {
        const data = await get<{ user: User }>("/auth/me/");
        setUser(data.user);
        return data.user;
      } catch {
        setUser(null);
        return null;
      } finally {
        setLoading(false);
        sessionRefreshInFlight = null;
      }
    })();
    sessionRefreshInFlight = request;
    return request;
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  const value = useMemo<Session>(() => ({
    user, loading, refresh,
    login: async (email, password) => {
      const data = await post<{ user: User }>("/auth/login/", { email, password });
      setUser(data.user);
      return data.user;
    },
    logout: async () => {
      try { await post("/auth/logout/", {}); } finally { setUser(null); }
    },
    updateProfile: async (fields) => {
      const data = await patch<{ user: User }>("/auth/me/", typeof fields === "string" ? { display_name: fields } : fields);
      setUser(data.user);
    },
    uploadAvatar: async (file) => {
      const form = new FormData(); form.append("file", file, file.name);
      const data = await upload<{ user: User }>("/auth/avatar/", form);
      setUser(data.user);
    },
    removeAvatar: async () => {
      const data = await del<{ user: User }>("/auth/avatar/");
      if (data?.user) setUser(data.user);
    },
    isStaff: !!user && (user.is_superuser || user.roles.length > 0),
  }), [user, loading, refresh]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useSession(): Session {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useSession must be used inside SessionProvider");
  return ctx;
}
