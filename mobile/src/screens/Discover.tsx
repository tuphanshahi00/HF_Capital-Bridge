import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useEffect, useState } from "react";
import { FlatList, ScrollView, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { get } from "../api";
import { CampaignCard } from "../components/CampaignCard";
import { Chip, Empty, Failed, Skeleton } from "../components/ui";
import { cap } from "../format";
import { RootStack } from "../nav";
import { C, R, T } from "../theme";
import { Campaign, CATEGORIES } from "../types";
import { useLoad } from "../useLoad";

const SORTS = [["newest", "Newest"], ["ending_soon", "Ending soon"], ["goal", "Biggest goal"]] as const;

export function Discover({ route }: { route: { params?: { category?: string } } }) {
  const root = useNavigation<NativeStackNavigationProp<RootStack>>();
  const [q, setQ] = useState("");
  const [dq, setDq] = useState("");
  const [cat, setCat] = useState(route.params?.category || "");
  const [sort, setSort] = useState<string>("newest");
  useEffect(() => { setCat(route.params?.category || ""); }, [route.params?.category]);
  useEffect(() => { const t = setTimeout(() => setDq(q.trim()), 350); return () => clearTimeout(t); }, [q]);
  const list = useLoad(async () => {
    const p = new URLSearchParams(); if (dq) p.set("q", dq); if (cat) p.set("category", cat); p.set("sort", sort);
    const d = await get<Campaign[] | { results: Campaign[] }>(`/campaigns/?${p}`);
    return Array.isArray(d) ? d : d.results || [];
  }, [dq, cat, sort]);
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top"]}>
      <View style={{ padding: 16, gap: 12 }}>
        <Text style={T.h1}>Discover</Text>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 10, height: 50, borderRadius: R.pill, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, paddingHorizontal: 16 }}>
          <Feather name="search" size={18} color={C.mute} />
          <TextInput value={q} onChangeText={setQ} placeholder="Search projects" placeholderTextColor="#8A958D" style={{ flex: 1, fontSize: 15, color: C.ink }} returnKeyType="search" accessibilityLabel="Search projects" />
          {q ? <Feather name="x" size={18} color={C.mute} onPress={() => setQ("")} /> : null}
        </View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
          <Chip label="All" on={!cat} onPress={() => setCat("")} />
          {CATEGORIES.map((c) => <Chip key={c} label={cap(c)} on={cat === c} onPress={() => setCat(cat === c ? "" : c)} />)}
        </ScrollView>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
          {SORTS.map(([k, l]) => <Chip key={k} label={l} on={sort === k} onPress={() => setSort(k)} />)}
        </ScrollView>
      </View>
      {list.loading && !list.data ? <View style={{ padding: 16, gap: 12 }}><Skeleton h={240} /><Skeleton h={240} /></View>
        : list.error && !list.data ? <Failed message={list.error} onRetry={list.reload} />
        : <FlatList data={list.data || []} keyExtractor={(c) => c.id} contentContainerStyle={{ padding: 16, paddingTop: 0, gap: 14 }}
            refreshing={list.refreshing} onRefresh={list.reload}
            renderItem={({ item, index }) => <CampaignCard c={item} i={index} onPress={() => root.navigate("Campaign", { slug: item.slug, title: item.title })} />}
            ListEmptyComponent={<Empty title="Nothing matches" text="Try a different word or clear the filters." />} />}
    </SafeAreaView>
  );
}
