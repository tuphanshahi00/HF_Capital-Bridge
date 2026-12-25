import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { FlatList, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { del, get } from "../api";
import { Btn, Empty, Failed, Press, Rise, Skeleton } from "../components/ui";
import { cap } from "../format";
import { RootStack } from "../nav";
import { useSession } from "../session";
import { C, R, T } from "../theme";
import { Follow } from "../types";
import { useLoad } from "../useLoad";
import { Gate } from "./Gate";

export function Following({ navigation }: { navigation: any }) {
  const { user } = useSession();
  const root = useNavigation<NativeStackNavigationProp<RootStack>>();
  const f = useLoad(async () => (user ? (await get<{ results: Follow[] }>("/community/follows/")).results : []), [user?.id]);
  if (!user) return <Gate icon="bookmark" title="Keep track of projects" text="Sign in to follow projects and see them all in one place." />;
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top"]}>
      <Text style={[T.h1, { padding: 16 }]}>Following</Text>
      {f.loading && !f.data ? <View style={{ padding: 16, gap: 10 }}><Skeleton h={70} /><Skeleton h={70} /></View>
        : f.error && !f.data ? <Failed message={f.error} onRetry={f.reload} />
        : <FlatList data={f.data || []} keyExtractor={(x) => x.id} contentContainerStyle={{ padding: 16, paddingTop: 0, gap: 10 }} refreshing={f.refreshing} onRefresh={f.reload}
            ListEmptyComponent={<Empty title="You're not following anything yet" text="Open a project and tap Follow." action={<View style={{ width: 180, marginTop: 8 }}><Btn title="Discover projects" onPress={() => navigation.navigate("Discover")} /></View>} />}
            renderItem={({ item, index }) => (
              <Rise i={index}>
                <Press onPress={() => root.navigate("Campaign", { slug: item.campaign_slug, title: item.campaign_title })} style={{ backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, padding: 14, flexDirection: "row", alignItems: "center", gap: 10 }}>
                  <View style={{ flex: 1 }}><Text style={T.h3} numberOfLines={2}>{item.campaign_title}</Text><Text style={T.small}>{cap(item.category)} · {cap(item.status)}</Text></View>
                  <Press onPress={async () => { try { await del(`/community/follows/?campaign_id=${item.campaign_id}`); } finally { void f.reload(); } }} label="Unfollow"><Text style={{ color: C.danger, fontWeight: "700" }}>Unfollow</Text></Press>
                </Press>
              </Rise>
            )} />}
    </SafeAreaView>
  );
}
