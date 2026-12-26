import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { useEffect, useRef, useState } from "react";
import { FlatList, KeyboardAvoidingView, Platform, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { get, post } from "../api";
import { Btn, Empty, Failed, Notice, Press, Skeleton } from "../components/ui";
import { timeAgo } from "../format";
import { C, R, T } from "../theme";
import { useLoad } from "../useLoad";
import { useRequireAuth } from "../useRequireAuth";

type Convo = { id: string; campaign_title: string; other_name: string; last: string; unread: number; updated_at: string };
type Msg = { id: number; body: string; mine: boolean; created_at: string; read: boolean };

const usePolling = (fn: () => unknown, ms: number) => {
  const ref = useRef(fn); ref.current = fn;
  useEffect(() => { const t = setInterval(() => void ref.current(), ms); return () => clearInterval(t); }, [ms]);
};

function Header({ title, sub }: { title: string; sub?: string }) {
  const nav = useNavigation<any>();
  return (
    <View style={{ padding: 16, flexDirection: "row", alignItems: "center", gap: 12 }}>
      <Press onPress={() => nav.goBack()} label="Back"><Feather name="arrow-left" size={24} color={C.ink} /></Press>
      <View style={{ flex: 1 }}><Text style={sub ? T.h3 : T.h1} numberOfLines={1}>{title}</Text>{sub ? <Text style={T.small} numberOfLines={1}>{sub}</Text> : null}</View>
    </View>
  );
}

export function Chats({ navigation }: { navigation: any }) {
  const l = useLoad(async () => (await get<{ results: Convo[] }>("/messages/")).results, []);
  usePolling(l.reload, 10000);
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <Header title="Messages" />
      {l.loading && !l.data ? <View style={{ padding: 16 }}><Skeleton h={80} /></View>
        : l.error && !l.data ? <Failed message={l.error} onRetry={l.reload} />
        : <FlatList data={l.data || []} keyExtractor={(c) => c.id} contentContainerStyle={{ padding: 16, gap: 10 }}
            ListEmptyComponent={<Empty title="No conversations yet" text="Open a project and tap Message innovator." />}
            renderItem={({ item }) => (
              <Press onPress={() => navigation.navigate("ChatThread", { id: item.id, name: item.other_name, project: item.campaign_title })}
                style={{ flexDirection: "row", gap: 12, alignItems: "center", backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, padding: 14 }}>
                <View style={{ width: 44, height: 44, borderRadius: 15, backgroundColor: C.mint, alignItems: "center", justifyContent: "center" }}><Text style={{ color: C.forest, fontWeight: "800" }}>{item.other_name.slice(0, 1).toUpperCase()}</Text></View>
                <View style={{ flex: 1 }}>
                  <View style={{ flexDirection: "row", justifyContent: "space-between", gap: 8 }}><Text style={[T.h3, { flex: 1 }]} numberOfLines={1}>{item.other_name}</Text><Text style={T.small}>{timeAgo(item.updated_at)}</Text></View>
                  <Text style={T.small} numberOfLines={1}>{item.campaign_title}</Text>
                  <Text style={[T.body, item.unread ? { fontWeight: "700", color: C.ink } : null]} numberOfLines={1}>{item.last || "No messages yet"}</Text>
                </View>
                {item.unread > 0 && <View style={{ minWidth: 22, borderRadius: 11, backgroundColor: C.forest, alignItems: "center", paddingHorizontal: 6, paddingVertical: 2 }}><Text style={{ color: C.white, fontSize: 12, fontWeight: "700" }}>{item.unread}</Text></View>}
              </Press>
            )} />}
    </SafeAreaView>
  );
}

export function ChatThread({ route }: { route: { params: { id: string; name: string; project: string } } }) {
  const { id, name, project } = route.params;
  const l = useLoad(async () => (await get<{ results: Msg[] }>(`/messages/${id}/`)).results, [id]);
  const [text, setText] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  usePolling(l.reload, 5000);
  const send = async () => {
    if (!text.trim() || busy) return;
    setBusy(true); setError("");
    try { await post(`/messages/${id}/`, { body: text.trim() }); setText(""); await l.reload(); }
    catch (e) { setError(e instanceof Error ? e.message : "Couldn't send."); }
    finally { setBusy(false); }
  };
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={{ flex: 1 }}>
        <Header title={name} sub={project} />
        {l.error && !l.data ? <Failed message={l.error} onRetry={l.reload} />
          : <FlatList inverted={!!l.data?.length} data={[...(l.data || [])].reverse()} keyExtractor={(m) => String(m.id)} contentContainerStyle={{ padding: 16, gap: 8 }}
              ListEmptyComponent={l.loading ? <Skeleton h={80} /> : <Empty title="Say hello" text="Ask your first question about the project." />}
              renderItem={({ item: m }) => (
                <View style={{ alignSelf: m.mine ? "flex-end" : "flex-start", maxWidth: "80%", backgroundColor: m.mine ? C.forest : C.white, borderRadius: R.lg, borderWidth: m.mine ? 0 : 1, borderColor: C.line, paddingHorizontal: 14, paddingVertical: 9 }}>
                  <Text style={{ color: m.mine ? C.white : C.ink, fontSize: 15 }}>{m.body}</Text>
                  <Text style={{ color: m.mine ? C.white : C.ink, opacity: 0.6, fontSize: 11, alignSelf: "flex-end" }}>{timeAgo(m.created_at)}{m.mine ? (m.read ? " · Read" : " · Sent") : ""}</Text>
                </View>
              )} />}
        <View style={{ padding: 12, gap: 8 }}>
          {error ? <Notice tone="bad">{error}</Notice> : null}
          <View style={{ flexDirection: "row", alignItems: "flex-end", gap: 8 }}>
            <TextInput value={text} onChangeText={setText} multiline maxLength={2000} placeholder="Write a message" accessibilityLabel="Message"
              style={{ flex: 1, maxHeight: 120, minHeight: 48, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, borderRadius: 24, paddingHorizontal: 16, paddingVertical: 12, color: C.ink }} />
            <Press onPress={send} label="Send message" style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: C.forest, alignItems: "center", justifyContent: "center", opacity: busy || !text.trim() ? 0.4 : 1 }}><Feather name="send" size={20} color={C.white} /></Press>
          </View>
          <Text style={T.small}>Contact details and links are blocked for your safety.</Text>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

export function MessageButton({ campaignId, title }: { campaignId: string; title: string }) {
  const { user, ensure } = useRequireAuth();
  const nav = useNavigation<any>();
  const [error, setError] = useState("");
  const open = async () => {
    if (!ensure("Sign in to message the innovator.")) return;
    if (!user?.email_verified) { setError("Verify your email to use messages."); return; }
    try { const r = await post<{ id: string }>("/messages/", { campaign_id: campaignId }); nav.navigate("ChatThread", { id: r.id, name: "Innovator", project: title }); }
    catch (e) { setError(e instanceof Error ? e.message : "Couldn't open the chat."); }
  };
  return <View style={{ gap: 6 }}><Btn title="Message innovator" kind="ghost" onPress={open} />{error ? <Notice tone="warn">{error}</Notice> : null}</View>;
}
