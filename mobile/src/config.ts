import Constants from "expo-constants";

/**
 * API base URL. Priority: EXPO_PUBLIC_API_URL (set in .env / EAS) -> app.json extra.apiUrl.
 * 10.0.2.2 is the Android emulator's alias for the host machine's localhost.
 * On a physical phone use your computer's LAN IP, e.g. http://192.168.1.20:8000/api/v1
 */
export const API_URL: string = (
  process.env.EXPO_PUBLIC_API_URL || (Constants.expoConfig?.extra?.apiUrl as string | undefined) || "http://10.0.2.2:8000/api/v1"
).replace(/\/+$/, "");
export const API_ORIGIN = API_URL.replace(/\/api\/v1$/, "");
export const SUPPORT_EMAIL = ""; // intentionally empty until the platform publishes one
