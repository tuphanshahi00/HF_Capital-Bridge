import { useEffect, useState } from "react";
import { get, post } from "../lib/api";
import { Link } from "../lib/router";
import { useLoad } from "../lib/useLoad";

type Convo = { id: string; campaign_title: string; other_name: string; last: string; unread: number };
type Msg = { id: number; body: string; mine: boolean; created_at: string };

function Thread({ id }: { id: string }) {
  const msgs = useLoad(async () => (await get<{ results: Msg[] }>(`/messages/${id}/`)).results, [id]);
  const [text, setText] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  useEffect(() => { const t = window.setInterval(() => { if (!document.hidden) msgs.reload(); }, 5000); return () => clearInterval(t); }, [msgs.reload]);
  const send = async () => {
    if (!text.trim() || busy) return;
    setBusy(true); setError("");
    try { await post(`/messages/${id}/`, { body: text }); setText(""); msgs.reload(); }
    catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };
  return (
    <div className="grid gap-3">
      <div className="flex max-h-[55vh] flex-col-reverse overflow-y-auto">
        <div className="flex flex-col gap-2">
          {msgs.data?.map((m) => <p key={m.id} className={`m-0 max-w-[80%] whitespace-pre-wrap break-words rounded-2xl px-4 py-2 text-sm ${m.mine ? "self-end bg-forest text-white" : "self-start border border-line bg-white text-ink"}`}>{m.body}</p>)}
        </div>
      </div>
      {(error || msgs.error) && <div className="notice err">{error || msgs.error?.message}</div>}
      <div className="flex gap-2">
        <input value={text} maxLength={2000} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send()} placeholder="Write a message" aria-label="Message" className="h-11 min-w-0 flex-1 rounded-full border border-line bg-white px-4 text-sm" />
        <button type="button" className="btn btn-primary" onClick={send} disabled={busy || !text.trim()}>Send</button>
      </div>
      <p className="m-0 text-xs text-mute">For your safety, phone numbers, emails, links and social media details are blocked.</p>
    </div>
  );
}

export function Messages({ id }: { id?: string }) {
  const list = useLoad(async () => (await get<{ results: Convo[] }>("/messages/")).results, [id]);
  if (id) return <div className="grid gap-3"><Link to="/dashboard/messages" className="link-arrow">All conversations</Link><Thread key={id} id={id} /></div>;
  return (
    <div className="grid gap-2">
      {list.error && <div className="notice err">{list.error.message}</div>}
      {list.data?.length === 0 && <p className="muted">No conversations yet. Open a project and choose “Message innovator”.</p>}
      {list.data?.map((c) => <Link key={c.id} to={`/dashboard/messages/${c.id}`} className="panel list-row"><span><b>{c.other_name} · {c.campaign_title}</b><small>{c.last || "No messages yet"}</small></span>{c.unread > 0 && <b>{c.unread}</b>}</Link>)}
    </div>
  );
}
