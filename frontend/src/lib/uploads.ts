import { useSyncExternalStore } from "react";

export type UploadItem = {
  id: number; name: string; preview: string; loaded: number; total: number;
  state: "uploading" | "processing" | "done" | "error"; error: string; cancel: () => void;
};

let items: UploadItem[] = [];
let nextId = 0;
const listeners = new Set<() => void>();
const emit = (next: UploadItem[]) => { items = next; listeners.forEach((l) => l()); };
const subscribe = (l: () => void) => { listeners.add(l); return () => { listeners.delete(l); }; };

export const useUploads = () => useSyncExternalStore(subscribe, () => items);

export function addUpload(file: File, cancel: () => void): number {
  const id = ++nextId;
  const preview = file.type.startsWith("image/") ? URL.createObjectURL(file) : "";
  emit([...items, { id, name: file.name, preview, loaded: 0, total: file.size, state: "uploading", error: "", cancel }]);
  return id;
}
export const updateUpload = (id: number, patch: Partial<UploadItem>) =>
  emit(items.map((i) => (i.id === id ? { ...i, ...patch } : i)));
export function dismissUpload(id: number) {
  const item = items.find((i) => i.id === id);
  if (!item) return;
  if (item.preview) URL.revokeObjectURL(item.preview);
  emit(items.filter((i) => i.id !== id));
}
