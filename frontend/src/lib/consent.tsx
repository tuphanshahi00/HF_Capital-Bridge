import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";

export type Consent = { preferences: boolean; analytics: boolean };
type Stored = Consent & { v: 1; at: string };
const KEY = "cb:consent";

function read(): Stored | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const d = JSON.parse(raw) as Partial<Stored>;
    if (d.v !== 1 || typeof d.preferences !== "boolean" || typeof d.analytics !== "boolean") return null;
    return d as Stored;
  } catch { return null; }
}

type Ctx = {
  decided: boolean;
  consent: Consent;
  panelOpen: boolean;
  openPanel: () => void;
  closePanel: () => void;
  save: (c: Consent) => void;
};
const C = createContext<Ctx>({ decided: true, consent: { preferences: false, analytics: false }, panelOpen: false, openPanel() {}, closePanel() {}, save() {} });
export const useConsent = () => useContext(C);

export function ConsentProvider({ children }: { children: ReactNode }) {
  const [stored, setStored] = useState<Stored | null>(() => read());
  const [panelOpen, setPanelOpen] = useState(false);
  const save = useCallback((c: Consent) => {
    const s: Stored = { v: 1, at: new Date().toISOString(), ...c };
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* storage blocked: choice lasts for this visit only */ }
    if (!c.preferences) { try { sessionStorage.removeItem("cb:promo-hidden"); } catch { /* ignore */ } }
    setStored(s); setPanelOpen(false);
  }, []);
  useEffect(() => {
    const onStorage = (e: StorageEvent) => { if (e.key === KEY) setStored(read()); };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);
  const value = useMemo<Ctx>(() => ({
    decided: !!stored,
    consent: { preferences: !!stored?.preferences, analytics: !!stored?.analytics },
    panelOpen, openPanel: () => setPanelOpen(true), closePanel: () => setPanelOpen(false), save,
  }), [stored, panelOpen, save]);
  return <C.Provider value={value}>{children}</C.Provider>;
}
