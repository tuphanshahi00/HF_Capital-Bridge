import { get, post, patch, del, upload } from "./api";

export type Block = { id?: string; type: string; [key: string]: unknown };
export type Status = "draft" | "in_review" | "published" | "archived";
export type Entry = {
  id: string; kind: "page" | "article"; slug: string; title: string; summary: string; body: string; blocks: Block[];
  category: string; tags: string[]; cover_id: string | null; cover_url: string | null; cover_alt?: string;
  seo_title: string; seo_description: string; status: Status; version: number; author_name: string; last_editor_name?: string;
  reading_minutes: number; published_at: string | null; created_at?: string; updated_at: string;
};
export type Asset = { id: string; title: string; alt_text: string; original_filename: string; mime_type: string; file_size: number; url: string; uploaded_by_name: string; created_at: string };
export type Revision = { version: number; note: string; author_name: string; created_at: string; snapshot: Record<string, unknown> };
export type Kind = "pages" | "articles";

export const publicPage = (slug: string) => get<Entry>(`/cms/pages/${encodeURIComponent(slug)}/`);
export const publicArticles = (params: Record<string, string> = {}) => {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v));
  return get<{ results: Entry[] }>(`/cms/articles/${q.toString() ? `?${q}` : ""}`);
};
export const publicArticle = (slug: string) => get<Entry>(`/cms/articles/${encodeURIComponent(slug)}/`);

export const manage = {
  me: () => get<{ can_edit: boolean; can_publish: boolean }>("/cms/manage/me/"),
  list: (kind: Kind, params: Record<string, string> = {}) => {
    const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v));
    return get<{ results: Entry[] }>(`/cms/manage/${kind}/${q.toString() ? `?${q}` : ""}`);
  },
  get: (kind: Kind, id: string) => get<Entry>(`/cms/manage/${kind}/${id}/`),
  create: (kind: Kind, data: Partial<Entry>) => post<Entry>(`/cms/manage/${kind}/`, data),
  update: (kind: Kind, id: string, data: Partial<Entry> & { revision_note?: string }) => patch<Entry>(`/cms/manage/${kind}/${id}/`, data),
  remove: (kind: Kind, id: string) => del(`/cms/manage/${kind}/${id}/`),
  transition: (kind: Kind, id: string, to: Status, note = "") => post<Entry>(`/cms/manage/${kind}/${id}/transition/`, { to, note }),
  revisions: (kind: Kind, id: string) => get<{ results: Revision[] }>(`/cms/manage/${kind}/${id}/revisions/`),
  restore: (kind: Kind, id: string, version: number) => post<Entry>(`/cms/manage/${kind}/${id}/revisions/${version}/restore/`, {}),
  media: () => get<{ results: Asset[] }>("/cms/manage/media/"),
  uploadMedia: (file: File, title: string, alt: string) => {
    const form = new FormData();
    form.append("file", file); form.append("title", title); form.append("alt_text", alt);
    return upload<Asset>("/cms/manage/media/", form);
  },
  updateMedia: (id: string, data: { title?: string; alt_text?: string }) => patch<Asset>(`/cms/manage/media/${id}/`, data),
  removeMedia: (id: string) => del(`/cms/manage/media/${id}/`),
};

export const BLOCK_LABELS: Record<string, string> = {
  hero: "Hero", text: "Text", stats: "Numbers", features: "Feature grid", quote: "Quote", cta: "Call to action", faq: "FAQ", image: "Image",
};

export function newBlock(type: string): Block {
  const id = crypto.randomUUID();
  switch (type) {
    case "hero": return { id, type, eyebrow: "Capital Bridge", title: "A headline that earns attention", subtitle: "One honest sentence that tells people what happens next.", cta_label: "Explore projects", cta_href: "/discover" };
    case "text": return { id, type, heading: "Section heading", body: "Write plain text here. Blank lines start a new paragraph." };
    case "stats": return { id, type, heading: "By the numbers", items: [{ label: "Projects", value: "0" }, { label: "Districts", value: "0" }] };
    case "features": return { id, type, heading: "What makes it different", items: [{ title: "Verified", text: "Every project is reviewed before it goes live.", icon: "shield" }] };
    case "quote": return { id, type, text: "A short quote that says it better than we can.", author: "Name", role: "Role" };
    case "cta": return { id, type, title: "Ready to begin?", text: "Tell us about your idea.", label: "Start a campaign", href: "/dashboard/ideas/new" };
    case "faq": return { id, type, heading: "Questions", items: [{ q: "A question?", a: "A clear answer." }] };
    default: return { id, type: "image", media_id: "", caption: "" };
  }
}
