import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { LinearGradient } from "expo-linear-gradient";
import { RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { get } from "../api";
import { CampaignCard } from "../components/CampaignCard";
import { Chip, Failed, Press, Rise, Skeleton } from "../components/ui";
import { cap, formatMoneyShort } from "../format";
import { RootStack } from "../nav";
import { useSession } from "../session";
import { C, R, T } from "../theme";
import { Campaign, CATEGORIES, Stats } from "../types";
import { useLoad } from "../useLoad";
import { campaignRows } from "../discovery";

export function Home({ navigation }: { navigation: any }) {
  const root = useNavigation<NativeStackNavigationProp<RootStack>>();
  const { user } = useSession();
  const list = useLoad(async () => campaignRows(await get<Campaign[] | { results?: Campaign[] }>("/campaigns/")), [], "home-list");
  const stats = useLoad(() => get<Stats>("/campaigns/stats/"), [], "home-stats");
  const open = (campaign: Campaign) => root.navigate("Campaign", { slug: campaign.slug, title: campaign.title });
  const all = list.data || [];
  const featured = all.filter((campaign) => campaign.featured);
  const latest = all.filter((campaign) => !campaign.featured).slice(0, 5);
  const summary = stats.data;
  const hasPlatformActivity = !!summary && summary.projects > 0;

  return (
    <SafeAreaView style={styles.screen} edges={["top"]}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={list.refreshing || stats.refreshing}
            onRefresh={() => { void list.reload(); void stats.reload(); }}
            tintColor={C.blue}
          />
        }
      >
        <Rise>
          <View style={styles.topline}>
            <View style={styles.brandMark}><Feather name="git-merge" size={17} color={C.white} /></View>
            <Text style={styles.brandName}>CAPITAL BRIDGE</Text>
            <View style={{ flex: 1 }} />
            {user ? (
              <View style={styles.signedInPill}>
                <View style={styles.onlineDot} />
                <Text style={styles.signedInText}>Signed in</Text>
              </View>
            ) : (
              <Text style={styles.guestLabel}>Explore as guest</Text>
            )}
          </View>
        </Rise>

        <Rise i={1}>
          <LinearGradient colors={[C.navy, "#0B3976", C.blueDeep]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.hero}>
            <View style={styles.heroOrbOne} />
            <View style={styles.heroOrbTwo} />
            <View style={styles.heroContent}>
              <Text style={styles.eyebrow}>{user ? `WELCOME BACK, ${user.display_name || "FRIEND"}` : "IDEAS NEED A BRIDGE"}</Text>
              <Text style={styles.heroTitle}>Discover projects.{"\n"}Follow real progress.</Text>
              <Text style={styles.heroBody}>Explore community-led ideas and keep up with the work behind them.</Text>
              <Press onPress={() => navigation.navigate("Discover")} label="Explore projects" style={styles.heroButton}>
                <Text style={styles.heroButtonText}>Explore projects</Text>
                <Feather name="arrow-up-right" size={17} color={C.navy} />
              </Press>
            </View>
            <View style={styles.heroArtwork}>
              <View style={styles.heroRingOuter} />
              <View style={styles.heroRingInner} />
              <View style={styles.heroCore}><Feather name="git-merge" size={30} color={C.white} /></View>
              <View style={styles.heroSpark}><Feather name="plus" size={15} color={C.navy} /></View>
            </View>
          </LinearGradient>
        </Rise>

        {user ? (
          <Rise i={2}>
            <Press onPress={() => navigation.navigate("Following")} label="Open your creator and backer workspace" style={{ minHeight: 76, backgroundColor: C.white, borderColor: C.line, borderWidth: 1, borderRadius: R.xl, paddingHorizontal: 15, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 }}>
              <View style={{ width: 44, height: 44, borderRadius: 14, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" }}><Feather name="layers" size={19} color={C.blueDeep} /></View>
              <View style={{ flex: 1, gap: 2 }}><Text style={{ color: C.ink, fontWeight: "800", fontSize: 14 }}>Your workspace</Text><Text style={T.caption}>Switch between creator and backer tools.</Text></View>
              <Feather name="arrow-up-right" size={18} color={C.blueDeep} />
            </Press>
          </Rise>
        ) : null}

        <Rise i={2}>
          <Press onPress={() => navigation.navigate("Discover")} label="Search public projects" style={styles.search}>
            <Feather name="search" size={19} color={C.textSecondary} />
            <Text style={styles.searchPlaceholder}>Search projects or causes</Text>
            <View style={styles.searchTrailing}><Feather name="sliders" size={16} color={C.blueDeep} /></View>
          </Press>
        </Rise>

        <Rise i={3}>
          <View style={styles.sectionHeading}>
            <View style={{ flex: 1, gap: 2 }}>
              <Text style={T.h2}>Explore by cause</Text>
              <Text style={T.small}>Find work that matters to you.</Text>
            </View>
            <Press onPress={() => navigation.navigate("Discover")} label="View all causes">
              <Text style={styles.linkText}>View all</Text>
            </Press>
          </View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.categoryRow}>
            {CATEGORIES.map((category) => (
              <Chip key={category} label={cap(category)} onPress={() => navigation.navigate("Discover", { category })} />
            ))}
          </ScrollView>
        </Rise>

        {hasPlatformActivity && (
          <Rise i={2}>
            <View style={styles.activityCard}>
              <View style={styles.activityTop}>
                <View style={styles.activityIcon}><Feather name="activity" size={16} color={C.blueDeep} /></View>
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={styles.activityTitle}>Platform activity</Text>
                  <Text style={styles.activityCaption}>Confirmed public campaign records</Text>
                </View>
              </View>
              <View style={styles.activityStats}>
                <Metric value={String(summary!.projects)} label="Public projects" />
                <Metric value={String(summary!.supporters)} label="Supporters" />
                <Metric value={formatMoneyShort(Number(summary!.raised_npr) || 0, "NPR")} label="Confirmed raised" />
              </View>
            </View>
          </Rise>
        )}

        {list.loading && !list.data && (
          <View style={{ gap: 12 }}><Skeleton h={228} /><Skeleton h={228} /></View>
        )}
        {list.error && !list.data && <Failed message={list.error} onRetry={list.reload} />}

        {featured.length > 0 && (
          <Rise i={1}>
            <View style={styles.sectionHeading}>
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={T.h2}>Featured projects</Text>
                <Text style={T.small}>Selected for the community to discover.</Text>
              </View>
              <Press onPress={() => navigation.navigate("Discover")} label="See all projects">
                <Text style={styles.linkText}>See all</Text>
              </Press>
            </View>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.featuredRow}>
              {featured.map((campaign, index) => (
                <CampaignCard key={campaign.id} c={campaign} i={index} wide onPress={() => open(campaign)} />
              ))}
            </ScrollView>
          </Rise>
        )}

        <Rise i={2}>
          <View style={styles.sectionHeading}>
            <View style={{ flex: 1, gap: 2 }}>
              <Text style={T.h2}>Recently published</Text>
              <Text style={T.small}>Public projects available to explore.</Text>
            </View>
            <Press onPress={() => navigation.navigate("Discover")} label="Explore all projects">
              <Text style={styles.linkText}>Explore all</Text>
            </Press>
          </View>
          {latest.map((campaign, index) => (
            <CampaignCard key={campaign.id} c={campaign} i={index} onPress={() => open(campaign)} />
          ))}
          {list.data && all.length > 0 && latest.length === 0 ? (
            <Text style={styles.allFeaturedNote}>All current public projects are featured. Explore the full collection to see them together.</Text>
          ) : null}
          {list.data && all.length === 0 && (
            <View style={styles.emptyCard}>
              <View style={styles.emptyIcon}><Feather name="compass" size={24} color={C.blueDeep} /></View>
              <Text style={T.h3}>New projects are on the way</Text>
              <Text style={[T.small, { textAlign: "center" }]}>Published projects appear here. Check back soon or explore another cause.</Text>
              <Press onPress={() => navigation.navigate("Discover")} label="Browse project discovery" style={styles.emptyAction}>
                <Text style={styles.emptyActionText}>Browse discovery</Text>
                <Feather name="arrow-right" size={15} color={C.blueDeep} />
              </Press>
            </View>
          )}
          {all.length > 0 && (
            <Press onPress={() => navigation.navigate("Discover")} label="View all published projects" style={styles.viewAllButton}>
              <Text style={styles.viewAllText}>View all projects</Text>
              <Feather name="arrow-right" size={16} color={C.blueDeep} />
            </Press>
          )}
        </Rise>
      </ScrollView>
    </SafeAreaView>
  );
}

