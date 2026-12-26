import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useEffect, useMemo, useState } from "react";
import { FlatList, Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { get } from "../api";
import { CampaignCard } from "../components/CampaignCard";
import { Btn, Chip, Empty, Failed, Press, Skeleton } from "../components/ui";
import { cap } from "../format";
import { RootStack } from "../nav";
import { C, R, T } from "../theme";
import { Campaign, CATEGORIES } from "../types";
import { useLoad } from "../useLoad";
import { buildCampaignSearchPath, campaignRows, countActiveCampaignFilters } from "../discovery";

const SORTS = [
  { key: "newest", label: "Newest" },
  { key: "ending_soon", label: "Ending soon" },
  { key: "goal", label: "Largest goal" },
] as const;

export function Discover({ route }: { route: { params?: { category?: string } } }) {
  const root = useNavigation<NativeStackNavigationProp<RootStack>>();
  const [q, setQ] = useState("");
  const [dq, setDq] = useState("");
  const [cat, setCat] = useState(route.params?.category || "");
  const [sort, setSort] = useState<string>("newest");
  const [country, setCountry] = useState("");
  const [model, setModel] = useState("");
  const [filterOpen, setFilterOpen] = useState(false);
  const [draftCountry, setDraftCountry] = useState("");
  const [draftModel, setDraftModel] = useState("");

  useEffect(() => { setCat(route.params?.category || ""); }, [route.params?.category]);
  useEffect(() => {
    const timer = setTimeout(() => setDq(q.trim()), 320);
    return () => clearTimeout(timer);
  }, [q]);

  const path = useMemo(() => buildCampaignSearchPath({
    q: dq,
    category: cat,
    country,
    campaign_model: model,
    sort,
  }), [dq, cat, country, model, sort]);
  const list = useLoad(async () => campaignRows(await get<Campaign[] | { results?: Campaign[] }>(path)), [path]);
  const activeFilters = countActiveCampaignFilters({ category: cat, country, campaign_model: model });
  const hasSearch = !!dq;

  const openFilters = () => {
    setDraftCountry(country);
    setDraftModel(model);
    setFilterOpen(true);
  };
  const applyFilters = () => {
    setCountry(draftCountry);
    setModel(draftModel);
    setFilterOpen(false);
  };
  const clearFilters = () => {
    setCat(""); setCountry(""); setModel(""); setSort("newest"); setQ(""); setDq("");
    setFilterOpen(false);
  };

  const header = (
    <View style={styles.header}>
      <View style={styles.titleRow}>
        <View style={{ flex: 1, gap: 3 }}>
          <Text style={T.h1}>Explore projects</Text>
          <Text style={T.small}>Discover public projects from communities and creators.</Text>
        </View>
        <View style={styles.titleIcon}><Feather name="compass" size={20} color={C.blueDeep} /></View>
      </View>

      <View style={styles.searchBox}>
        <Feather name="search" size={18} color={C.textSecondary} />
        <TextInput
          value={q}
          onChangeText={setQ}
          placeholder="Search title, description or beneficiary"
          placeholderTextColor={C.textSecondary}
          style={styles.searchInput}
          returnKeyType="search"
          accessibilityLabel="Search project title, description or beneficiary"
          clearButtonMode="never"
        />
        {q.length > 0 ? (
          <Pressable accessibilityRole="button" accessibilityLabel="Clear search" hitSlop={8} onPress={() => setQ("")}>
            <Feather name="x-circle" size={18} color={C.textSecondary} />
          </Pressable>
        ) : null}
      </View>

      <View style={styles.subheadingRow}>
        <Text style={styles.filterLabel}>Browse by cause</Text>
        <Press onPress={() => setCat("")} label="Clear category filter">
          {cat ? <Text style={styles.clearText}>Clear</Text> : null}
        </Press>
      </View>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
        <Chip label="All causes" on={!cat} onPress={() => setCat("")} />
        {CATEGORIES.map((category) => (
          <Chip key={category} label={cap(category)} on={cat === category} onPress={() => setCat(cat === category ? "" : category)} />
        ))}
      </ScrollView>

      <View style={styles.controlsRow}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.sortRow}>
          {SORTS.map((item) => (
            <Chip key={item.key} label={item.label} on={sort === item.key} onPress={() => setSort(item.key)} />
          ))}
        </ScrollView>
        <Press onPress={openFilters} label={`More filters${activeFilters ? `, ${activeFilters} active` : ""}`} style={styles.filterButton}>
          <Feather name="sliders" size={16} color={C.navy} />
          <Text style={styles.filterButtonText}>Filters</Text>
          {activeFilters > 0 ? <View style={styles.filterCount}><Text style={styles.filterCountText}>{activeFilters}</Text></View> : null}
        </Press>
      </View>
      <View style={styles.resultsRow}>
        <Text style={styles.resultsText}>{list.loading && !list.data ? "Finding projects…" : `${list.data?.length ?? 0} projects`}</Text>
        <View style={styles.reviewedRow}><Feather name="shield" size={12} color={C.success} /><Text style={styles.reviewedText}>Public listings</Text></View>
      </View>
      {list.error && list.data ? <Text style={styles.refreshWarning}>Couldn't refresh. Showing the last loaded results.</Text> : null}
    </View>
  );

  return (
    <SafeAreaView style={styles.screen} edges={["top"]}>
      {list.loading && !list.data ? (
        <>
          {header}
          <View style={styles.loadingList}><Skeleton h={255} /><Skeleton h={255} /></View>
        </>
      ) : list.error && !list.data ? (
        <>
          {header}
          <Failed message={list.error} onRetry={list.reload} />
        </>
      ) : (
        <FlatList
          data={list.data || []}
          keyExtractor={(campaign) => campaign.id}
          ListHeaderComponent={header}
          contentContainerStyle={styles.listContent}
          showsVerticalScrollIndicator={false}
          refreshing={list.refreshing}
          onRefresh={list.reload}
          renderItem={({ item, index }) => (
            <CampaignCard c={item} i={index} onPress={() => root.navigate("Campaign", { slug: item.slug, title: item.title })} />
          )}
          ListEmptyComponent={
            <Empty
              title="No projects match these filters"
              text={hasSearch || activeFilters ? "Try another search or clear a filter to see more public projects." : "There are no public projects to show right now. New projects appear after review and publishing."}
              action={
                <View style={{ width: 180, marginTop: 8 }}>
                  <Btn title="Clear all filters" kind="ghost" onPress={clearFilters} />
                </View>
              }
            />
          }
        />
      )}

      <Modal visible={filterOpen} transparent animationType="slide" statusBarTranslucent onRequestClose={() => setFilterOpen(false)}>
        <View style={styles.modalRoot}>
          <Pressable style={StyleSheet.absoluteFill} onPress={() => setFilterOpen(false)} accessibilityRole="button" accessibilityLabel="Close filters" />
          <SafeAreaView edges={["bottom"]} style={styles.filterSheet}>
            <View style={styles.sheetHandle} />
            <View style={styles.sheetHeading}>
              <View style={{ flex: 1, gap: 2 }}>
                <Text style={T.h2}>Refine discovery</Text>
                <Text style={T.small}>Choose the public projects you want to see.</Text>
              </View>
              <Press onPress={() => setFilterOpen(false)} label="Close filter panel" style={styles.closeButton}><Feather name="x" size={19} color={C.ink} /></Press>
            </View>

            <Text style={styles.filterSectionTitle}>Project type</Text>
            <View style={styles.optionRow}>
              <Chip label="All types" on={!draftModel} onPress={() => setDraftModel("")} />
              <Chip label="Donation" on={draftModel === "donation"} onPress={() => setDraftModel("donation")} />
              <Chip label="Reward" on={draftModel === "reward"} onPress={() => setDraftModel("reward")} />
            </View>
            <Text style={styles.filterHint}>Equity and lending projects are not available in this release.</Text>

            <Text style={styles.filterSectionTitle}>Location</Text>
            <View style={styles.optionRow}>
              <Chip label="All countries" on={!draftCountry} onPress={() => setDraftCountry("")} />
              <Chip label="Nepal" on={draftCountry === "NP"} onPress={() => setDraftCountry("NP")} />
            </View>

            <View style={styles.sheetActions}>
              <View style={{ flex: 1 }}><Btn title="Reset" kind="ghost" onPress={() => { setDraftCountry(""); setDraftModel(""); }} /></View>
              <View style={{ flex: 1.5 }}><Btn title="Apply filters" onPress={applyFilters} /></View>
            </View>
          </SafeAreaView>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: C.canvas },
  header: { paddingHorizontal: 18, paddingTop: 12, paddingBottom: 14, gap: 14 },
  titleRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  titleIcon: { width: 44, height: 44, borderRadius: 15, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" },
  searchBox: { minHeight: 54, borderRadius: R.pill, backgroundColor: C.white, borderWidth: 1, borderColor: C.border, flexDirection: "row", alignItems: "center", paddingHorizontal: 16, gap: 10 },
  searchInput: { flex: 1, minHeight: 48, fontSize: 14, color: C.ink },
  subheadingRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  filterLabel: { color: C.ink, fontSize: 13, fontWeight: "800" },
  clearText: { color: C.blueDeep, fontSize: 12, fontWeight: "700" },
  chipRow: { gap: 8, paddingRight: 16 },
  controlsRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  sortRow: { gap: 7, paddingRight: 2 },
  filterButton: { minHeight: 44, paddingHorizontal: 12, borderRadius: R.pill, borderWidth: 1, borderColor: C.border, backgroundColor: C.white, flexDirection: "row", alignItems: "center", gap: 6 },
  filterButtonText: { fontSize: 12, fontWeight: "800", color: C.navy },
  filterCount: { minWidth: 18, height: 18, borderRadius: 9, backgroundColor: C.blue, alignItems: "center", justifyContent: "center", paddingHorizontal: 4 },
  filterCountText: { color: C.white, fontSize: 10, fontWeight: "800" },
  resultsRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingTop: 2 },
  resultsText: { color: C.ink, fontSize: 12, fontWeight: "800" },
  reviewedRow: { flexDirection: "row", alignItems: "center", gap: 4 },
  reviewedText: { color: C.success, fontSize: 11, fontWeight: "700" },
  refreshWarning: { color: C.warn, fontSize: 12 },
  listContent: { paddingBottom: 28, gap: 14 },
  loadingList: { paddingHorizontal: 18, gap: 14 },
  modalRoot: { flex: 1, backgroundColor: "rgba(6,24,63,.48)", justifyContent: "flex-end" },
  filterSheet: { backgroundColor: C.white, borderTopLeftRadius: 26, borderTopRightRadius: 26, paddingHorizontal: 20, paddingTop: 12, gap: 16 },
  sheetHandle: { alignSelf: "center", width: 42, height: 4, borderRadius: 99, backgroundColor: C.border },
  sheetHeading: { flexDirection: "row", alignItems: "center", gap: 12 },
  closeButton: { width: 42, height: 42, borderRadius: 21, backgroundColor: C.surfaceSubtle, alignItems: "center", justifyContent: "center" },
  filterSectionTitle: { color: C.ink, fontSize: 14, fontWeight: "800", marginBottom: -7 },
  optionRow: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  filterHint: { color: C.textSecondary, fontSize: 11.5, marginTop: -10 },
  sheetActions: { flexDirection: "row", gap: 10, marginTop: 4 },
});
