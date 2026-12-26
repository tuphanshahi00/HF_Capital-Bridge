import { Feather } from "@expo/vector-icons";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, Text, View } from "react-native";
import { mediaUrl } from "../api";
import { cap, coverOf, daysLeft, formatMoneyShort, progressOf } from "../format";
import { C, R, T } from "../theme";
import { Campaign } from "../types";
import { Bar, Press, Rise } from "./ui";

export function CampaignCard({ c, i = 0, onPress, wide }: { c: Campaign; i?: number; onPress: () => void; wide?: boolean }) {
  const cover = coverOf(c), progress = progressOf(c), deadline = daysLeft(c.deadline);
  const raisedLabel = progress.raised == null
    ? "Progress not reported"
    : `${formatMoneyShort(progress.raised, c.currency)} raised`;
  const modelLabel = c.campaign_model === "reward" ? "REWARD" : "DONATION";

  return (
    <Rise i={i} style={wide ? styles.wide : undefined}>
      <Press onPress={onPress} label={`Open project: ${c.title}`} style={styles.card}>
        <View style={styles.cover}>
          {cover?.file_url ? (
            <Image
              source={{ uri: mediaUrl(cover.file_url) }}
              style={StyleSheet.absoluteFill}
              contentFit="cover"
              transition={260}
              cachePolicy="memory-disk"
              accessibilityLabel={cover.alt_text || c.title}
            />
          ) : (
            <LinearGradient colors={[C.navy, "#0B4D97", C.blueDeep]} style={StyleSheet.absoluteFill} />
          )}
          <LinearGradient colors={["rgba(5,18,43,.40)", "transparent", "rgba(5,18,43,.16)"]} style={StyleSheet.absoluteFill} />
          <View style={styles.coverTop}>
            <View style={styles.categoryPill}>
              <Text numberOfLines={1} style={styles.categoryText}>{cap(c.category)}</Text>
            </View>
            {c.featured ? (
              <View style={styles.featuredPill}><Feather name="star" size={11} color="#8A5B00" /><Text style={styles.featuredText}>Featured</Text></View>
            ) : null}
          </View>
          <View style={styles.coverBottom}>
            <View style={styles.typePill}><Text style={styles.typeText}>{modelLabel}</Text></View>
            {deadline ? <Text style={styles.deadlineText}>{deadline}</Text> : null}
          </View>
        </View>

        <View style={styles.body}>
          <Text style={T.h3} numberOfLines={2}>{c.title}</Text>
          <Text style={styles.description} numberOfLines={2}>{c.short_description}</Text>
          <View style={styles.metaRow}>
            <Feather name="map-pin" size={12} color={C.textSecondary} />
            <Text numberOfLines={1} style={styles.metaText}>{[c.location, c.country === "NP" ? "Nepal" : c.country].filter(Boolean).join(", ") || "Location not specified"}</Text>
            <View style={{ flex: 1 }} />
            {c.creator_name ? <Text numberOfLines={1} style={[styles.metaText, { maxWidth: 122 }]}>by {c.creator_name}</Text> : null}
          </View>
          <View style={styles.progressSection}>
            <View style={styles.progressTop}>
              <Text numberOfLines={1} style={styles.raisedText}>{raisedLabel}</Text>
              <Text style={styles.goalText}>{progress.raised == null ? `Goal ${formatMoneyShort(progress.goal, c.currency)}` : `of ${formatMoneyShort(progress.goal, c.currency)}`}</Text>
            </View>
            <Bar pct={progress.pct} />
            <View style={styles.progressBottom}>
              <Text style={styles.supporterText}>
                {c.confirmed_supporter_count == null
                  ? (progress.raised == null ? "Confirmed progress not available" : "Supporter count unavailable")
                  : `${c.confirmed_supporter_count.toLocaleString()} supporter${c.confirmed_supporter_count === 1 ? "" : "s"}`}
              </Text>
              <View style={styles.openLabel}><Text style={styles.openLabelText}>View project</Text><Feather name="arrow-up-right" size={13} color={C.blueDeep} /></View>
            </View>
          </View>
        </View>
      </Press>
    </Rise>
  );
}

const styles = StyleSheet.create({
  wide: { width: 292 },
  card: { backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.border, overflow: "hidden", shadowColor: C.navy, shadowOffset: { width: 0, height: 3 }, shadowOpacity: 0.045, shadowRadius: 12, elevation: 1 },
  cover: { height: 174, backgroundColor: C.navy, overflow: "hidden" },
  coverTop: { position: "absolute", left: 12, right: 12, top: 12, flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  categoryPill: { backgroundColor: "rgba(255,255,255,.96)", borderRadius: R.pill, paddingHorizontal: 11, minHeight: 28, justifyContent: "center", maxWidth: 150 },
  categoryText: { color: C.navy, fontSize: 10.5, fontWeight: "800", letterSpacing: 0.35, textTransform: "uppercase" },
  featuredPill: { minHeight: 28, paddingHorizontal: 10, borderRadius: R.pill, backgroundColor: "#FFF3D6", alignItems: "center", flexDirection: "row", gap: 5 },
  featuredText: { color: "#805500", fontSize: 10.5, fontWeight: "800" },
  coverBottom: { position: "absolute", left: 12, right: 12, bottom: 12, flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  typePill: { borderRadius: R.pill, paddingHorizontal: 10, paddingVertical: 5, backgroundColor: "rgba(6,24,63,.72)" },
  typeText: { color: C.white, fontSize: 9.5, fontWeight: "800", letterSpacing: 0.9 },
  deadlineText: { color: C.white, fontSize: 11, fontWeight: "700", textShadowColor: "rgba(0,0,0,.35)", textShadowRadius: 5 },
  body: { padding: 15, gap: 8 },
  description: { color: C.textSecondary, fontSize: 12.5, lineHeight: 18 },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 5, minHeight: 20 },
  metaText: { color: C.textSecondary, fontSize: 10.5, flexShrink: 1 },
  progressSection: { borderTopWidth: 1, borderTopColor: C.border, paddingTop: 10, gap: 8 },
  progressTop: { flexDirection: "row", alignItems: "baseline", gap: 5 },
  raisedText: { color: C.navy, fontSize: 12.5, fontWeight: "900", flexShrink: 1 },
  goalText: { color: C.textSecondary, fontSize: 10.5, marginLeft: "auto" },
  progressBottom: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  supporterText: { color: C.textSecondary, fontSize: 10.5, flexShrink: 1 },
  openLabel: { flexDirection: "row", alignItems: "center", gap: 3 },
  openLabelText: { color: C.blueDeep, fontSize: 10.5, fontWeight: "800" },
});
