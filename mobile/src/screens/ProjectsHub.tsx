import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useMemo, useState } from "react";
import { Alert, RefreshControl, ScrollView, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { get } from "../api";
import { Btn, Empty, Failed, Notice, Press, Rise, Skeleton } from "../components/ui";
import { cap, formatMoneyShort, progressOf } from "../format";
import { RootStack } from "../nav";
import { useSession } from "../session";
import { C, R, T } from "../theme";
import { Campaign, Follow, User } from "../types";
import { useLoad } from "../useLoad";
import {
  confirmedContributionRows,
  isPublicCampaignStatus,
  normalizeApiRows,
  pendingContributionRows,
  summarizeCreatorProjects,
  WorkspaceContribution,
} from "../workspace";
import { Gate } from "./Gate";

type Space = "creator" | "backer";
const PROJECT_HINTS: Record<string, string> = {
  draft: "Private draft. Publish it from My projects when you are ready.",
  submitted: "Your submission is waiting for review.",
  under_review: "A reviewer is assessing this submission.",
  approved: "Approved. Publishing still follows the platform's verification and publishing controls.",
  changes_requested: "Changes are required. Open the web dashboard to review the feedback.",
  rejected: "This submission was not approved. Review the decision on the web dashboard.",
  published: "Public and available to discover.",
  active: "Public and available to discover.",
  paused: "Currently paused.",
  completed: "The project is marked completed.",
  expired: "The campaign period has ended.",
  cancelled: "This project was cancelled.",
};

export function ProjectsHub({ navigation }: { navigation: any }) {
  const { user, loading: sessionLoading } = useSession();
  if (!user && sessionLoading) {
    return <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas, padding: 18, gap: 12 }} edges={["top"]}><Skeleton h={86} /><Skeleton h={128} /><Skeleton h={96} /></SafeAreaView>;
  }
  if (!user) {
    return <Gate icon="layers" title="Your project workspace" text="Sign in to manage your projects, follow campaigns and review your contribution history." />;
  }
  // Key the private workspace by account ID so one signed-in user's API data
  // cannot flash on screen after another account signs in.
  return <AuthenticatedProjectsHub key={user.id} user={user} navigation={navigation} />;
}

