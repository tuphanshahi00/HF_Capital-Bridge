import { Feather } from "@expo/vector-icons";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useState } from "react";
import { Alert, ScrollView, Share, StyleSheet, Text, View } from "react-native";
import Animated, { Extrapolation, interpolate, useAnimatedScrollHandler, useAnimatedStyle, useSharedValue } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { del, get, mediaUrl, post } from "../api";
import { Comments } from "../components/Comments";
import { Bar, Btn, Failed, Notice, Press, Rise, Skeleton } from "../components/ui";
import { cap, coverOf, daysLeft, npr, progressOf } from "../format";
import { C, R, T } from "../theme";
import { Campaign, Follow } from "../types";
import { useToast } from "../toast";
import { useLoad } from "../useLoad";
import { useRequireAuth } from "../useRequireAuth";

const H = 280;

export function CampaignScreen({ route, navigation }: { route: { params: { slug: string } }; navigation: any }) {
  const { slug } = route.params;
  const { user, ensure } = useRequireAuth();
  const c = useLoad(() => get<Campaign>(`/campaigns/${encodeURIComponent(slug)}/`), [slug]);
  const follows = useLoad(async () => (user ? (await get<{ results: Follow[] }>("/community/follows/")).results : []), [user?.id]);
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const [override, setOverride] = useState<boolean | null>(null);
  const y = useSharedValue(0);
  const onScroll = useAnimatedScrollHandler((e) => { y.value = e.contentOffset.y; });
  const img = useAnimatedStyle(() => ({ transform: [{ translateY: interpolate(y.value, [-H, 0, H], [-H / 2, 0, H * 0.4], Extrapolation.CLAMP) }, { scale: interpolate(y.value, [-H, 0], [1.8, 1], Extrapolation.CLAMP) }] }));
  const camp = c.data;
  const server = !!camp && !!follows.data?.some((f) => f.campaign_slug === camp.slug);
  const following = override ?? server;

  const toggleFollow = async () => {
    if (!camp || !ensure("Sign in to follow this project and get its updates.")) return;
    const want = !following;
    setOverride(want); setBusy(true);
    try {
      if (want) await post("/community/follows/", { campaign_id: camp.id }); else await del(`/community/follows/?campaign_id=${camp.id}`);
      await follows.reload(); setOverride(null);
      toast(want ? "Following. You'll get this project's updates." : "Unfollowed.", want ? "ok" : "info");
    } catch (e) { setOverride(null); toast(e instanceof Error ? e.message : "Couldn't update. Try again.", "bad"); } finally { setBusy(false); }
  };
  const back = () => {
    if (!ensure("Sign in to support projects.")) return;
    Alert.alert("Payments aren't open yet", "Online payments are switched off for now. You can follow this project to hear when that changes.");
  };

  return (
    <View style={{ flex: 1, backgroundColor: C.canvas }}>
      <Animated.View style={[{ position: "absolute", top: 0, left: 0, right: 0, height: H }, img]}>
        {camp && coverOf(camp) ? <Image source={{ uri: mediaUrl(coverOf(camp)!.file_url) }} style={StyleSheet.absoluteFill} contentFit="cover" /> : <View style={[StyleSheet.absoluteFill, { backgroundColor: C.forest }]} />}
        <LinearGradient colors={["rgba(0,0,0,.35)", "transparent"]} style={{ height: 110 }} />
      </Animated.View>
      <SafeAreaView edges={["top"]} style={{ position: "absolute", top: 0, left: 0, right: 0, zIndex: 5, flexDirection: "row", justifyContent: "space-between", padding: 12 }}>
        <Press onPress={() => navigation.goBack()} label="Go back" style={s.round}><Feather name="arrow-left" size={20} color={C.ink} /></Press>
        {camp && <Press onPress={() => void Share.share({ message: `${camp.title} on Capital Bridge` })} label="Share" style={s.round}><Feather name="share-2" size={18} color={C.ink} /></Press>}
      </SafeAreaView>
      <Animated.ScrollView onScroll={onScroll} scrollEventThrottle={16} contentContainerStyle={{ paddingTop: H - 28, paddingBottom: 110 }}>
        <View style={s.sheet}>
          {c.loading && <><Skeleton h={30} /><Skeleton h={90} /></>}
          {c.error && !camp && <Failed message={c.error} onRetry={c.reload} />}
          {camp && (() => { const p = progressOf(camp), left = daysLeft(camp.deadline); return (
            <>
              <Rise><Text style={s.cat}>{cap(camp.category)}{camp.location ? ` · ${camp.location}` : ""}</Text><Text style={[T.h1, { fontSize: 26, lineHeight: 32 }]}>{camp.title}</Text><Text style={T.small}>by {camp.creator_name}</Text></Rise>
              <Rise i={1} style={s.box}>
                <Text style={{ fontSize: 22, fontWeight: "800", color: C.ink }}>{p.raised == null ? "Goal " + npr(p.goal) : npr(p.raised)}</Text>
                {p.raised != null && <Text style={T.small}>raised of {npr(p.goal)} goal</Text>}
                <Bar pct={p.pct} />
                <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
                  <Text style={T.small}>{camp.confirmed_supporter_count ?? 0} supporters</Text><Text style={T.small}>{left ?? `${p.pct}% funded`}</Text>
                </View>
              </Rise>
              <Rise i={2}><Text style={T.body}>{camp.short_description}</Text></Rise>
              {!!camp.story && <Section title="Story"><Text style={T.body}>{camp.story}</Text></Section>}
              {camp.budget_items.length > 0 && <Section title="Budget">{camp.budget_items.map((b) => <Row key={b.id} a={b.label} b={npr(Number(b.amount))} />)}</Section>}
              {camp.milestones.length > 0 && <Section title="Milestones">{camp.milestones.map((m) => <Row key={m.id} a={m.title} b={m.due_date || ""} />)}</Section>}
              {camp.faqs.length > 0 && <Section title="FAQ">{camp.faqs.map((f) => <View key={f.id} style={{ gap: 2 }}><Text style={T.h3}>{f.question}</Text><Text style={T.body}>{f.answer}</Text></View>)}</Section>}
              <Comments slug={camp.slug} />
              {!user && <Notice>You're browsing as a guest. Sign in to follow, comment or back this project.</Notice>}
            </>); })()}
        </View>
      </Animated.ScrollView>
      {camp && (
        <SafeAreaView edges={["bottom"]} style={s.bar}>
          <View style={{ flex: 1 }}><Btn title={following ? "Following" : "Follow"} kind="ghost" onPress={toggleFollow} disabled={busy} icon={<Feather name={following ? "check" : "bell"} size={16} color={C.forest} />} /></View>
          <View style={{ flex: 1 }}><Btn title="Back this project" onPress={back} /></View>
        </SafeAreaView>
      )}
    </View>
  );
}
const Section = ({ title, children }: { title: string; children: React.ReactNode }) => <View style={{ gap: 10 }}><Text style={T.h2}>{title}</Text>{children}</View>;
const Row = ({ a, b }: { a: string; b: string }) => <View style={{ flexDirection: "row", justifyContent: "space-between", gap: 12, paddingVertical: 4 }}><Text style={[T.body, { flex: 1 }]}>{a}</Text><Text style={[T.body, { fontWeight: "700" }]}>{b}</Text></View>;
const s = StyleSheet.create({
  sheet: { backgroundColor: C.canvas, borderTopLeftRadius: 28, borderTopRightRadius: 28, padding: 18, gap: 18, minHeight: 500 },
  round: { width: 42, height: 42, borderRadius: 21, backgroundColor: "rgba(255,255,255,.95)", alignItems: "center", justifyContent: "center" },
  cat: { color: C.sage, fontWeight: "700", fontSize: 12.5, letterSpacing: 0.5, textTransform: "uppercase", marginBottom: 4 },
  box: { backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, padding: 16, gap: 8 },
  bar: { position: "absolute", left: 0, right: 0, bottom: 0, flexDirection: "row", gap: 10, padding: 12, backgroundColor: "rgba(243,245,242,.96)", borderTopWidth: 1, borderTopColor: C.line },
});
