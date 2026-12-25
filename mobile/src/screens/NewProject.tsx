import { Feather } from "@expo/vector-icons";
import { useState } from "react";
import { Alert, KeyboardAvoidingView, Platform, ScrollView, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { ApiError, post } from "../api";
import { Bar, Btn, Chip, Field, Notice, Press, Rise } from "../components/ui";
import { cap } from "../format";
import { C, T } from "../theme";
import { CATEGORIES } from "../types";

const slugify = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40);
const STEPS = ["Basics", "Goal", "Story"] as const;

export function NewProject({ navigation }: { navigation: any }) {
  const [step, setStep] = useState(0);
  const [f, setF] = useState({ title: "", short_description: "", category: "community", beneficiary_name: "", goal_amount: "", story: "" });
  const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  const set = (k: keyof typeof f) => (v: string) => setF((p) => ({ ...p, [k]: v }));
  const valid = [f.title.trim().length >= 5 && f.short_description.trim().length >= 20, !!f.beneficiary_name.trim() && Number(f.goal_amount) >= 1000, true][step];

  const create = async (attempt = 0): Promise<void> => {
    setBusy(true); setErr(null);
    try {
      await post("/campaigns/", { ...f, goal_amount: String(Number(f.goal_amount)), campaign_model: "donation", currency: "NPR", slug: `${slugify(f.title) || "project"}-${Math.random().toString(36).slice(2, 7)}` });
      Alert.alert("Draft saved", "Your project is saved as a draft. Add budget, milestones, images and evidence from the website dashboard, then submit it for review.", [{ text: "OK", onPress: () => navigation.goBack() }]);
    } catch (e) {
      const slugTaken = e instanceof ApiError && !!(e.body as Record<string, unknown> | undefined)?.slug;
      if (slugTaken && attempt < 2) return create(attempt + 1);
      setErr(e instanceof Error ? e.message : "Couldn't save the project.");
    } finally { setBusy(false); }
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={{ padding: 20, gap: 16 }} keyboardShouldPersistTaps="handled">
          <Press onPress={() => navigation.goBack()} label="Close" style={{ alignSelf: "flex-start", padding: 6 }}><Feather name="x" size={24} color={C.ink} /></Press>
          <Text style={T.small}>Step {step + 1} of {STEPS.length} · {STEPS[step]}</Text>
          <Bar pct={((step + 1) / STEPS.length) * 100} />
          {err && <Notice tone="bad">{err}</Notice>}
          <Rise key={step} style={{ gap: 14 }}>
            {step === 0 && <>
              <Text style={T.h1}>What's your idea?</Text>
              <Field label="Project title" value={f.title} onChangeText={set("title")} maxLength={120} hint="At least 5 characters." />
              <Field label="One-line summary" value={f.short_description} onChangeText={set("short_description")} multiline maxLength={280} hint="At least 20 characters. Shown on project cards." />
              <Text style={{ fontWeight: "700", color: C.ink }}>Category</Text>
              <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>{CATEGORIES.map((c) => <Chip key={c} label={cap(c)} on={f.category === c} onPress={() => set("category")(c)} />)}</View>
            </>}
            {step === 1 && <>
              <Text style={T.h1}>Who benefits, and how much?</Text>
              <Field label="Beneficiary or community" value={f.beneficiary_name} onChangeText={set("beneficiary_name")} />
              <Field label="Funding goal (NPR)" value={f.goal_amount} onChangeText={(v) => set("goal_amount")(v.replace(/[^0-9]/g, ""))} keyboardType="number-pad" hint="Minimum NPR 1,000. You can refine the budget later." />
            </>}
            {step === 2 && <>
              <Text style={T.h1}>Tell the story</Text>
              <Field label="Story (optional now)" value={f.story} onChangeText={set("story")} multiline hint="You can write the full story later on the website dashboard." />
              <Notice>Saving creates a private draft. Projects are only public after a person reviews them.</Notice>
            </>}
          </Rise>
          <View style={{ flexDirection: "row", gap: 10 }}>
            {step > 0 && <View style={{ flex: 1 }}><Btn title="Back" kind="ghost" onPress={() => setStep(step - 1)} /></View>}
            <View style={{ flex: 2 }}>{step < STEPS.length - 1 ? <Btn title="Continue" disabled={!valid} onPress={() => setStep(step + 1)} /> : <Btn title="Save draft" loading={busy} onPress={() => create()} />}</View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
