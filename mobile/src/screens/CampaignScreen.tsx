import { Feather } from "@expo/vector-icons";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useState } from "react";
import { Alert, Share, StyleSheet, Text, View } from "react-native";
import Animated, { Extrapolation, interpolate, useAnimatedScrollHandler, useAnimatedStyle, useReducedMotion, useSharedValue } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { del, get, mediaUrl, post } from "../api";
import { MessageButton } from "./Chat";
import { Comments } from "../components/Comments";
import { Bar, Btn, Failed, Notice, Press, Rise, Skeleton } from "../components/ui";
import { StatusBadge } from "../components/design-system";
import { cap, coverOf, daysLeft, formatMoneyShort, progressOf, timeAgo } from "../format";
import { C, R, T } from "../theme";
import { Campaign, CampaignUpdate, Follow } from "../types";
import { useToast } from "../toast";
import { useLoad } from "../useLoad";
import { useRequireAuth } from "../useRequireAuth";
import { campaignRows } from "../discovery";

const HERO_HEIGHT = 292;

export function CampaignScreen({ route, navigation }: { route: { params: { slug: string } }; navigation: any }) {
  const { slug } = route.params;
  const { user, ensure } = useRequireAuth();
  const campaign = useLoad(() => get<Campaign>(`/campaigns/${encodeURIComponent(slug)}/`), [slug]);
  const follows = useLoad(async () => user ? campaignRows(await get<Follow[] | { results?: Follow[] }>("/community/follows/")) : [], [user?.id]);
  const updates = useLoad(async () => campaignRows(await get<CampaignUpdate[] | { results?: CampaignUpdate[] }>(`/campaigns/${encodeURIComponent(slug)}/updates/`)), [slug]);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const [override, setOverride] = useState<boolean | null>(null);
  const y = useSharedValue(0);
  const reduceMotion = useReducedMotion();
  const onScroll = useAnimatedScrollHandler((event) => { y.value = event.contentOffset.y; });
  const imageStyle = useAnimatedStyle(() => ({
    transform: reduceMotion ? [] : [
      { translateY: interpolate(y.value, [-HERO_HEIGHT, 0, HERO_HEIGHT], [-HERO_HEIGHT / 2, 0, HERO_HEIGHT * 0.32], Extrapolation.CLAMP) },
      { scale: interpolate(y.value, [-HERO_HEIGHT, 0], [1.55, 1], Extrapolation.CLAMP) },
    ],
  }));
  const item = campaign.data;
  const serverFollowing = !!item && !!follows.data?.some((follow) => follow.campaign_slug === item.slug);
  const following = override ?? serverFollowing;
  const visibleUpdates = (updates.data || []).filter((update) => update.is_public !== false);

  const toggleFollow = async () => {
    if (!item || !ensure("Sign in to follow this project and get its updates.")) return;
    const want = !following;
    setOverride(want);
    setBusy(true);
    try {
      if (want) await post("/community/follows/", { campaign_id: item.id });
      else await del(`/community/follows/?campaign_id=${encodeURIComponent(item.id)}`);
      await follows.reload();
      setOverride(null);
      toast(want ? "Following. You'll get this project's updates." : "Unfollowed this project.", want ? "ok" : "info");
    } catch (error) {
      setOverride(null);
      toast(error instanceof Error ? error.message : "Couldn't update your follows. Try again.", "bad");
    } finally {
      setBusy(false);
    }
  };

  const share = async () => {
    if (!item) return;
    try {
      await Share.share({ message: `${item.title}\nDiscover this project on Capital Bridge.` });
    } catch {
      toast("Sharing isn't available right now.", "info");
    }
  };

  return (
    <View style={styles.screen}>
      <Animated.View style={[styles.heroImage, imageStyle]}>
        {item && coverOf(item)?.file_url ? (
          <Image source={{ uri: mediaUrl(coverOf(item)!.file_url) }} style={StyleSheet.absoluteFill} contentFit="cover" transition={300} />
        ) : (
          <LinearGradient colors={[C.navy, "#0B4D97", C.blueDeep]} style={StyleSheet.absoluteFill} />
        )}
        <LinearGradient colors={["rgba(3,15,38,.48)", "rgba(3,15,38,.02)", "rgba(3,15,38,.22)"]} style={StyleSheet.absoluteFill} />
      </Animated.View>

      <SafeAreaView edges={["top"]} style={styles.topActions}>
        <Press onPress={() => navigation.goBack()} label="Go back" style={styles.roundAction}>
          <Feather name="arrow-left" size={20} color={C.navy} />
        </Press>
        <View style={{ flex: 1 }} />
        {item ? (
          <Press onPress={() => void share()} label="Share this project" style={styles.roundAction}>
            <Feather name="share-2" size={18} color={C.navy} />
          </Press>
        ) : null}
      </SafeAreaView>

      <Animated.ScrollView onScroll={onScroll} scrollEventThrottle={16} showsVerticalScrollIndicator={false} contentContainerStyle={{ paddingTop: HERO_HEIGHT - 28, paddingBottom: 120 }}>
        <View style={styles.sheet}>
          {campaign.loading && !item ? <><Skeleton h={34} /><Skeleton h={124} /><Skeleton h={90} /></> : null}
          {campaign.error && !item ? <Failed message={campaign.error} onRetry={campaign.reload} /> : null}
          {item ? (() => {
            const progress = progressOf(item);
            const deadline = daysLeft(item.deadline);
            const moneyRaisedKnown = progress.raised !== null;
            const isCampaignVerified = item.campaign_verification_status === "verified";
            return (
              <>
                <Rise>
                  <View style={styles.topMeta}>
                    <Text style={styles.categoryLabel}>{cap(item.category)}{item.location ? `  ·  ${item.location}` : ""}</Text>
                    {isCampaignVerified ? <StatusBadge label="Campaign verified" variant="success" icon="shield" /> : null}
                  </View>
                  <Text accessibilityRole="header" style={[T.h1, styles.title]}>{item.title}</Text>
                  <Text style={styles.byline}>Created by <Text style={styles.bylineStrong}>{item.creator_name || "Capital Bridge creator"}</Text></Text>
                  {item.beneficiary_name ? (
                    <View style={styles.beneficiaryRow}><Feather name="heart" size={14} color={C.blueDeep} /><Text style={styles.beneficiaryText}>Supporting {item.beneficiary_name}</Text></View>
                  ) : null}
                </Rise>

                <Rise i={1} style={styles.progressCard}>
                  <View style={styles.progressHeader}>
                    <View style={{ flex: 1, gap: 3 }}>
                      <Text style={styles.cardEyebrow}>PROJECT PROGRESS</Text>
                      <Text style={styles.raisedAmount}>
                        {moneyRaisedKnown ? formatMoneyShort(progress.raised!, item.currency) : formatMoneyShort(progress.goal, item.currency)}
                      </Text>
                      <Text style={styles.progressCaption}>{moneyRaisedKnown ? `confirmed of ${formatMoneyShort(progress.goal, item.currency)} goal` : "project goal"}</Text>
                    </View>
                    <View style={styles.progressRing}>
                      <Text style={styles.progressPercent}>{moneyRaisedKnown ? `${progress.pct}%` : "—"}</Text>
                      <Text style={styles.progressRingLabel}>funded</Text>
                    </View>
                  </View>
                  <Bar pct={moneyRaisedKnown ? progress.pct : 0} />
                  <View style={styles.progressFoot}>
                    <View style={styles.footMetric}>
                      <Feather name="users" size={14} color={C.textSecondary} />
                      <Text style={styles.footMetricText}>{item.confirmed_supporter_count == null ? "Supporter count unavailable" : `${item.confirmed_supporter_count.toLocaleString()} supporters`}</Text>
                    </View>
                    {deadline ? <View style={styles.footMetric}><Feather name="calendar" size={14} color={C.textSecondary} /><Text style={styles.footMetricText}>{deadline}</Text></View> : null}
                  </View>
                </Rise>

                <Rise i={2} style={styles.trustRow}>
                  <View style={styles.trustIcon}><Feather name="shield" size={17} color={C.blueDeep} /></View>
                  <View style={{ flex: 1, gap: 2 }}>
                    <Text style={styles.trustTitle}>Public Capital Bridge listing</Text>
                    <Text style={styles.trustCaption}>Publicly listed. Staff can remove projects that break the rules.</Text>
                  </View>
                </Rise>

                <Rise i={2}>
                  <Section title="About this project"><Text style={T.body}>{item.short_description}</Text>{item.story ? <Text style={[T.body, { marginTop: 10 }]}>{item.story}</Text> : null}</Section>
                </Rise>

                {item.budget_items?.length > 0 ? (
                  <Section title="How the goal is planned">
                    {item.budget_items.map((budget) => (
                      <View key={budget.id} style={styles.detailRow}>
                        <View style={{ flex: 1, gap: 2 }}><Text style={styles.detailTitle}>{budget.label}</Text>{budget.details ? <Text style={styles.detailDescription}>{budget.details}</Text> : null}</View>
                        <Text style={styles.detailAmount}>{formatMoneyShort(Number(budget.amount), item.currency)}</Text>
                      </View>
                    ))}
                  </Section>
                ) : null}

                {item.milestones?.length > 0 ? (
                  <Section title="Project milestones">
                    {item.milestones.map((milestone, index) => (
                      <View key={milestone.id} style={styles.timelineRow}>
                        <View style={styles.timelineMarker}><Text style={styles.timelineIndex}>{index + 1}</Text></View>
                        <View style={{ flex: 1, gap: 3 }}>
                          <Text style={styles.detailTitle}>{milestone.title}</Text>
                          <Text style={styles.detailDescription}>{milestone.description}</Text>
                          {milestone.due_date ? <Text style={styles.timelineDate}>Target: {milestone.due_date}</Text> : null}
                        </View>
                      </View>
                    ))}
                  </Section>
                ) : null}

                {item.campaign_model === "reward" && (item.reward_tiers || []).length > 0 ? (
                  <Section title="Reward information">
                    <Notice>These are the creator's published reward descriptions. Online reward checkout is not available in this mobile app.</Notice>
                    {(item.reward_tiers || []).filter((tier) => tier.is_active !== false).map((tier) => (
                      <View key={tier.id} style={styles.rewardCard}>
                        <View style={styles.rewardTop}><Text style={styles.rewardTitle}>{tier.title}</Text><Text style={styles.rewardAmount}>{formatMoneyShort(Number(tier.amount), item.currency)}</Text></View>
                        {tier.description ? <Text style={styles.detailDescription}>{tier.description}</Text> : null}
                        {tier.quantity_limit != null ? <Text style={styles.rewardFootnote}>Limited quantity: {tier.quantity_limit}</Text> : null}
                        {tier.estimated_delivery ? <Text style={styles.rewardFootnote}>Estimated delivery: {tier.estimated_delivery}</Text> : null}
                      </View>
                    ))}
                  </Section>
                ) : null}

                {item.faqs?.length > 0 ? (
                  <Section title="Frequently asked questions">
                    {item.faqs.map((faq) => (
                      <View key={faq.id} style={styles.faqItem}>
                        <Text style={styles.detailTitle}>{faq.question}</Text>
                        <Text style={styles.detailDescription}>{faq.answer}</Text>
                      </View>
                    ))}
                  </Section>
                ) : null}

                <Section title="Project updates">
                  {updates.loading && !updates.data ? <Skeleton h={90} /> : null}
                  {updates.error && !updates.data ? <Notice tone="warn">Project updates could not be loaded. The rest of the project details are still available.</Notice> : null}
                  {visibleUpdates.map((update) => (
                    <View key={update.id} style={styles.updateCard}>
                      <View style={styles.updateMeta}><Text style={styles.updateDate}>{timeAgo(update.created_at)}</Text><StatusBadge label="Public update" variant="info" /></View>
                      <Text style={styles.detailTitle}>{update.title}</Text>
                      <Text style={T.body}>{update.body}</Text>
                    </View>
                  ))}
                  {!updates.loading && !updates.error && visibleUpdates.length === 0 ? <Text style={T.small}>No public updates have been posted yet.</Text> : null}
                  {updates.error && !updates.data ? <Press onPress={updates.reload} label="Retry project updates" style={styles.retryButton}><Text style={styles.retryText}>Try updates again</Text><Feather name="refresh-cw" size={14} color={C.blueDeep} /></Press> : null}
                </Section>

                <MessageButton campaignId={item.id} title={item.title} />
                <Comments slug={item.slug} />
                {!user ? <Notice>You're exploring as a guest. Sign in to follow this project or join the discussion.</Notice> : null}
              </>
            );
          })() : null}
        </View>
      </Animated.ScrollView>

      {item ? (
        <SafeAreaView edges={["bottom"]} style={styles.bottomBar}>
          <View style={{ flex: 1 }}>
            <Btn title={following ? "Following" : "Follow project"} kind="ghost" loading={busy} onPress={toggleFollow} icon={<Feather name={following ? "check" : "bell"} size={16} color={C.blueDeep} />} />
          </View>
          <View style={{ flex: 1 }}>
            <Btn title="Contributions unavailable" kind="ghost" disabled onPress={() => Alert.alert("Contributions unavailable", "This project is not accepting payments yet.")} icon={<Feather name="lock" size={15} color={C.textSecondary} />} />
          </View>
        </SafeAreaView>
      ) : null}
    </View>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <View style={styles.section}><Text style={T.h2}>{title}</Text>{children}</View>;
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: C.canvas },
  heroImage: { position: "absolute", top: 0, left: 0, right: 0, height: HERO_HEIGHT, backgroundColor: C.navy },
  topActions: { position: "absolute", top: 0, left: 0, right: 0, zIndex: 5, flexDirection: "row", alignItems: "center", padding: 12 },
  roundAction: { width: 44, height: 44, borderRadius: 22, backgroundColor: "rgba(255,255,255,.95)", alignItems: "center", justifyContent: "center" },
  sheet: { backgroundColor: C.canvas, borderTopLeftRadius: 28, borderTopRightRadius: 28, padding: 18, gap: 20, minHeight: 520 },
  topMeta: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  categoryLabel: { color: C.blueDeep, fontWeight: "900", fontSize: 11, letterSpacing: 0.65, textTransform: "uppercase", flex: 1 },
  title: { fontSize: 27, lineHeight: 34, marginTop: 7 },
  byline: { color: C.textSecondary, fontSize: 12.5, marginTop: 4 },
  bylineStrong: { color: C.ink, fontWeight: "800" },
  beneficiaryRow: { flexDirection: "row", alignItems: "center", gap: 7, marginTop: 8 },
  beneficiaryText: { color: C.blueDeep, fontSize: 12, fontWeight: "700" },
  progressCard: { backgroundColor: C.white, borderWidth: 1, borderColor: C.border, borderRadius: R.xl, padding: 16, gap: 13 },
  progressHeader: { flexDirection: "row", alignItems: "center", gap: 12 },
  cardEyebrow: { color: C.textSecondary, fontSize: 10, fontWeight: "900", letterSpacing: 1.1 },
  raisedAmount: { color: C.navy, fontSize: 23, lineHeight: 28, fontWeight: "900" },
  progressCaption: { color: C.textSecondary, fontSize: 11.5 },
  progressRing: { width: 68, height: 68, borderRadius: 34, borderWidth: 4, borderColor: C.statusInfoBackground, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" },
  progressPercent: { color: C.blueDeep, fontSize: 16, fontWeight: "900" },
  progressRingLabel: { color: C.textSecondary, fontSize: 9.5, fontWeight: "700" },
  progressFoot: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 },
  footMetric: { flexDirection: "row", alignItems: "center", gap: 6 },
  footMetricText: { color: C.textSecondary, fontSize: 11 },
  trustRow: { flexDirection: "row", alignItems: "center", gap: 11, padding: 13, borderRadius: R.lg, backgroundColor: C.statusInfoBackground },
  trustIcon: { width: 34, height: 34, borderRadius: 12, backgroundColor: C.white, alignItems: "center", justifyContent: "center" },
  trustTitle: { color: C.blueDeep, fontSize: 12, fontWeight: "900" },
  trustCaption: { color: C.textSecondary, fontSize: 11, lineHeight: 16 },
  section: { gap: 12 },
  detailRow: { flexDirection: "row", alignItems: "flex-start", justifyContent: "space-between", gap: 12, paddingVertical: 9, borderBottomWidth: 1, borderBottomColor: C.border },
  detailTitle: { color: C.ink, fontSize: 13.5, lineHeight: 20, fontWeight: "800" },
  detailDescription: { color: C.textSecondary, fontSize: 12, lineHeight: 18 },
  detailAmount: { color: C.navy, fontSize: 12.5, fontWeight: "900" },
  timelineRow: { flexDirection: "row", gap: 12 },
  timelineMarker: { width: 28, height: 28, borderRadius: 14, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" },
  timelineIndex: { color: C.blueDeep, fontSize: 11, fontWeight: "900" },
  timelineDate: { color: C.blueDeep, fontSize: 11, fontWeight: "700" },
  rewardCard: { padding: 14, backgroundColor: C.white, borderWidth: 1, borderColor: C.border, borderRadius: R.lg, gap: 8 },
  rewardTop: { flexDirection: "row", alignItems: "flex-start", justifyContent: "space-between", gap: 10 },
  rewardTitle: { color: C.ink, fontSize: 14, fontWeight: "900", flex: 1 },
  rewardAmount: { color: C.blueDeep, fontSize: 13, fontWeight: "900" },
  rewardFootnote: { color: C.textSecondary, fontSize: 11 },
  faqItem: { paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: C.border, gap: 6 },
  updateCard: { padding: 14, backgroundColor: C.white, borderWidth: 1, borderColor: C.border, borderRadius: R.lg, gap: 9 },
  updateMeta: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  updateDate: { color: C.textSecondary, fontSize: 11, fontWeight: "700" },
  retryButton: { minHeight: 44, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 7 },
  retryText: { color: C.blueDeep, fontSize: 12, fontWeight: "800" },
  bottomBar: { position: "absolute", left: 0, right: 0, bottom: 0, flexDirection: "row", gap: 10, padding: 12, backgroundColor: "rgba(244,247,251,.97)", borderTopWidth: 1, borderTopColor: C.border },
});
