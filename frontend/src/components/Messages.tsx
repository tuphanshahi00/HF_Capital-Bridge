import { ArrowLeft, Check, CheckCheck, MessageSquare, Search, SendHorizontal, ShieldCheck } from "lucide-react";
import { Fragment, useEffect, useRef, useState } from "react";
import { get, post } from "../lib/api";
import { Link } from "../lib/router";
import { useLoad } from "../lib/useLoad";
import { Avatar } from "./Avatar";

type Convo = { id: string; campaign_title: string; campaign_slug: string; other_name: string; last: string; unread: number; updated_at: string };
type Msg = { id: number; body: string; mine: boolean; created_at: string; read: boolean };

const time = (v: string) => new Date(v).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const day = (v: string) => {
  const d = new Date(v).toDateString(), now = new Date();
  if (d === now.toDateString()) return "Today";
  if (d === new Date(now.getTime() - 86400_000).toDateString()) return "Yesterday";
  return new Date(v).toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" });
};

function usePolling(reload: () => void, ms: number) {
  useEffect(() => { const t = window.setInterval(() => { if (!document.hidden) reload(); }, ms); return () => clearInterval(t); }, [reload, ms]);
}

function Thread({ id, convo, onChange }: { id: string; convo?: Convo; onChange: () => void }) {
  const msgs = useLoad(async () => (await get<{ results: Msg[] }>(`/messages/${id}/`)).results, [id]);
  const [text, setText] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const lastId = msgs.data?.[msgs.data.length - 1]?.id;
  usePolling(msgs.reload, 5000);
  useEffect(() => { const el = box.current; if (el) el.scrollTop = el.scrollHeight; }, [lastId]);

  const send = async () => {
    if (!text.trim() || busy) return;
    setBusy(true); setError("");
    try { await post(`/messages/${id}/`, { body: text }); setText(""); msgs.reload(); onChange(); }
    catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  };

  return (
    <section className="flex min-h-0 min-w-0 flex-col" aria-label="Conversation">
      <header className="flex items-center gap-3 border-b border-line px-4 py-3">
        <Link to="/dashboard/messages" className="grid h-9 w-9 place-items-center rounded-full text-ink md:hidden" aria-label="All conversations"><ArrowLeft size={18} /></Link>
        <Avatar user={{ display_name: convo?.other_name || "?" }} />
        <div className="min-w-0">
          <b className="block truncate text-sm text-ink">{convo?.other_name || "Conversation"}</b>
          {convo && <Link to={`/campaign/${convo.campaign_slug}`} className="block truncate text-xs text-forest">{convo.campaign_title}</Link>}
        </div>
      </header>
      <div ref={box} className="min-h-0 flex-1 overflow-y-auto bg-[var(--bg-surface-muted)] px-4 py-3" role="log">
        {msgs.loading && <div className="skeleton" style={{ height: 120 }} />}
        {msgs.data?.length === 0 && <p className="mt-10 text-center text-sm text-mute">Say hello and ask your first question about the project.</p>}
        {msgs.data?.map((m, i) => {
          const prev = msgs.data![i - 1];
          const newDay = !prev || day(prev.created_at) !== day(m.created_at);
          const grouped = !newDay && prev.mine === m.mine;
          return (
            <Fragment key={m.id}>
              {newDay && <p className="my-3 text-center text-xs font-semibold text-mute">{day(m.created_at)}</p>}
              <div className={`flex ${m.mine ? "justify-end" : "justify-start"} ${grouped ? "mt-1" : "mt-3"}`}>
                <div className={`max-w-[78%] rounded-2xl px-3.5 py-2 text-sm shadow-sm ${m.mine ? "rounded-br-md bg-forest text-white" : "rounded-bl-md border border-line bg-white text-ink"}`}>
                  <p className="m-0 whitespace-pre-wrap break-words">{m.body}</p>
                  <span className={`mt-0.5 flex items-center justify-end gap-1 text-[11px] ${m.mine ? "text-white/75" : "text-mute"}`}>
                    {time(m.created_at)}
                    {m.mine && (m.read ? <CheckCheck size={13} aria-label="Read" /> : <Check size={13} aria-label="Sent" />)}
                  </span>
                </div>
              </div>
            </Fragment>
          );
        })}
      </div>
      <footer className="grid gap-2 border-t border-line p-3">
        {(error || msgs.error) && <div className="notice err" role="alert">{error || msgs.error?.message}</div>}
        <div className="flex items-end gap-2">
          <textarea value={text} rows={Math.min(4, text.split("\n").length)} maxLength={2000} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); void send(); } }}
            placeholder="Write a message" aria-label="Message" className="min-h-11 min-w-0 flex-1 resize-none rounded-3xl border border-line bg-white px-4 py-2.5 text-sm" />
          <button type="button" onClick={send} disabled={busy || !text.trim()} aria-label="Send message" className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-forest text-white disabled:opacity-40"><SendHorizontal size={18} /></button>
        </div>
        <p className="m-0 flex items-center gap-1.5 text-xs text-mute"><ShieldCheck size={13} /> Phone numbers, emails, links and social handles are blocked for your safety.{text.length > 1800 && <span className="ml-auto tabular-nums">{text.length}/2000</span>}</p>
      </footer>
    </section>
  );
}

