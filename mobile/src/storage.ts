import * as SecureStore from "expo-secure-store";

/** Thin wrapper; every call is guarded because secure storage can fail on some devices. */
export async function getItem(key: string): Promise<string | null> {
  try { return await SecureStore.getItemAsync(key); } catch { return null; }
}
export async function setItem(key: string, value: string): Promise<void> {
  try { await SecureStore.setItemAsync(key, value); } catch { /* ignore */ }
}
export async function removeItem(key: string): Promise<void> {
  try { await SecureStore.deleteItemAsync(key); } catch { /* ignore */ }
}
export const KEYS = { onboarded: "cb.onboarded.v1", introSeen: "cb.intro-seen.v1" } as const;
