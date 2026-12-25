import { Image } from "expo-image";
import { StyleSheet, Text, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { Btn, Press } from "../components/ui";
import { C } from "../theme";

export function Welcome({ onGuest, onAuth }: { onGuest: () => void; onAuth: (mode: "login" | "register") => void }) {
  return (
    <SafeAreaView style={s.root}>
      <Animated.View entering={FadeInDown.duration(450)} style={s.top}>
        <Image source={require("../../assets/logo-horizontal.png")} style={{ width: 150, height: 26 }} contentFit="contain" accessibilityLabel="Capital Bridge" />
      </Animated.View>
      <Animated.View entering={FadeInDown.delay(80).duration(500)} style={s.card}>
        <Image source={require("../../assets/onboarding/city.webp")} style={StyleSheet.absoluteFill} contentFit="cover" />
      </Animated.View>
      <Animated.View entering={FadeInDown.delay(160).duration(500)} style={s.copy}>
        <Text style={s.title}>Back ideas that move Nepal forward</Text>
        <Text style={s.text}>Look around freely. Create an account when you want to follow, discuss or start a project.</Text>
      </Animated.View>
      <Animated.View entering={FadeInDown.delay(240).duration(500)} style={s.actions}>
        <Btn title="Create an account" onPress={() => onAuth("register")} />
        <Btn title="Sign in" kind="ghost" onPress={() => onAuth("login")} />
        <Press onPress={onGuest} label="Explore without an account" style={s.guest}>
          <Text style={s.guestText}>Explore without an account</Text>
        </Press>
      </Animated.View>
    </SafeAreaView>
  );
}
const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.white, paddingHorizontal: 20 },
  top: { height: 52, justifyContent: "center", paddingHorizontal: 2 },
  card: { flex: 1, maxHeight: 360, minHeight: 180, borderRadius: 28, overflow: "hidden", backgroundColor: C.mint, marginTop: 6 },
  copy: { marginTop: 24, gap: 10, paddingHorizontal: 4 },
  title: { color: C.ink, fontSize: 30, lineHeight: 36, fontWeight: "800", letterSpacing: -0.7 },
  text: { color: C.mute, fontSize: 16, lineHeight: 24 },
  actions: { gap: 10, paddingTop: 22, paddingBottom: 14 },
  guest: { alignItems: "center", paddingVertical: 12 },
  guestText: { color: C.forest, fontWeight: "700", fontSize: 15.5 },
});
