import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { get } from "../api";
import { CampaignCard } from "../components/CampaignCard";
import { Chip, Failed, Press, Rise, Skeleton } from "../components/ui";
import { cap, nprShort } from "../format";
import { RootStack } from "../nav";
import { useSession } from "../session";
import { C, R, T } from "../theme";
import { Campaign, CATEGORIES, Stats } from "../types";
import { useLoad } from "../useLoad";

const rows = <X,>(d: X[] | { results: X[] }): X[] => (Array.isArray(d) ? d : d.results || []);

export function Home({ navigation }: { navigation: any }) {
  const root = useNavigation<NativeStackNavigationProp<RootStack>>();
  const { user } = useSession();
  const list = useLoad(async () => rows(await get<Campaign[] | { results: Campaign[] }>("/campaigns/")), [], "home-list");
  const stats = useLoad(() => get<Stats>("/campaigns/stats/"), [], "home-stats");
  const open = (c: Campaign) => root.navigate("Campaign", { slug: c.slug, title: c.title });
  const featured = (list.data || []).filter((c) => c.featured);
  const all = list.data || [];
  const s = stats.data;
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top"]}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 18, paddingBottom: 32 }} refreshControl={<RefreshControl refreshing={list.refreshing} onRefresh={() => { void list.reload(); void stats.reload(); }} tintColor={C.forest} />}>
        <Rise>
          <Text style={T.small}>{user ? `Welcome back, ${user.display_name || "friend"}` : "Welcome to Capital Bridge"}</Text>
          <Text style={[T.h1, { marginTop: 2 }]}>Find a project worth following</Text>
        </Rise>
        <Rise i={1}>
          <Press onPress={() => navigation.navigate("Discover")} label="Search projects" style={st.search}>
            <Feather name="search" size={18} color={C.mute} /><Text style={{ color: C.mute, fontSize: 15 }}>Search projects, places, causes</Text>
          </Press>
        </Rise>
        {s && s.supporters > 0 && (
          <Rise i={2} style={st.stats}>
            <LinearGradient colors={[C.forest, C.olive]} style={StyleSheet.absoluteFill} />
            {[[String(s.projects), "projects"], [String(s.supporters), "supporters"], [nprShort(Number(s.raised_npr) || 0), "raised"]].map(([v, l]) => (
              <View key={l} style={{ flex: 1 }}><Text style={{ color: C.white, fontSize: 20, fontWeight: "800" }}>{v}</Text><Text style={{ color: "#A9C7B6", fontSize: 12 }}>{l}</Text></View>
            ))}
          </Rise>
        )}
        <Rise i={2}>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
            {CATEGORIES.map((c) => <Chip key={c} label={cap(c)} onPress={() => navigation.navigate("Discover", { category: c })} />)}
          </ScrollView>
        </Rise>
        {list.loading && <><Skeleton h={250} /><Skeleton h={250} /></>}
        {list.error && !list.data && <Failed message={list.error} onRetry={list.reload} />}
        {featured.length > 0 && (
          <View style={{ gap: 10 }}>
            <Text style={T.h2}>Featured</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 12 }}>
              {featured.map((c, i) => <CampaignCard key={c.id} c={c} i={i} wide onPress={() => open(c)} />)}
            </ScrollView>
          </View>
        )}
        {all.length > 0 && <Text style={T.h2}>Latest projects</Text>}
        {all.map((c, i) => <CampaignCard key={c.id} c={c} i={i} onPress={() => open(c)} />)}
        {list.data && all.length === 0 && (
          <View style={st.ctaCard}>
            <Image source={require("../../assets/onboarding/mountains.webp")} style={StyleSheet.absoluteFill} contentFit="cover" />
            <View style={[StyleSheet.absoluteFill, { backgroundColor: "rgba(35,48,34,.7)" }]} />
            <Text style={{ color: C.white, fontSize: 20, fontWeight: "800" }}>No projects are live yet</Text>
            <Text style={{ color: "#D6E4DA", marginTop: 6 }}>Be the first to propose one. Projects are reviewed by a person before they appear here.</Text>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}
const st = StyleSheet.create({
  search: { flexDirection: "row", alignItems: "center", gap: 10, height: 50, borderRadius: R.pill, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, paddingHorizontal: 16 },
  stats: { flexDirection: "row", borderRadius: R.lg, padding: 16, overflow: "hidden" },
  ctaCard: { borderRadius: R.lg, padding: 20, overflow: "hidden", minHeight: 150, justifyContent: "flex-end" },
});
