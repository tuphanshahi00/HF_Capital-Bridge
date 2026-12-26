export type Media = { id: string; kind: "cover" | "gallery" | "video"; alt_text: string; file_url: string };
export type CampaignRewardTier = {
  id: string; title: string; description: string; amount: string; quantity_limit: number | null;
  estimated_delivery: string; requires_shipping: boolean; is_active?: boolean;
  add_ons?: { id: string; title: string; description: string; amount: string }[];
};
export type CampaignUpdate = { id: string; title: string; body: string; is_public: boolean; created_at: string; updated_at: string };
export type Campaign = {
  id: string; slug: string; title: string; short_description: string; story: string; category: string; country: string; location: string;
  beneficiary_name: string; beneficiary_relationship?: string; goal_amount: string; currency: string; deadline: string | null; status: string;
  campaign_model: "donation" | "reward" | "equity" | "lending" | string; payment_eligibility?: "disabled" | "pending" | "enabled" | string;
  identity_verification_status?: string; beneficiary_verification_status?: string; campaign_verification_status?: string;
  creator_name: string; featured: boolean; created_at?: string; updated_at?: string; published_at?: string | null;
  confirmed_amount_raised: string | null; confirmed_supporter_count: number | null;
  budget_items: { id: string; label: string; amount: string; details?: string }[];
  milestones: { id: string; title: string; due_date: string | null; description: string }[];
  faqs: { id: string; question: string; answer: string }[];
  reward_tiers?: CampaignRewardTier[];
  media: Media[];
};
export type User = { id: string; email: string; display_name: string; bio: string; location: string; website: string; avatar_url: string | null; email_verified: boolean };
export type Notice = { id: string; title: string; message: string; is_read?: boolean; read_at?: string | null; created_at: string };
export type Follow = { id: string; campaign_id: string; campaign_slug: string; campaign_title: string; category: string; status: string };
export type Stats = { projects: number; supporters: number; raised_npr: string | number };
export const CATEGORIES = ["education", "health", "community", "environment", "livelihood", "arts", "emergency", "technology"] as const;
