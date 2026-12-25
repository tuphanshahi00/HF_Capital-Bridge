import { useState } from "react";
import { FlatList, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { patch } from "../api";
import { useNotifs } from "../push";
import { Empty, Failed, Press, Rise, Skeleton } from "../components/ui";
import { timeAgo } from "../format";
import { useSession } from "../session";
import { C, R, T } from "../theme";
import { Gate } from "./Gate";

export function Inbox() {
  const { user } = useSession();
  const nt = useNotifs();
  const [refreshing, setRefreshing] = useState(false);
  const n = { data: { results: nt.items, unread_count: nt.unread }, loading: false, error: null as string | null, refreshing, reload: async () => { setRefreshing(true); await nt.refresh(); setRefreshing(false); } };
  if (!user) return <Gate icon="bell" title="Your updates live here" text="Sign in to see replies, project updates and review decisions." />;
  const unread = n.data?.unread_count || 0;
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top"]}>
      <View style={{ padding: 16, flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
        <Text style={T.h1}>Inbox</Text>
        {unread > 0 && <Press label="Mark all read" onPress={async () => { await nt.markAllRead(); }}><Text style={{ color: C.forest, fontWeight: "700" }}>Mark all read</Text></Press>}
      </View>
      {n.loading && !n.data ? <View style={{ padding: 16, gap: 10 }}><Skeleton h={70} /><Skeleton h={70} /></View>
        : n.error && !n.data ? <Failed message={n.error} onRetry={n.reload} />
        : <FlatList data={n.data?.results || []} keyExtractor={(x) => x.id} contentContainerStyle={{ padding: 16, paddingTop: 0, gap: 10 }} refreshing={n.refreshing} onRefresh={n.reload}
            ListEmptyComponent={<Empty title="All caught up" text={user.email_verified ? "New updates will appear here." : "Verify your email to receive notifications."} />}
            renderItem={({ item, index }) => (
              <Rise i={index}>
                <Press onPress={async () => { if (!item.read_at) { await patch(`/community/notifications/${item.id}/`, { read: true }); void n.reload(); } }} style={{ backgroundColor: item.read_at ? C.white : C.mint, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, padding: 14, gap: 3 }}>
                  <View style={{ flexDirection: "row", justifyContent: "space-between" }}><Text style={[T.h3, { flex: 1 }]}>{item.title}</Text><Text style={T.small}>{timeAgo(item.created_at)}</Text></View>
                  <Text style={T.body}>{item.message}</Text>
                </Press>
              </Rise>
            )} />}
    </SafeAreaView>
  );
}
