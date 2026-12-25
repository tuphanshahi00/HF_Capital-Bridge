export type Media = { id: string; kind: "cover" | "gallery" | "video"; alt_text: string; file_url: string };
export type Campaign = {
  id: string; slug: string; title: string; short_description: string; story: string; category: string; location: string;
  beneficiary_name: string; goal_amount: string; currency: string; deadline: string | null; status: string;
  creator_name: string; featured: boolean; confirmed_amount_raised: string | null; confirmed_supporter_count: number | null;
  budget_items: { id: string; label: string; amount: string }[];
  milestones: { id: string; title: string; due_date: string | null; description: string }[];
  faqs: { id: string; question: string; answer: string }[];
  media: Media[];
};
export type User = { id: string; email: string; display_name: string; bio: string; location: string; avatar_url: string | null; email_verified: boolean };
export type Notice = { id: string; title: string; message: string; is_read?: boolean; read_at?: string | null; created_at: string };
export type Follow = { id: string; campaign_id: string; campaign_slug: string; campaign_title: string; category: string; status: string };
export type Stats = { projects: number; supporters: number; raised_npr: string | number };
export const CATEGORIES = ["education", "health", "community", "environment", "livelihood", "arts", "emergency", "technology"] as const;
