import { useEffect, useState } from "react";
import { mediaUrl } from "../lib/api";

type Who = { display_name?: string; email?: string; avatar_url?: string | null } | null | undefined;

/** Profile picture with a gradient-initial fallback (also used when the image fails to load). */
export function Avatar({ user, size = 38, className = "" }: { user: Who; size?: number; className?: string }) {
  const [bad, setBad] = useState(false);
  const src = user?.avatar_url ? mediaUrl(user.avatar_url) : "";
  useEffect(() => { setBad(false); }, [src]);
  const initial = (user?.display_name || user?.email || "?").trim().slice(0, 1).toUpperCase();
  return (
    <span className={`avatar ${className}`} style={{ width: size, height: size, fontSize: Math.round(size * 0.4), borderRadius: Math.round(size * 0.32) }}>
      {src && !bad ? <img src={src} alt="" onError={() => setBad(true)} draggable={false} /> : initial}
    </span>
  );
}