export function Messages({ id }: { id?: string }) {
  const list = useLoad(async () => (await get<{ results: Convo[] }>("/messages/")).results, [id]);
  const [q, setQ] = useState("");
  usePolling(list.reload, 10000);
  const rows = (list.data || []).filter((c) => `${c.other_name} ${c.campaign_title}`.toLowerCase().includes(q.trim().toLowerCase()));

  return (
    <div className="grid h-[calc(100dvh-220px)] min-h-[440px] grid-rows-[minmax(0,1fr)] overflow-hidden rounded-3xl border border-line bg-white md:grid-cols-[300px_minmax(0,1fr)]">
      <aside className={`min-h-0 flex-col border-line md:flex md:border-r ${id ? "hidden" : "flex"}`}>
        <label className="m-3 flex h-10 items-center gap-2 rounded-full border border-line px-3 text-mute">
          <Search size={15} />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search conversations" aria-label="Search conversations" className="min-w-0 flex-1 border-0 bg-transparent text-sm text-ink outline-none" />
        </label>
        <nav className="min-h-0 flex-1 overflow-y-auto" aria-label="Conversations">
          {list.loading && <div className="skeleton m-3" style={{ height: 160 }} />}
          {list.error && <div className="notice err m-3">{list.error.message}</div>}
          {list.data?.length === 0 && <p className="px-4 text-sm text-mute">No conversations yet. Open a project and choose “Message innovator”.</p>}
          {!!list.data?.length && !rows.length && <p className="px-4 text-sm text-mute">No matches.</p>}
          {rows.map((c) => {
            const unread = c.id === id ? 0 : c.unread;
            return (
              <Link key={c.id} to={`/dashboard/messages/${c.id}`} className={`flex items-center gap-3 border-t border-line px-4 py-3 ${c.id === id ? "bg-[var(--accent-mint-soft)]" : "hover:bg-[var(--bg-surface-muted)]"}`}>
                <Avatar user={{ display_name: c.other_name }} />
                <span className="min-w-0 flex-1">
                  <span className="flex justify-between gap-2"><b className="truncate text-sm text-ink">{c.other_name}</b><small className="shrink-0 text-[11px] text-mute">{day(c.updated_at) === "Today" ? time(c.updated_at) : day(c.updated_at)}</small></span>
                  <small className="block truncate text-xs text-forest">{c.campaign_title}</small>
                  <span className="flex justify-between gap-2"><small className={`truncate text-xs ${unread ? "font-semibold text-ink" : "text-mute"}`}>{c.last || "No messages yet"}</small>{unread > 0 && <span className="grid h-5 min-w-5 shrink-0 place-items-center rounded-full bg-forest px-1 text-[11px] font-bold text-white">{unread}</span>}</span>
                </span>
              </Link>
            );
          })}
        </nav>
      </aside>
      {id ? <Thread key={id} id={id} convo={list.data?.find((c) => c.id === id)} onChange={list.reload} />
        : <div className="hidden place-content-center justify-items-center gap-2 bg-[var(--bg-surface-muted)] text-mute md:grid"><MessageSquare size={28} /><p className="m-0 text-sm">Select a conversation to start chatting</p></div>}
    </div>
  );
}
