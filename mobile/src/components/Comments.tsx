import { useState } from "react";
import { Text, View } from "react-native";
import { get, post } from "../api";
import { useToast } from "../toast";
import { C, R, T } from "../theme";
import { timeAgo } from "../format";
import { useLoad } from "../useLoad";
import { useRequireAuth } from "../useRequireAuth";
import { Btn, Field, Notice } from "./ui";

type Comment = { id: string; author_name: string; body: string; created_at: string; parent_id: string | null; status: string };

export function Comments({ slug }: { slug: string }) {
  const { user, ensure } = useRequireAuth();
  const toast = useToast();
  const c = useLoad(async () => (await get<{ results: Comment[] }>(`/community/campaigns/${encodeURIComponent(slug)}/comments/`)).results, [slug]);
  const [body, setBody] = useState(""); const [busy, setBusy] = useState(false);
  const send = async () => {
    if (!ensure("Sign in to join the discussion.")) return;
    if (!user?.email_verified) { toast("Verify your email to comment.", "bad"); return; }
    setBusy(true);
    try { await post(`/community/campaigns/${encodeURIComponent(slug)}/comments/`, { body: body.trim() }); setBody(""); await c.reload(); toast("Comment posted.", "ok"); }
    catch (e) { toast(e instanceof Error ? e.message : "Couldn't post.", "bad"); } finally { setBusy(false); }
  };
  const list = c.data || [];
  return (
    <View style={{ gap: 12 }}>
      <Text style={T.h2}>Discussion{list.length ? ` (${list.length})` : ""}</Text>
      {list.map((m) => (
        <View key={m.id} style={{ backgroundColor: C.white, borderRadius: R.md, borderWidth: 1, borderColor: C.line, padding: 12, gap: 3, marginLeft: m.parent_id ? 18 : 0 }}>
          <View style={{ flexDirection: "row", justifyContent: "space-between" }}><Text style={{ fontWeight: "700", color: C.ink }}>{m.author_name}</Text><Text style={T.small}>{timeAgo(m.created_at)}</Text></View>
          <Text style={T.body}>{m.body}</Text>
        </View>
      ))}
      {!c.loading && list.length === 0 && !c.error && <Text style={T.small}>No comments yet. Start the conversation.</Text>}
      {c.error && !c.data && <Notice tone="warn">Couldn't load the discussion. Pull down to retry.</Notice>}
      <Field label={user ? "Add a comment" : "Sign in to comment"} value={body} onChangeText={setBody} multiline maxLength={1000} placeholder="Ask a question or share encouragement" />
      <Btn title={user ? "Post comment" : "Sign in to comment"} kind="ghost" loading={busy} disabled={user ? body.trim().length < 2 : false} onPress={send} />
    </View>
  );
}