function AuthenticatedProjectsHub({ user, navigation }: { user: User; navigation: any }) {
  const root = useNavigation<NativeStackNavigationProp<RootStack>>();
  const [space, setSpace] = useState<Space>("creator");

  const mine = useLoad(async () => {
    if (!user) return [] as Campaign[];
    const payload = await get<Campaign[] | { results?: Campaign[] }>("/campaigns/mine/");
    return normalizeApiRows(payload);
  }, [user?.id]);

  const follows = useLoad(async () => {
    if (!user || !user.email_verified) return [] as Follow[];
    const payload = await get<Follow[] | { results?: Follow[] }>("/community/follows/");
    return normalizeApiRows(payload);
  }, [user?.id, user?.email_verified]);

  const contributions = useLoad(async () => {
    if (!user || !user.email_verified) return [] as WorkspaceContribution[];
    const payload = await get<{ results?: WorkspaceContribution[] }>("/finance/donation-intents/");
    return normalizeApiRows(payload);
  }, [user?.id, user?.email_verified]);

  const creatorSummary = useMemo(() => summarizeCreatorProjects(mine.data || []), [mine.data]);
  const completedContributions = useMemo(() => confirmedContributionRows(contributions.data || []), [contributions.data]);
  const pendingContributions = useMemo(() => pendingContributionRows(contributions.data || []), [contributions.data]);

  const refresh = () => {
    void mine.reload();
    if (user.email_verified) {
      void follows.reload();
      void contributions.reload();
    }
  };
  const refreshing = mine.refreshing || follows.refreshing || contributions.refreshing;
  const loading = space === "creator" ? mine.loading && !mine.data : (follows.loading && !follows.data) || (contributions.loading && !contributions.data);
  const error = space === "creator" ? mine.error && !mine.data : (follows.error && !follows.data) || (contributions.error && !contributions.data);

  const showVerify = () => {
    if (user.email) root.navigate("Verify", { email: user.email });
    else Alert.alert("Email verification required", "Verify your email address to access this workspace.");
  };

  return (
    <SafeAreaView style={{ flex:  1, backgroundColor: C.canvas }} edges={["top"]}>
      <ScrollView
        showsVerticalScrollIndicator={false}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={C.blue} />}
        contentContainerStyle={{ padding: 18, paddingBottom: 34, gap: 16 }}
      >
        <Rise>
          <View style={{ gap: 4 }}>
            <Text style={T.h1}>Your workspace</Text>
            <Text style={T.small}>One account for creating projects and supporting ideas.</Text>
          </View>
        </Rise>

        <Rise i={1}>
          <View style={{ backgroundColor: C.white, borderColor: C.line, borderWidth: 1, borderRadius: R.xl, padding: 5, flexDirection: "row", gap: 5 }}>
            <WorkspaceChoice active={space === "creator"} icon="edit-3" label="Creator" detail="Manage projects" onPress={() => setSpace("creator")} />
            <WorkspaceChoice active={space === "backer"} icon="heart" label="Backer" detail="Follow and support" onPress={() => setSpace("backer")} />
          </View>
        </Rise>

        {!user.email_verified ? (
          <Rise i={2}>
            <Notice tone="warn">
              Verify your email to follow projects, view contribution history and submit projects. Your account is not locked; public discovery remains available.
            </Notice>
            <Btn title="Verify email address" kind="light" onPress={showVerify} />
          </Rise>
        ) : null}

        {loading ? (
          <View style={{ gap: 10 }}><Skeleton h={94} /><Skeleton h={126} /><Skeleton h={88} /></View>
        ) : error ? (
          <Failed
            message={space === "creator" ? mine.error || "Couldn't load your projects." : follows.error || contributions.error || "Couldn't load your backer workspace."}
            onRetry={refresh}
          />
        ) : space === "creator" ? (
          <>
            <Rise i={2} style={{ gap: 12 }}>
              <View style={{ backgroundColor: C.navy, borderRadius: R.xl, padding: 18, gap: 5 }}>
                <Text style={{ color: "#C5DFFF", fontSize: 11, fontWeight: "800", letterSpacing: 1 }}>CREATOR SPACE</Text>
                <Text style={{ color: C.white, fontSize: 23, lineHeight: 29, fontWeight: "800" }}>Bring your idea forward.</Text>
                <Text style={{ color: "#D7E8FC", fontSize: 13, lineHeight: 19 }}>Track submissions and see what needs your attention.</Text>
                <View style={{ marginTop: 8 }}>
                  <Btn title={user.email_verified ? "Start a project" : "Verify email to start"} disabled={!user.email_verified} onPress={() => root.navigate("NewProject")} />
                </View>
              </View>
            </Rise>

            <Rise i={3}>
              <View style={{ flexDirection: "row", gap: 8 }}>
                <Stat value={creatorSummary.total} label="Projects" />
                <Stat value={creatorSummary.live} label="Live" />
                <Stat value={creatorSummary.inReview} label="In review" />
              </View>
              {creatorSummary.needsAttention > 0 ? (
                <Notice tone="warn">{creatorSummary.needsAttention} project{creatorSummary.needsAttention === 1 ? " needs" : "s need"} your attention. Review feedback on the web dashboard.</Notice>
              ) : null}
            </Rise>

            <Rise i={4} style={{ gap: 10 }}>
              <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
                <Text style={T.h2}>My projects</Text>
                <Text style={T.caption}>{mine.data?.length || 0} total</Text>
              </View>
              {(mine.data || []).length === 0 ? (
                <Empty title="Your first idea starts here" text="Create a project to begin. Email verification and the platform review process are required before publication." action={<View style={{ width: 190 }}><Btn title="Start a project" disabled={!user.email_verified} onPress={() => root.navigate("NewProject")} /></View>} />
              ) : (mine.data || []).map((campaign, index) => (
                <ProjectRow key={campaign.id} campaign={campaign} index={index} onPress={() => {
                  if (isPublicCampaignStatus(campaign.status)) root.navigate("Campaign", { slug: campaign.slug, title: campaign.title });
                  else Alert.alert("Project status", PROJECT_HINTS[campaign.status] || "Open the website dashboard to manage this submission.");
                }} />
              ))}
            </Rise>
          </>
        ) : (
          <>
            <Rise i={2}>
              <View style={{ backgroundColor: C.navy, borderRadius: R.xl, padding: 18, gap: 6 }}>
                <Text style={{ color: "#C5DFFF", fontSize: 11, fontWeight: "800", letterSpacing: 1 }}>BACKER SPACE</Text>
                <Text style={{ color: C.white, fontSize: 23, lineHeight: 29, fontWeight: "800" }}>Stay close to the progress.</Text>
                <Text style={{ color: "#D7E8FC", fontSize: 13, lineHeight: 19 }}>Keep track of the projects you follow and view server-confirmed contribution records.</Text>
                <View style={{ flexDirection: "row", gap: 8, marginTop: 10 }}>
                  <View style={{ flex: 1 }}><DarkStat value={String(follows.data?.length || 0)} label="Following" /></View>
                  <View style={{ flex: 1 }}><DarkStat value={String(completedContributions.length)} label="Confirmed" /></View>
                  <View style={{ flex: 1 }}><DarkStat value={String(pendingContributions.length)} label="Pending" /></View>
                </View>
              </View>
            </Rise>

            <Rise i={3} style={{ gap: 10 }}>
              <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
                <Text style={T.h2}>Following</Text>
                <Text style={T.caption}>{follows.data?.length || 0} projects</Text>
              </View>
              {(follows.data || []).length === 0 ? (
                <Empty title="No followed projects yet" text="Explore public projects and follow the ones whose progress you want to track." action={<View style={{ width: 190 }}><Btn title="Explore projects" onPress={() => navigation.navigate("Discover")} /></View>} />
              ) : (follows.data || []).map((item, index) => (
                <FollowRow key={item.id} item={item} index={index} onPress={() => root.navigate("Campaign", { slug: item.campaign_slug, title: item.campaign_title })} />
              ))}
            </Rise>

            <Rise i={4} style={{ gap: 10 }}>
              <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
                <Text style={T.h2}>Contribution history</Text>
                <Text style={T.caption}>{completedContributions.length} confirmed</Text>
              </View>
              {contributions.loading && !contributions.data ? <Skeleton h={84} /> : completedContributions.length === 0 ? (
                <Empty title="No confirmed contributions yet" text="When the backend confirms a contribution, its record will appear here. Pending or failed attempts are never counted as completed support." action={<View style={{ width: 190 }}><Btn title="Discover projects" onPress={() => navigation.navigate("Discover")} /></View>} />
              ) : completedContributions.slice(0, 8).map((item, index) => <ContributionRow key={item.id} item={item} index={index} />)}
              {pendingContributions.length > 0 ? (
                <Notice tone="info">{pendingContributions.length} contribution intent{pendingContributions.length === 1 ? " is" : "s are"} still awaiting provider confirmation. They are not included in confirmed support.</Notice>
              ) : null}
            </Rise>
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

function WorkspaceChoice({ active, icon, label, detail, onPress }: { active: boolean; icon: React.ComponentProps<typeof Feather>["name"]; label: string; detail: string; onPress: () => void }) {
  return (
    <Press onPress={onPress} label={`${label} workspace`} style={{ flex: 1, minHeight: 62, borderRadius: R.lg, paddingHorizontal: 10, flexDirection: "row", alignItems: "center", gap: 8, backgroundColor: active ? C.statusInfoBackground : C.white }}>
      <View style={{ width: 34, height: 34, borderRadius: 11, alignItems: "center", justifyContent: "center", backgroundColor: active ? C.blueDeep : C.surfaceSubtle }}><Feather name={icon} size={16} color={active ? C.white : C.textSecondary} /></View>
      <View style={{ flex: 1, gap: 1 }}><Text style={{ color: active ? C.navy : C.ink, fontWeight: "800", fontSize: 13 }}>{label}</Text><Text style={T.caption}>{detail}</Text></View>
      {active ? <Feather name="check-circle" size={15} color={C.blueDeep} /> : null}
    </Press>
  );
}

function Stat({ value, label }: { value: number; label: string }) {
  return <View style={{ flex: 1, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, borderRadius: R.lg, padding: 12, gap: 3 }}><Text style={{ color: C.navy, fontWeight: "900", fontSize: 22 }}>{value}</Text><Text style={T.caption}>{label}</Text></View>;
}

function DarkStat({ value, label }: { value: string; label: string }) {
  return <View style={{ backgroundColor: "rgba(255,255,255,0.10)", borderWidth: 1, borderColor: "rgba(255,255,255,0.14)", borderRadius: R.md, padding: 10, gap: 3 }}><Text style={{ color: C.white, fontWeight: "900", fontSize: 20 }}>{value}</Text><Text style={{ color: "#C5DFFF", fontSize: 10, fontWeight: "700" }}>{label}</Text></View>;
}

function ProjectRow({ campaign, index, onPress }: { campaign: Campaign; index: number; onPress: () => void }) {
  const progress = progressOf(campaign);
  const pct = progress.raised == null || progress.goal <= 0 ? null : progress.pct;
  const needsAttention = ["changes_requested", "rejected"].includes(campaign.status);
  const isLive = ["published", "active", "completed"].includes(campaign.status);
  const stateColor = needsAttention ? C.warn : isLive ? C.success : C.blueDeep;
  const stateBackground = needsAttention ? C.amber : isLive ? C.statusSuccessBackground : C.statusInfoBackground;
  return (
    <Rise i={index}>
      <Press onPress={onPress} label={`Open ${campaign.title}, status ${cap(campaign.status)}`} style={{ backgroundColor: C.white, borderColor: C.line, borderWidth: 1, borderRadius: R.lg, padding: 14, gap: 8 }}>
        <View style={{ flexDirection: "row", alignItems: "flex-start", gap: 8 }}>
          <View style={{ flex: 1, gap: 3 }}><Text style={T.h3} numberOfLines={2}>{campaign.title}</Text><Text style={T.caption}>{cap(campaign.category)} · {cap(campaign.campaign_model)}</Text></View>
          <View style={{ backgroundColor: stateBackground, borderRadius: R.pill, paddingHorizontal: 9, paddingVertical: 5 }}><Text style={{ color: stateColor, fontSize: 10, fontWeight: "800" }}>{cap(campaign.status)}</Text></View>
        </View>
        {pct != null ? <><View style={{ height: 6, borderRadius: 99, backgroundColor: C.surfaceSubtle, overflow: "hidden" }}><View style={{ width: `${pct}%`, height: 6, borderRadius: 99, backgroundColor: C.blue }} /></View><Text style={T.caption}>{formatMoneyShort(progress.raised || 0, campaign.currency)} confirmed of {formatMoneyShort(progress.goal, campaign.currency)} goal</Text></> : <Text style={T.caption}>Financial progress is not available for this project yet.</Text>}
        <Text style={T.small}>{PROJECT_HINTS[campaign.status] || "Open your workspace for the latest project status."}</Text>
      </Press>
    </Rise>
  );
}

function FollowRow({ item, index, onPress }: { item: Follow; index: number; onPress: () => void }) {
  return <Rise i={index}><Press onPress={onPress} label={`Open followed project ${item.campaign_title}`} style={{ backgroundColor: C.white, borderColor: C.line, borderWidth: 1, borderRadius: R.lg, padding: 14, minHeight: 72, flexDirection: "row", alignItems: "center", gap: 11 }}><View style={{ width: 40, height: 40, borderRadius: 13, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" }}><Feather name="bookmark" size={17} color={C.blueDeep} /></View><View style={{ flex: 1, gap: 3 }}><Text style={T.h3} numberOfLines={2}>{item.campaign_title}</Text><Text style={T.caption}>{cap(item.category)} · {cap(item.status)}</Text></View><Feather name="chevron-right" size={18} color={C.textSecondary} /></Press></Rise>;
}

function ContributionRow({ item, index }: { item: WorkspaceContribution; index: number }) {
  const amount = Number(item.amount_npr ?? item.amount ?? 0);
  return <Rise i={index}><View style={{ backgroundColor: C.white, borderColor: C.line, borderWidth: 1, borderRadius: R.lg, padding: 14, minHeight: 70, flexDirection: "row", alignItems: "center", gap: 10 }}><View style={{ width: 38, height: 38, borderRadius: 12, backgroundColor: C.statusSuccessBackground, alignItems: "center", justifyContent: "center" }}><Feather name="check-circle" size={17} color={C.success} /></View><View style={{ flex: 1, gap: 2 }}><Text style={T.h3} numberOfLines={2}>{item.campaign_title}</Text><Text style={T.caption}>Server-confirmed · {item.currency}</Text></View><Text style={{ color: C.ink, fontWeight: "900", fontSize: 13 }}>{formatMoneyShort(Number.isFinite(amount) ? amount : 0, item.currency)}</Text></View></Rise>;
}
