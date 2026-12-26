import { Feather } from "@expo/vector-icons";
import { FlatList, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { get } from "../api";
import { Btn, Empty, Failed, Press, Rise, Skeleton } from "../components/ui";
import { cap, nprShort } from "../format";
import { C, R, T } from "../theme";
import { Campaign } from "../types";
import { useLoad } from "../useLoad";

const HINT: Record<string, string> = {
  draft: "Private draft. Only you can see it.",
  submitted: "Waiting for review, usually 24–48 hours.", under_review: "A reviewer is looking at it.",
  changes_requested: "The reviewer asked for changes. Tap below to read the note and fix it.",
  rejected: "Not approved. See the reviewer's reason on the website dashboard.",
  published: "Live and visible to everyone.", active: "Live and visible to everyone.",
};

export function MyProjects({ navigation }: { navigation: any }) {
  // This endpoint returns private creator data (including drafts); never persist it in AsyncStorage.
  const l = useLoad(async () => { const d = await get<Campaign[] | { results: Campaign[] }>("/campaigns/mine/"); return Array.isArray(d) ? d : d.results || []; }, []);
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <View style={{ padding: 16, flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Press onPress={() => navigation.goBack()} label="Back"><Feather name="arrow-left" size={24} color={C.ink} /></Press>
        <Text style={T.h1}>My projects</Text>
      </View>
      {l.loading && !l.data ? <View style={{ padding: 16, gap: 10 }}><Skeleton h={90} /><Skeleton h={90} /></View>
        : l.error && !l.data ? <Failed message={l.error} onRetry={l.reload} />
        : <FlatList data={l.data || []} keyExtractor={(c) => c.id} contentContainerStyle={{ padding: 16, paddingTop: 0, gap: 10 }} refreshing={l.refreshing} onRefresh={l.reload}
            ListEmptyComponent={<Empty title="No projects yet" text="Projects you create appear here with their review status." action={<View style={{ width: 200, marginTop: 8 }}><Btn title="Start a project" onPress={() => navigation.replace("NewProject")} /></View>} />}
            renderItem={({ item, index }) => (
              <Rise i={index}>
                <Press onPress={() => ["published", "active", "funded", "completed"].includes(item.status) && navigation.navigate("Campaign", { slug: item.slug, title: item.title })}
                  style={{ backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, padding: 14, gap: 6 }}>
                  <View style={{ flexDirection: "row", justifyContent: "space-between", gap: 8 }}>
                    <Text style={[T.h3, { flex: 1 }]} numberOfLines={2}>{item.title}</Text>
                    <View style={{ backgroundColor: C.mint, borderRadius: 99, paddingHorizontal: 10, paddingVertical: 3, alignSelf: "flex-start" }}><Text style={{ color: C.forest, fontWeight: "700", fontSize: 12 }}>{cap(item.status)}</Text></View>
                  </View>
                  <Text style={T.small}>{cap(item.category)} · Goal {nprShort(Number(item.goal_amount) || 0)}</Text>
                  {HINT[item.status] && <Text style={T.body}>{HINT[item.status]}</Text>}
                  {["draft", "changes_requested"].includes(item.status) && <Btn title="Finish and submit" onPress={() => navigation.navigate("FinishProject", { slug: item.slug })} />}
                </Press>
              </Rise>
            )} />}
    </SafeAreaView>
  );
}