function Metric({ value, label }: { value: string; label: string }) {
  return (
    <View style={styles.metric}>
      <Text numberOfLines={1} adjustsFontSizeToFit style={styles.metricValue}>{value}</Text>
      <Text style={styles.metricLabel}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: C.canvas },
  content: { padding: 18, paddingBottom: 36, gap: 20 },
  topline: { flexDirection: "row", alignItems: "center", gap: 9, minHeight: 36 },
  brandMark: { width: 30, height: 30, borderRadius: 10, backgroundColor: C.navy, alignItems: "center", justifyContent: "center" },
  brandName: { color: C.navy, fontSize: 12, fontWeight: "900", letterSpacing: 1.4 },
  guestLabel: { color: C.textSecondary, fontSize: 12, fontWeight: "600" },
  signedInPill: { flexDirection: "row", alignItems: "center", gap: 6, backgroundColor: C.statusSuccessBackground, borderRadius: R.pill, paddingHorizontal: 10, paddingVertical: 6 },
  onlineDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: C.success },
  signedInText: { color: C.success, fontSize: 11, fontWeight: "700" },
  hero: { minHeight: 248, borderRadius: 26, padding: 22, overflow: "hidden", justifyContent: "center" },
  heroContent: { maxWidth: "78%", zIndex: 2, gap: 10 },
  eyebrow: { color: "#B7D8FF", letterSpacing: 1.35, fontSize: 10, fontWeight: "800" },
  heroTitle: { color: C.white, fontSize: 27, lineHeight: 33, fontWeight: "800", letterSpacing: -0.55 },
  heroBody: { color: "#D9E9FF", fontSize: 13, lineHeight: 19, maxWidth: 248 },
  heroButton: { alignSelf: "flex-start", marginTop: 4, minHeight: 44, borderRadius: R.pill, backgroundColor: C.white, paddingHorizontal: 16, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 9 },
  heroButtonText: { color: C.navy, fontWeight: "800", fontSize: 13 },
  heroOrbOne: { position: "absolute", width: 210, height: 210, borderRadius: 105, backgroundColor: "rgba(18,180,255,.12)", right: -88, top: -88 },
  heroOrbTwo: { position: "absolute", width: 160, height: 160, borderRadius: 80, borderWidth: 1, borderColor: "rgba(255,255,255,.12)", right: -42, bottom: -84 },
  heroArtwork: { position: "absolute", right: 12, top: 50, width: 112, height: 132, alignItems: "center", justifyContent: "center" },
  heroRingOuter: { position: "absolute", width: 106, height: 106, borderRadius: 53, borderWidth: 1.5, borderColor: "rgba(255,255,255,.26)" },
  heroRingInner: { position: "absolute", width: 76, height: 76, borderRadius: 38, borderWidth: 1, borderColor: "rgba(18,180,255,.7)" },
  heroCore: { width: 54, height: 54, borderRadius: 19, backgroundColor: "rgba(255,255,255,.16)", borderWidth: 1, borderColor: "rgba(255,255,255,.4)", alignItems: "center", justifyContent: "center" },
  heroSpark: { position: "absolute", top: 8, right: 5, width: 25, height: 25, borderRadius: 13, backgroundColor: C.cyan, alignItems: "center", justifyContent: "center" },
  search: { minHeight: 54, borderRadius: R.pill, borderWidth: 1, borderColor: C.border, backgroundColor: C.white, paddingLeft: 17, paddingRight: 8, flexDirection: "row", alignItems: "center", gap: 11 },
  searchPlaceholder: { color: C.textSecondary, fontSize: 14, flex: 1 },
  searchTrailing: { width: 38, height: 38, borderRadius: 19, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" },
  sectionHeading: { flexDirection: "row", alignItems: "center", gap: 12, marginBottom: 2 },
  linkText: { color: C.blueDeep, fontWeight: "800", fontSize: 12.5 },
  categoryRow: { gap: 8, paddingRight: 10 },
  activityCard: { borderRadius: R.xl, backgroundColor: C.white, borderWidth: 1, borderColor: C.border, padding: 16, gap: 14 },
  activityTop: { flexDirection: "row", alignItems: "center", gap: 10 },
  activityIcon: { width: 34, height: 34, borderRadius: 12, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" },
  activityTitle: { color: C.ink, fontSize: 14, fontWeight: "800" },
  activityCaption: { color: C.textSecondary, fontSize: 11.5 },
  activityStats: { flexDirection: "row", gap: 10 },
  metric: { flex: 1, gap: 4 },
  metricValue: { color: C.navy, fontSize: 16, fontWeight: "900" },
  metricLabel: { color: C.textSecondary, fontSize: 10.5, lineHeight: 14 },
  featuredRow: { gap: 12, paddingRight: 12 },
  emptyCard: { backgroundColor: C.white, borderWidth: 1, borderColor: C.border, borderRadius: R.xl, padding: 24, alignItems: "center", gap: 10 },
  emptyIcon: { width: 54, height: 54, borderRadius: 18, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" },
  emptyAction: { marginTop: 4, minHeight: 44, flexDirection: "row", alignItems: "center", gap: 8, paddingHorizontal: 14, borderRadius: R.pill, backgroundColor: C.statusInfoBackground },
  emptyActionText: { color: C.blueDeep, fontWeight: "800", fontSize: 13 },
  allFeaturedNote: { color: C.textSecondary, fontSize: 12, lineHeight: 18, paddingVertical: 4 },
  viewAllButton: { minHeight: 48, borderRadius: R.pill, borderWidth: 1, borderColor: C.border, backgroundColor: C.white, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8 },
  viewAllText: { color: C.blueDeep, fontWeight: "800", fontSize: 13 },
});
