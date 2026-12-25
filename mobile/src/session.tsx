import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { get, patch, post } from "./api";
import { User } from "./types";

type Session = {
  user: User | null; loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
  updateProfile: (f: Partial<Pick<User, "display_name" | "bio" | "location">>) => Promise<void>;
};
const Ctx = createContext<Session | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try { setUser((await get<{ user: User }>("/auth/me/")).user); } catch { setUser(null); } finally { setLoading(false); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);

  const value = useMemo<Session>(() => ({
    user, loading, refresh,
    login: async (email, password) => { setUser((await post<{ user: User }>("/auth/login/", { email, password })).user); },
    logout: async () => { try { await post("/auth/logout/", {}); } finally { setUser(null); } },
    updateProfile: async (f) => { setUser((await patch<{ user: User }>("/auth/me/", f)).user); },
  }), [user, loading, refresh]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
export const useSession = () => { const v = useContext(Ctx); if (!v) throw new Error("SessionProvider missing"); return v; };
