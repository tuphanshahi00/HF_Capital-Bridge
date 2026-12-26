import Constants from "expo-constants";

const configuredUrl = process.env.EXPO_PUBLIC_API_URL
  || (Constants.expoConfig?.extra?.apiUrl as string | undefined)
  || (__DEV__ ? "http://10.0.2.2:8000/api/v1" : "");

if (!configuredUrl) {
  throw new Error("EXPO_PUBLIC_API_URL must be configured for non-development builds.");
}

let parsedApiUrl: URL;
try {
  parsedApiUrl = new URL(configuredUrl);
} catch {
  throw new Error("EXPO_PUBLIC_API_URL must be a valid absolute HTTP(S) URL.");
}
if (parsedApiUrl.protocol !== "https:" && !__DEV__) {
  throw new Error("Capital Bridge production mobile builds require an HTTPS API URL.");
}
if (parsedApiUrl.protocol !== "https:" && parsedApiUrl.protocol !== "http:") {
  throw new Error("EXPO_PUBLIC_API_URL must use HTTP or HTTPS.");
}

export const API_URL = configuredUrl.replace(/\/+$/, "");
export const API_ORIGIN = API_URL.replace(/\/api\/v1$/i, "");
export const SUPPORT_EMAIL = ""; // Intentionally empty until the platform publishes one.
