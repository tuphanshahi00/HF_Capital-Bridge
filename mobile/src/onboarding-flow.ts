export type LaunchRoute = "onboarding" | "welcome" | "app";

/** Resolves the first-run destination while preserving existing installations. */
export function resolveLaunchRoute(introSeen: string | null, appEntered: string | null): LaunchRoute {
  if (appEntered === "1") return "app";
  if (introSeen === "1") return "welcome";
  return "onboarding";
}
