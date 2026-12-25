import * as Haptics from "expo-haptics";
import { ReactNode, useEffect } from "react";
import { ActivityIndicator, Pressable, StyleProp, StyleSheet, Text, TextInput, TextInputProps, View, ViewStyle } from "react-native";
import Animated, { FadeInDown, useAnimatedStyle, useSharedValue, withSpring, withTiming } from "react-native-reanimated";
import { C, R, T } from "../theme";

const AP = Animated.createAnimatedComponent(Pressable);

export function Press({ onPress, style, children, disabled, label }: { onPress?: () => void; style?: StyleProp<ViewStyle>; children: ReactNode; disabled?: boolean; label?: string }) {
  const s = useSharedValue(1);
  const a = useAnimatedStyle(() => ({ transform: [{ scale: s.value }] }));
  return (
    <AP accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress}
      onPressIn={() => { s.value = withSpring(0.97, { damping: 18, stiffness: 320 }); }}
      onPressOut={() => { s.value = withSpring(1, { damping: 14, stiffness: 260 }); }}
      style={[a, style, disabled && { opacity: 0.55 }]}>{children}</AP>
  );
}

export function Btn({ title, onPress, kind = "primary", loading, disabled, icon }: { title: string; onPress?: () => void; kind?: "primary" | "ghost" | "light" | "ink" | "outline"; loading?: boolean; disabled?: boolean; icon?: ReactNode }) {
  const bg = kind === "primary" ? C.forest : kind === "ink" ? C.ink : kind === "light" ? C.white : "transparent";
  const fg = kind === "outline" ? C.white : kind === "ghost" ? C.forest : kind === "light" ? C.ink : C.white;
  return (
    <Press disabled={disabled || loading} label={title} onPress={() => { void Haptics.selectionAsync().catch(() => {}); onPress?.(); }}
      style={[st.btn, { backgroundColor: bg }, kind === "ghost" && { borderWidth: 1, borderColor: C.line }, kind === "outline" && { borderWidth: 1.5, borderColor: "rgba(255,255,255,.7)" }]}>
      {loading ? <ActivityIndicator color={fg} /> : <>{icon}<Text style={[st.btnText, { color: fg }]}>{title}</Text></>}
    </Press>
  );
}

export function Field({ label, error, hint, ...p }: TextInputProps & { label: string; error?: string | null; hint?: string }) {
  return (
    <View style={{ gap: 6 }}>
      <Text style={st.label}>{label}</Text>
      <TextInput placeholderTextColor="#8A958D" {...p} style={[st.input, error ? { borderColor: C.danger } : null, p.multiline && { height: 120, textAlignVertical: "top", paddingTop: 12 }]} />
      {error ? <Text style={{ color: C.danger, fontSize: 12.5 }}>{error}</Text> : hint ? <Text style={T.small}>{hint}</Text> : null}
    </View>
  );
}

export function Chip({ label, on, onPress }: { label: string; on?: boolean; onPress?: () => void }) {
  return (
    <Press onPress={onPress} label={label} style={[st.chip, on && { backgroundColor: C.ink, borderColor: C.ink }]}>
      <Text style={{ color: on ? C.white : C.ink, fontWeight: "600", fontSize: 13 }}>{label}</Text>
    </Press>
  );
}

export function Bar({ pct }: { pct: number }) {
  const w = useSharedValue(0);
  useEffect(() => { w.value = withTiming(pct, { duration: 900 }); }, [pct, w]);
  const a = useAnimatedStyle(() => ({ width: `${w.value}%` }));
  return <View style={st.track}><Animated.View style={[st.fill, a]} /></View>;
}

export function Rise({ i = 0, children, style }: { i?: number; children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <Animated.View entering={FadeInDown.delay(Math.min(i, 8) * 70).duration(420).springify().damping(18)} style={style}>{children}</Animated.View>;
}

export function Notice({ tone = "info", children }: { tone?: "info" | "warn" | "bad" | "good"; children: ReactNode }) {
  const bg = tone === "bad" ? "#FBE9E7" : tone === "warn" ? C.amber : tone === "good" ? C.mint : "#EEF2EF";
  return <View style={{ backgroundColor: bg, borderRadius: R.md, padding: 12 }}><Text style={{ color: C.ink, fontSize: 13.5, lineHeight: 19 }}>{children}</Text></View>;
}

export function Empty({ title, text, action }: { title: string; text: string; action?: ReactNode }) {
  return (
    <View style={{ alignItems: "center", padding: 32, gap: 8 }}>
      <Text style={T.h3}>{title}</Text>
      <Text style={[T.small, { textAlign: "center" }]}>{text}</Text>
      {action}
    </View>
  );
}

export function Failed({ message, onRetry }: { message: string; onRetry: () => void }) {
  return <Empty title="Couldn't load this" text={message} action={<View style={{ marginTop: 8, width: 160 }}><Btn title="Try again" kind="ghost" onPress={onRetry} /></View>} />;
}

export function Skeleton({ h = 120, style }: { h?: number; style?: StyleProp<ViewStyle> }) {
  const o = useSharedValue(0.5);
  useEffect(() => { let on = true; const loop = () => { if (!on) return; o.value = withTiming(o.value > 0.7 ? 0.45 : 0.9, { duration: 700 }); setTimeout(loop, 720); }; loop(); return () => { on = false; }; }, [o]);
  const a = useAnimatedStyle(() => ({ opacity: o.value }));
  return <Animated.View style={[{ height: h, borderRadius: R.lg, backgroundColor: "#E3E9E4" }, a, style]} />;
}

const st = StyleSheet.create({
  btn: { minHeight: 50, borderRadius: R.pill, paddingHorizontal: 22, flexDirection: "row", gap: 8, alignItems: "center", justifyContent: "center" },
  btnText: { fontWeight: "700", fontSize: 15.5 },
  label: { fontSize: 13, fontWeight: "700", color: C.ink },
  input: { minHeight: 50, borderRadius: R.md, borderWidth: 1, borderColor: C.line, backgroundColor: C.white, paddingHorizontal: 14, fontSize: 15, color: C.ink },
  chip: { paddingHorizontal: 14, height: 36, borderRadius: R.pill, borderWidth: 1, borderColor: C.line, backgroundColor: C.white, alignItems: "center", justifyContent: "center" },
  track: { height: 6, borderRadius: 6, backgroundColor: C.mint, overflow: "hidden" },
  fill: { height: 6, borderRadius: 6, backgroundColor: C.sage },
});
