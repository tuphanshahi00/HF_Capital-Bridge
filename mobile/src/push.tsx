import * as Device from "expo-device";
import Constants from "expo-constants";
import * as Notifications from "expo-notifications";
import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { Alert, AppState, Linking, Platform } from "react-native";
import { del, get, post } from "./api";
import { useSession } from "./session";
import { C } from "./theme";
import { Notice } from "./types";

/** Foreground behaviour: show a banner and play the sound, like Facebook/WhatsApp. */
Notifications.setNotificationHandler({
  handleNotification: async () => ({ shouldShowBanner: true, shouldShowList: true, shouldPlaySound: true, shouldSetBadge: false }),
});

export async function ensureChannel() {
  if (Platform.OS !== "android") return;
  await Notifications.setNotificationChannelAsync("default", {
    name: "Updates and messages",
    importance: Notifications.AndroidImportance.MAX,
    sound: "default",
    vibrationPattern: [0, 250, 200, 250],
    lightColor: C.sage,
    lockscreenVisibility: Notifications.AndroidNotificationVisibility.PUBLIC,
  });
}

export type PermState = "granted" | "denied" | "undetermined";
export async function permissionState(): Promise<PermState> {
  try { return (await Notifications.getPermissionsAsync()).status as PermState; } catch { return "undetermined"; }
}

/** Asks for permission (system prompt) and registers the Expo push token with the backend. Returns the permission state. */
export async function enablePush(): Promise<{ state: PermState; token: string | null }> {
  await ensureChannel();
  let state = await permissionState();
  if (state !== "granted") state = ((await Notifications.requestPermissionsAsync()).status as PermState) ?? "denied";
  if (state !== "granted") return { state, token: null };
  // Remote push needs a physical device and an EAS project id; without them the in-app poller still raises local notifications.
  const projectId = (Constants.expoConfig?.extra as { eas?: { projectId?: string } } | undefined)?.eas?.projectId || Constants.easConfig?.projectId;
  if (!Device.isDevice || !projectId) return { state, token: null };
  try {
    const token = (await Notifications.getExpoPushTokenAsync({ projectId })).data;
    await post("/community/devices/", { token, platform: Platform.OS });
    return { state, token };
  } catch { return { state, token: null }; }
}
export async function disablePush(token: string | null) {
  if (token) { try { await del(`/community/devices/?token=${encodeURIComponent(token)}`); } catch { /* best effort */ } }
}
export const openSystemSettings = () => { void Linking.openSettings(); };

type Ctx = { unread: number; items: Notice[]; refresh: () => Promise<void>; markAllRead: () => Promise<void>; state: PermState; token: string | null; turnOn: () => Promise<void> };
const NCtx = createContext<Ctx | null>(null);
export const useNotifs = () => { const v = useContext(NCtx); if (!v) throw new Error("NotifProvider missing"); return v; };

export function NotifProvider({ children, onOpen }: { children: ReactNode; onOpen: () => void }) {
  const { user } = useSession();
  const [unread, setUnread] = useState(0);
  const [items, setItems] = useState<Notice[]>([]);
  const [state, setState] = useState<PermState>("undetermined");
  const [token, setToken] = useState<string | null>(null);
  const seen = useRef<Set<string> | null>(null);
  const tokenRef = useRef<string | null>(null);
  const verified = !!user?.email_verified;

  const refresh = useCallback(async () => {
    if (!user || !verified) { setUnread(0); setItems([]); return; }
    try {
      const d = await get<{ results: Notice[]; unread_count: number }>("/community/notifications/");
      setUnread(d.unread_count); setItems(d.results);
      const fresh = d.results.filter((n) => !n.read_at);
      if (seen.current === null) { seen.current = new Set(d.results.map((n) => n.id)); return; } // first load: don't replay history
      // Remote push already alerts this device when a token is registered; only raise local alerts otherwise.
      for (const n of fresh) {
        if (seen.current.has(n.id)) continue;
        seen.current.add(n.id);
        if (!tokenRef.current && (await permissionState()) === "granted")
          await Notifications.scheduleNotificationAsync({ content: { title: n.title, body: n.message, sound: "default", data: { notification_id: n.id } }, trigger: Platform.OS === "android" ? { channelId: "default" } : null });
      }
    } catch { /* offline: keep what we have */ }
  }, [user, verified]);

  // Reset state per account and (re)register once signed in.
  useEffect(() => {
    seen.current = null; setUnread(0); setItems([]);
    if (!user) { void disablePush(tokenRef.current); tokenRef.current = null; setToken(null); return; }
    void ensureChannel(); void permissionState().then(setState);
    void enablePushIfAlreadyGranted();
    async function enablePushIfAlreadyGranted() {
      if ((await permissionState()) === "granted") { const r = await enablePush(); tokenRef.current = r.token; setToken(r.token); }
    }
  }, [user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  // Ask once per session, after sign-in, in our own words before the system prompt appears.
  const asked = useRef(false);
  const turnOnRef = useRef<() => Promise<void>>(async () => {});
  useEffect(() => {
    if (!user || asked.current || state !== "undetermined") return;
    asked.current = true;
    const t = setTimeout(() => Alert.alert("Stay in the loop", "Get a sound and banner when a project you follow posts an update or a reviewer replies.", [
      { text: "Not now", style: "cancel" },
      { text: "Turn on", onPress: () => { void turnOnRef.current(); } },
    ]), 1500);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.id, state]);

  // Poll while the app is in the foreground; refresh immediately when it returns.
  useEffect(() => {
    void refresh();
    const timer = setInterval(() => { if (AppState.currentState === "active") void refresh(); }, 25000);
    const sub = AppState.addEventListener("change", (s) => { if (s === "active") void refresh(); });
    return () => { clearInterval(timer); sub.remove(); };
  }, [refresh]);

  useEffect(() => {
    const sub = Notifications.addNotificationResponseReceivedListener(() => onOpen());
    return () => sub.remove();
  }, [onOpen]);

  const value = useMemo<Ctx>(() => ({
    unread, items, refresh, state, token,
    markAllRead: async () => { await post("/community/notifications/read-all/", {}); await refresh(); },
    turnOn: async () => { const r = await enablePush(); tokenRef.current = r.token; setToken(r.token); setState(r.state); },
  }), [unread, items, refresh, state, token]);
  turnOnRef.current = value.turnOn;
  return <NCtx.Provider value={value}>{children}</NCtx.Provider>;
}
