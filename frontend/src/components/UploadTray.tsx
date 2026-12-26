import { AlertCircle, CheckCircle2, FileText, X } from "lucide-react";
import { dismissUpload, useUploads } from "../lib/uploads";

export function UploadTray() {
  const items = useUploads();
  if (!items.length) return null;
  return (
    <section className="up-tray" aria-label="Uploads" data-lenis-prevent>
      {items.map((u) => {
        const pct = u.state === "done" ? 100 : u.total ? Math.min(99, Math.round((u.loaded / u.total) * 100)) : 0;
        const busy = u.state === "uploading" || u.state === "processing";
        return (
          <div key={u.id} className={`up-row ${u.state}`}>
            <span className="up-thumb">{u.preview ? <img src={u.preview} alt="" /> : <FileText size={18} />}</span>
            <div className="up-body">
              <b>{u.name}</b>
              <small role="status">
                {u.state === "uploading" && `Uploading ${pct}% of ${(u.total / 1048576).toFixed(1)} MB`}
                {u.state === "processing" && "Sent. Server is saving it…"}
                {u.state === "done" && "Uploaded"}
                {u.state === "error" && u.error}
              </small>
              <div className="up-bar" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}><i style={{ width: `${pct}%` }} /></div>
            </div>
            {u.state === "done" ? <CheckCircle2 size={18} /> : u.state === "error" ? <AlertCircle size={18} /> : null}
            {u.state !== "done" && <button type="button" aria-label={busy ? `Cancel ${u.name}` : `Dismiss ${u.name}`} onClick={() => (busy ? u.cancel() : dismissUpload(u.id))}><X size={15} /></button>}
          </div>
        );
      })}
    </section>
  );
}
