import { AnimatePresence, motion } from "framer-motion";
import { Minus, Plus, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

const VIEW = 280;
const OUT = 512;

/** Square crop with drag and zoom. Resolves with a 512×512 JPEG so uploads stay small. */
export function AvatarCropper({ file, onCancel, onSave, busy }: { file: File | null; onCancel: () => void; onSave: (f: File) => void; busy?: boolean }) {
  const [url, setUrl] = useState("");
  const [img, setImg] = useState<HTMLImageElement | null>(null);
  const [zoom, setZoom] = useState(1);
  const [off, setOff] = useState({ x: 0, y: 0 });
  const drag = useRef<{ x: number; y: number; ox: number; oy: number } | null>(null);

  useEffect(() => {
    if (!file) { setImg(null); return; }
    const u = URL.createObjectURL(file); setUrl(u); setZoom(1); setOff({ x: 0, y: 0 });
    const i = new Image(); i.onload = () => setImg(i); i.src = u;
    return () => URL.revokeObjectURL(u);
  }, [file]);

  const geo = (z: number) => {
    if (!img) return { w: VIEW, h: VIEW, mx: 0, my: 0 };
    const base = Math.max(VIEW / img.naturalWidth, VIEW / img.naturalHeight) * z;
    const w = img.naturalWidth * base, h = img.naturalHeight * base;
    return { w, h, mx: (w - VIEW) / 2, my: (h - VIEW) / 2 };
  };
  const clamp = (o: { x: number; y: number }, z: number) => { const g = geo(z); return { x: Math.max(-g.mx, Math.min(g.mx, o.x)), y: Math.max(-g.my, Math.min(g.my, o.y)) }; };
  const g = geo(zoom);
  const setZ = (z: number) => { const nz = Math.max(1, Math.min(3, z)); setZoom(nz); setOff((o) => clamp(o, nz)); };

  const save = () => {
    if (!img) return;
    const c = document.createElement("canvas"); c.width = OUT; c.height = OUT;
    const ctx = c.getContext("2d"); if (!ctx) return;
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, OUT, OUT);
    const k = OUT / VIEW;
    ctx.drawImage(img, (VIEW / 2 - g.w / 2 + off.x) * k, (VIEW / 2 - g.h / 2 + off.y) * k, g.w * k, g.h * k);
    c.toBlob((b) => { if (b) onSave(new File([b], "avatar.jpg", { type: "image/jpeg" })); }, "image/jpeg", 0.9);
  };

  return (
    <AnimatePresence>
      {file && (
        <motion.div className="crop-back" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onCancel}>
          <motion.div className="crop" role="dialog" aria-modal="true" aria-label="Adjust your photo" onClick={(e) => e.stopPropagation()}
            initial={{ y: 24, scale: 0.96, opacity: 0 }} animate={{ y: 0, scale: 1, opacity: 1 }} exit={{ y: 12, opacity: 0 }} transition={{ type: "spring", stiffness: 380, damping: 32 }}>
            <header><b>Adjust your photo</b><button className="crop-x" onClick={onCancel} aria-label="Close"><X size={16} /></button></header>
            <div className="crop-stage" style={{ width: VIEW, height: VIEW }}
              onPointerDown={(e) => { (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId); drag.current = { x: e.clientX, y: e.clientY, ox: off.x, oy: off.y }; }}
              onPointerMove={(e) => { const d = drag.current; if (d) setOff(clamp({ x: d.ox + e.clientX - d.x, y: d.oy + e.clientY - d.y }, zoom)); }}
              onPointerUp={() => { drag.current = null; }} onWheel={(e) => setZ(zoom - e.deltaY * 0.002)}>
              {img && <img src={url} alt="" draggable={false} style={{ width: g.w, height: g.h, left: VIEW / 2 - g.w / 2 + off.x, top: VIEW / 2 - g.h / 2 + off.y }} />}
              <i className="crop-ring" />
            </div>
            <div className="crop-zoom">
              <button onClick={() => setZ(zoom - 0.2)} aria-label="Zoom out"><Minus size={14} /></button>
              <input type="range" min={1} max={3} step={0.01} value={zoom} onChange={(e) => setZ(Number(e.target.value))} aria-label="Zoom" />
              <button onClick={() => setZ(zoom + 0.2)} aria-label="Zoom in"><Plus size={14} /></button>
            </div>
            <p className="crop-hint">Drag to reposition. Use the slider to zoom.</p>
            <footer><button className="btn" onClick={onCancel}>Cancel</button><button className="btn btn-primary" onClick={save} disabled={!img || busy}>{busy ? "Uploading…" : "Save photo"}</button></footer>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
