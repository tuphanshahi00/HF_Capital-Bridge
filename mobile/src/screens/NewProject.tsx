import { Feather } from "@expo/vector-icons";
import * as ImagePicker from "expo-image-picker";
import { Image } from "expo-image";
import { useRef, useState } from "react";
import { Alert, KeyboardAvoidingView, Platform, ScrollView, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { ApiError, post, uploadWithProgress } from "../api";
import { Bar, Btn, Chip, Field, Notice, Press, Rise } from "../components/ui";
import { cap } from "../format";
import { C, T } from "../theme";
import { CATEGORIES } from "../types";

const slugify = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40);
const STEPS = ["Basics", "Goal", "Story", "Photo"] as const;

export function NewProject({ navigation }: { navigation: any }) {
  const [step, setStep] = useState(0);
  const [f, setF] = useState({ title: "", short_description: "", category: "community", beneficiary_name: "", goal_amount: "", story: "" });
  const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  const set = (k: keyof typeof f) => (v: string) => setF((p) => ({ ...p, [k]: v }));
  const valid = [f.title.trim().length >= 5 && f.short_description.trim().length >= 20, !!f.beneficiary_name.trim() && Number(f.goal_amount) >= 1000, f.story.trim().length >= 30, true][step];

  const [photo, setPhoto] = useState<ImagePicker.ImagePickerAsset | null>(null);
  const [progress, setProgress] = useState<number | null>(null);
  // Remembered across retries so a failed upload or publish never creates a second project.
  const draft = useRef<{ slug: string; photoSent: boolean } | null>(null);

  const pick = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) { setErr("Allow photo access in your phone settings to add a cover."); return; }
    const result = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], allowsEditing: true, aspect: [16, 10], quality: 0.8 });
    if (!result.canceled) { setPhoto(result.assets[0]); setErr(null); if (draft.current) draft.current.photoSent = false; }
  };

  const createDraft = async (attempt = 0): Promise<string> => {
    const slug = `${slugify(f.title) || "project"}-${Math.random().toString(36).slice(2, 7)}`;
    try {
      await post("/campaigns/", { ...f, goal_amount: String(Number(f.goal_amount)), campaign_model: "donation", currency: "NPR", slug });
      return slug;
    } catch (e) {
      const slugTaken = e instanceof ApiError && !!(e.body as Record<string, unknown> | undefined)?.slug;
      if (slugTaken && attempt < 2) return createDraft(attempt + 1);
      throw e;
    }
  };

  const save = async (publish: boolean) => {
    setBusy(true); setErr(null);
    try {
      if (!draft.current) draft.current = { slug: await createDraft(), photoSent: false };
      const { slug } = draft.current;
      if (photo && !draft.current.photoSent) {
        const form = new FormData();
        const type = photo.mimeType || "image/jpeg";
        const name = `cover.${type === "image/png" ? "png" : type === "image/webp" ? "webp" : "jpg"}`;
        if (Platform.OS === "web") form.append("file", await (await fetch(photo.uri)).blob(), name);
        else form.append("file", { uri: photo.uri, name, type } as unknown as Blob);
        form.append("kind", "cover");
        form.append("alt_text", f.title.trim());
        setProgress(0);
        await uploadWithProgress(`/campaigns/${slug}/media/`, form, setProgress);
        draft.current.photoSent = true;
        setProgress(null);
      }
      if (!publish) {
        Alert.alert("Draft saved", "Only you can see it. Submit it for review when it is ready.");
        navigation.replace("MyProjects");
        return;
      }
      const result = await post<{ status: string }>(`/campaigns/${slug}/submit/`, { confirm_accuracy: true });
      if (result.status === "published") {
        Alert.alert("Your project is live", "Anyone can now find it in Explore.");
        navigation.replace("Campaign", { slug, title: f.title.trim() });
      } else {
        Alert.alert("Sent for review", "You can follow its status in My projects.");
        navigation.replace("MyProjects");
      }
    } catch (e) {
      if (e instanceof ApiError && (e.body as Record<string, unknown> | undefined)?.submission_requirements) {
        Alert.alert("Draft saved", "To submit for review, add your budget, milestones and beneficiary consent document on the website.");
        navigation.replace("MyProjects");
        return;
      }
      const message = e instanceof Error ? e.message : "Couldn't save the project.";
      setErr(draft.current ? `${message} Your draft is saved; tap again to retry.` : message);
    } finally { setBusy(false); setProgress(null); }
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
              <Field label="Story" value={f.story} onChangeText={set("story")} multiline hint="At least 30 characters. What will you do, and why does it matter?" />
            </>}
            {step === 3 && <>
              <Text style={T.h1}>Add a cover photo</Text>
              <Text style={T.body}>Optional, but a real photo helps people trust your idea.</Text>
              <Press onPress={busy ? undefined : pick} label={photo ? "Change cover photo" : "Choose cover photo"} style={{ aspectRatio: 16 / 10, borderRadius: 20, borderWidth: 1, borderStyle: photo ? "solid" : "dashed", borderColor: C.line, backgroundColor: C.white, overflow: "hidden", alignItems: "center", justifyContent: "center", gap: 8 }}>
                {photo ? <Image source={{ uri: photo.uri }} style={{ width: "100%", height: "100%" }} contentFit="cover" /> : <><Feather name="image" size={32} color={C.forest} /><Text style={T.h3}>Choose from gallery</Text></>}
              </Press>
              {progress !== null && <View style={{ gap: 6 }} accessibilityLiveRegion="polite"><Text style={T.small}>{progress < 100 ? `Uploading photo ${progress}%` : "Saving photo…"}</Text><Bar pct={progress} /></View>}
              <Notice>Our team reviews every project (usually 24–48 hours) before it is published.</Notice>
            </>}
          </Rise>
          <View style={{ flexDirection: "row", gap: 10 }}>
            {step > 0 && !draft.current && <View style={{ flex: 1 }}><Btn title="Back" kind="ghost" onPress={() => setStep(step - 1)} /></View>}
            <View style={{ flex: 2 }}>{step < STEPS.length - 1 ? <Btn title="Continue" disabled={!valid} onPress={() => setStep(step + 1)} /> : <Btn title="Submit for review" loading={busy} onPress={() => save(true)} />}</View>
          </View>
          {step === STEPS.length - 1 && <Btn title="Save as draft" kind="ghost" disabled={busy} onPress={() => save(false)} />}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
