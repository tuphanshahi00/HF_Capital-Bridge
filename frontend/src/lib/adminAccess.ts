/** UI navigation mirrors the API's staff-role scopes. API permissions remain authoritative. */
export type AdminSection = "overview" | "review" | "kyc" | "ideas" | "users" | "reports" | "payments" | "support" | "audit" | "organizations" | "creators" | "feedback";

const SECTION_ROLES: Record<Exclude<AdminSection, "overview">, readonly string[]> = {
  review: ["administrator", "verification_reviewer"],
  kyc: ["administrator", "verification_reviewer"],
  ideas: ["administrator", "verification_reviewer", "moderator"],
  users: ["administrator", "support"],
  reports: ["administrator", "verification_reviewer", "moderator"],
  payments: ["administrator", "finance_reviewer"],
  support: ["administrator", "support"],
  audit: ["administrator", "security_admin"],
  organizations: ["administrator", "verification_reviewer"],
  creators: ["administrator", "verification_reviewer"],
  feedback: ["administrator", "support"],
};

export function canAccessAdminSection(
  section: string,
  roles: readonly string[],
  isSuperuser = false,
): boolean {
  if (isSuperuser) return true;
  if (section === "overview") return roles.length > 0;
  if (!(section in SECTION_ROLES)) return false;
  return SECTION_ROLES[section as Exclude<AdminSection, "overview">].some((role) => roles.includes(role));
}
