import { Feather } from "@expo/vector-icons";
import * as ImagePicker from "expo-image-picker";
import { useEffect, useState } from "react";
import { Alert, KeyboardAvoidingView, Platform, ScrollView, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { ApiError, get, patch, post, upload } from "../api";
import { Btn, Chip, Failed, Field, Notice, Press, Skeleton } from "../components/ui";
import { C, T } from "../theme";
import { useLoad } from "../useLoad";

type Row = { id?: string; label?: string; amount?: string; title?: string; description?: string };
type Studio = {
  title: string; story: string; status: string; beneficiary_relationship?: string; beneficiary_consent?: boolean; review_note?: string;
  budget_items: Row[]; milestones: Row[]; media: Array<{ kind: string }>;
};

export function FinishProject({ route, navigation }: { route: { params: { slug: string } }; navigation: any }) {
  const { slug } = route.params;
  const l = useLoad(() => get<Studio>(`/campaigns/${slug}/studio/`), [slug]);
  const docs = useLoad(async () => { const r = await get<unknown[] | { results: unknown[] }>(`/campaigns/${slug}/evidence/`); return Array.isArray(r) ? r : r.results; }, [slug]);
  const [f, setF] = useState({ story: "", relation: "", consent: false, item: "", amount: "", step: "", detail: "" });
  const [busy, setBusy] = useState(""), [error, setError] = useState("");
  const set = (k: keyof typeof f) => (v: string | boolean) => setF((old) => ({ ...old, [k]: v }));
  const d = l.data;
  const loaded = !!d;
  useEffect(() => { if (d) setF((old) => ({ ...old, story: d.story, relation: d.beneficiary_relationship || "", consent: !!d.beneficiary_consent })); }, [loaded]); // eslint-disable-line react-hooks/exhaustive-deps

  const run = async (name: string, fn: () => Promise<unknown>) => {
    setBusy(name); setError("");
    try { await fn(); }
    catch (e) {
      const needs = e instanceof ApiError ? (e.body as { submission_requirements?: Record<string, string> } | undefined)?.submission_requirements : undefined;
      setError(needs ? Object.values(needs).join("\n") : e instanceof Error ? e.message : "Something went wrong.");
    } finally { setBusy(""); }
  };
  const save = async () => {
    const body: Record<string, unknown> = { story: f.story, beneficiary_relationship: f.relation, beneficiary_consent: f.consent };
    if (f.item.trim() && f.amount) body.budget_items = [...(d?.budget_items || []), { label: f.item.trim(), amount: f.amount }];
    if (f.step.trim() && f.detail.trim()) body.milestones = [...(d?.milestones || []), { title: f.step.trim(), description: f.detail.trim() }];
    await patch(`/campaigns/${slug}/studio/`, body);
    setF((old) => ({ ...old, item: "", amount: "", step: "", detail: "" }));
    await l.reload();
  };
  const pick = (name: "cover" | "consent") => run(name, async () => {
    const r = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], quality: 0.8 });
    if (r.canceled) return;
    const a = r.assets[0], type = a.mimeType || "image/jpeg";
    const file = `${name}.${type === "image/png" ? "png" : type === "image/webp" ? "webp" : "jpg"}`;
    const form = new FormData();
    if (Platform.OS === "web") form.append("file", await (await fetch(a.uri)).blob(), file);
    else form.append("file", { uri: a.uri, name: file, type } as unknown as Blob);
    form.append(name === "cover" ? "kind" : "evidence_type", name === "cover" ? "cover" : "beneficiary_consent");
    await upload(`/campaigns/${slug}/${name === "cover" ? "media" : "evidence"}/`, form);
    await Promise.all([l.reload(), docs.reload()]);
  });
  const submit = () => run("submit", async () => {
    await save();
    await post(`/campaigns/${slug}/submit/`, { confirm_accuracy: true });
    Alert.alert("Sent for review", "Our team usually replies within 24–48 hours.");
    navigation.goBack();
  });

  const done = (ok: boolean, text: string) => (
    <View style={{ flexDirection: "row", gap: 8, alignItems: "center" }}><Feather name={ok ? "check-circle" : "circle"} size={18} color={ok ? C.forest : C.line} /><Text style={T.body}>{text}</Text></View>
  );

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={{ flex: 1 }}>
        <View style={{ padding: 16, flexDirection: "row", alignItems: "center", gap: 12 }}>
          <Press onPress={() => navigation.goBack()} label="Back"><Feather name="arrow-left" size={24} color={C.ink} /></Press>
          <Text style={[T.h2, { flex: 1 }]} numberOfLines={1}>{d?.title || "Finish project"}</Text>
        </View>
        {!d ? (l.error ? <Failed message={l.error} onRetry={l.reload} /> : <View style={{ padding: 16 }}><Skeleton h={200} /></View>) : (
          <ScrollView contentContainerStyle={{ padding: 16, gap: 14 }} keyboardShouldPersistTaps="handled">
            {d.review_note ? <Notice tone="warn">{`Reviewer: ${d.review_note}`}</Notice> : null}
            <Field label="Story and purpose" value={f.story} onChangeText={set("story")} multiline />
            <Field label="Your relationship to the beneficiary" value={f.relation} onChangeText={set("relation")} />
            <Chip label="The beneficiary agreed to share their information" on={f.consent} onPress={() => set("consent")(!f.consent)} />
            <Text style={T.h3}>Budget</Text>
            {d.budget_items.map((b, i) => <Text key={b.id || i} style={T.body}>{b.label}: NPR {b.amount}</Text>)}
            <Field label="Add budget item" value={f.item} onChangeText={set("item")} />
            <Field label="Amount (NPR)" value={f.amount} onChangeText={(v) => set("amount")(v.replace(/[^0-9]/g, ""))} keyboardType="number-pad" />
            <Text style={T.h3}>Milestones</Text>
            {d.milestones.map((m, i) => <Text key={m.id || i} style={T.body}>{m.title}</Text>)}
            <Field label="Add milestone" value={f.step} onChangeText={set("step")} />
            <Field label="Milestone details" value={f.detail} onChangeText={set("detail")} multiline />
            <Btn title="Save" kind="ghost" loading={busy === "save"} disabled={!!busy} onPress={() => run("save", save)} />
            {done(d.media.some((m) => m.kind === "cover"), "Cover photo")}
            <Btn title="Choose cover photo" kind="ghost" loading={busy === "cover"} disabled={!!busy} onPress={() => pick("cover")} />
            {done(!!docs.data?.length, "Consent document")}
            <Btn title="Upload photo of consent letter" kind="ghost" loading={busy === "consent"} disabled={!!busy} onPress={() => pick("consent")} />
            {error ? <Notice tone="bad">{error}</Notice> : null}
            <Btn title="Submit for review" loading={busy === "submit"} disabled={!!busy} onPress={submit} />
          </ScrollView>
        )}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
