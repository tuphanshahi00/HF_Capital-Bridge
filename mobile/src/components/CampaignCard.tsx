import { Image } from "expo-image";
import { StyleSheet, Text, View } from "react-native";
import { mediaUrl } from "../api";
import { cap, coverOf, daysLeft, nprShort, progressOf } from "../format";
import { C, R, T } from "../theme";
import { Campaign } from "../types";
import { Bar, Press, Rise } from "./ui";

export function CampaignCard({ c, i = 0, onPress, wide }: { c: Campaign; i?: number; onPress: () => void; wide?: boolean }) {
  const cover = coverOf(c), p = progressOf(c), left = daysLeft(c.deadline);
  return (
    <Rise i={i} style={wide ? { width: 290 } : undefined}>
      <Press onPress={onPress} label={c.title} style={s.card}>
        <View style={s.img}>
          {cover ? <Image source={{ uri: mediaUrl(cover.file_url) }} style={StyleSheet.absoluteFill} contentFit="cover" transition={250} accessibilityLabel={cover.alt_text || c.title} /> : <View style={[StyleSheet.absoluteFill, { backgroundColor: C.mint }]} />}
          <View style={s.tag}><Text style={s.tagText}>{cap(c.category)}</Text></View>
        </View>
        <View style={{ padding: 14, gap: 8 }}>
          <Text style={T.h3} numberOfLines={2}>{c.title}</Text>
          <Text style={T.small} numberOfLines={2}>{c.short_description}</Text>
          <Bar pct={p.pct} />
          <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
            <Text style={{ fontSize: 13, fontWeight: "700", color: C.ink }}>{p.raised == null ? "Goal " + nprShort(p.goal) : `${nprShort(p.raised)} of ${nprShort(p.goal)}`}</Text>
            <Text style={T.small}>{left ?? `${p.pct}%`}</Text>
          </View>
        </View>
      </Press>
    </Rise>
  );
}
const s = StyleSheet.create({
  card: { backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, overflow: "hidden" },
  img: { height: 150, backgroundColor: C.mint },
  tag: { position: "absolute", left: 10, top: 10, backgroundColor: "rgba(255,255,255,.92)", borderRadius: 99, paddingHorizontal: 10, paddingVertical: 4 },
  tagText: { fontSize: 11.5, fontWeight: "700", color: C.forest },
});
