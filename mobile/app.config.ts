import type { ExpoConfig, ConfigContext } from "expo/config";

export default ({ config }: ConfigContext): ExpoConfig => {
  const apiUrl = process.env.EXPO_PUBLIC_API_URL || config.extra?.apiUrl || "";
  const isEasBuild = process.env.EAS_BUILD === "true" || Boolean(process.env.EAS_BUILD_PROFILE);
  const isSecureApi = apiUrl.startsWith("https://");

  // Preview APKs may use a local http:// server for testing. Store builds must use HTTPS.
  if (isEasBuild && process.env.EAS_BUILD_PROFILE === "production" && !isSecureApi) {
    throw new Error(
      "Configure EXPO_PUBLIC_API_URL as an HTTPS URL in the EAS build environment before creating a production build.",
    );
  }

  return {
    ...config,
    name: "Capital Bridge",
    slug: "capital-bridge",
    extra: { ...config.extra, apiUrl },
    plugins: [
      ["expo-build-properties", { android: { usesCleartextTraffic: !isSecureApi } }],
      "expo-secure-store",
      "expo-font",
      ["expo-notifications", { color: "#0A7CF0", defaultChannel: "default" }],
    ],
  };
};
