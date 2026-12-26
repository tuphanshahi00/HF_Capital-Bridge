import { Feather } from "@expo/vector-icons";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Animated, { FadeIn, FadeInDown, FadeInUp, useReducedMotion } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { Btn, Press } from "../components/ui";
import { C, R } from "../theme";

export function Welcome({ onGuest, onAuth }: { onGuest: () => void; onAuth: (mode: "login" | "register") => void }) {
  const reduceMotion = useReducedMotion();
  const enter = (delay: number) => reduceMotion ? undefined : FadeInDown.delay(delay).duration(430);

  return (
    <SafeAreaView style={styles.safe} edges={["top", "bottom"]}>
      <ScrollView contentContainerStyle={styles.scroll} showsVerticalScrollIndicator={false}>
        <Animated.View entering={enter(40)} style={styles.top}>
          <Image
            source={require("../../assets/logo-horizontal.png")}
            style={styles.logo}
            contentFit="contain"
            accessibilityLabel="Capital Bridge"
          />
          <View style={styles.topPill}><View style={styles.pillDot} /><Text style={styles.pillText}>A BRIDGE TO POSSIBILITY</Text></View>
        </Animated.View>

        <Animated.View entering={reduceMotion ? undefined : FadeIn.duration(650)} style={styles.hero}>
          <Image source={require("../../assets/onboarding/city.webp")} style={StyleSheet.absoluteFill} contentFit="cover" />
          <LinearGradient
            colors={["rgba(6,23,45,0.08)", "rgba(6,23,45,0.38)", "rgba(6,23,45,0.9)"]}
            locations={[0, 0.48, 1]}
            style={StyleSheet.absoluteFill}
          />
          <View style={styles.heroOrbit} />
          <Animated.View entering={reduceMotion ? undefined : FadeInUp.delay(180).duration(650)} style={styles.heroCopy}>
            <View style={styles.heroTag}><Feather name="users" size={13} color={C.white} /><Text style={styles.heroTagText}>IDEAS GROW TOGETHER</Text></View>
            <Text style={styles.heroTitle}>Build what matters. Together.</Text>
            <Text style={styles.heroDescription}>Discover meaningful projects, follow their progress and bring your own idea forward.</Text>
          </Animated.View>
          <View style={styles.heroMark}><Feather name="arrow-up-right" size={18} color={C.white} /></View>
        </Animated.View>

        <Animated.View entering={enter(170)} style={styles.valueRow}>
          <Value icon="compass" title="Discover" subtitle="Explore projects" />
          <View style={styles.valueDivider} />
          <Value icon="activity" title="Follow" subtitle="Stay connected" />
          <View style={styles.valueDivider} />
          <Value icon="edit-3" title="Create" subtitle="Share your idea" />
        </Animated.View>

        <Animated.View entering={enter(250)} style={styles.actions}>
          <Text style={styles.actionHeading}>How would you like to begin?</Text>
          <Btn
            title="Create an account"
            onPress={() => onAuth("register")}
            icon={<Feather name="arrow-right" size={17} color={C.white} />}
          />
          <Btn title="I already have an account" kind="ghost" onPress={() => onAuth("login")} />
          <Press onPress={onGuest} label="Explore Capital Bridge without an account" style={styles.guestButton}>
            <Text style={styles.guestText}>Explore as a guest</Text>
            <Feather name="chevron-right" size={16} color={C.blueDeep} />
          </Press>
        </Animated.View>

        <Animated.View entering={enter(330)} style={styles.bottomNote}>
          <Feather name="shield" size={13} color={C.textSecondary} />
          <Text style={styles.noteText}>You can explore public projects before creating an account.</Text>
        </Animated.View>
      </ScrollView>
    </SafeAreaView>
  );
}

function Value({ icon, title, subtitle }: { icon: "compass" | "activity" | "edit-3"; title: string; subtitle: string }) {
  return (
    <View style={styles.value}>
      <View style={styles.valueIcon}><Feather name={icon} size={15} color={C.blueDeep} /></View>
      <Text style={styles.valueTitle}>{title}</Text>
      <Text style={styles.valueSubtitle}>{subtitle}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: C.white },
  scroll: { flexGrow: 1, paddingHorizontal: 21, paddingBottom: 14 },
  top: { minHeight: 58, flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  logo: { width: 148, height: 27 },
  topPill: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 9, paddingVertical: 7, borderRadius: R.pill, backgroundColor: "#EFF6FF" },
  pillDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: C.cyan },
  pillText: { color: C.blueDeep, fontSize: 8, fontWeight: "800", letterSpacing: 0.8 },
  hero: { height: 300, borderRadius: 29, overflow: "hidden", backgroundColor: C.navy, marginTop: 3 },
  heroOrbit: { position: "absolute", right: -50, top: -75, width: 210, height: 210, borderRadius: 105, borderWidth: 1, borderColor: "rgba(255,255,255,0.28)" },
  heroCopy: { position: "absolute", left: 20, right: 22, bottom: 22, gap: 10 },
  heroTag: { alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 7, paddingHorizontal: 10, paddingVertical: 7, borderRadius: R.pill, backgroundColor: "rgba(255,255,255,0.15)", borderWidth: 1, borderColor: "rgba(255,255,255,0.24)" },
  heroTagText: { color: C.white, fontSize: 9, fontWeight: "800", letterSpacing: 1.1 },
  heroTitle: { color: C.white, fontSize: 29, lineHeight: 34, fontWeight: "800", letterSpacing: -0.8, maxWidth: 290 },
  heroDescription: { color: "rgba(255,255,255,0.86)", fontSize: 13.5, lineHeight: 20, fontWeight: "500", maxWidth: 310 },
  heroMark: { position: "absolute", top: 16, right: 16, width: 38, height: 38, borderRadius: 14, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(255,255,255,0.18)", borderWidth: 1, borderColor: "rgba(255,255,255,0.28)" },
  valueRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingVertical: 19, marginTop: 3 },
  value: { flex: 1, alignItems: "center", gap: 4 },
  valueIcon: { width: 33, height: 33, borderRadius: 12, backgroundColor: "#ECF4FF", alignItems: "center", justifyContent: "center", marginBottom: 2 },
  valueTitle: { color: C.navy, fontSize: 12, fontWeight: "800" },
  valueSubtitle: { color: C.textSecondary, fontSize: 9.5, fontWeight: "600" },
  valueDivider: { width: 1, height: 38, backgroundColor: C.border },
  actions: { gap: 9 },
  actionHeading: { color: C.navy, fontSize: 15, fontWeight: "800", marginBottom: 2 },
  guestButton: { minHeight: 46, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 3 },
  guestText: { color: C.blueDeep, fontSize: 14, fontWeight: "800" },
  bottomNote: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 7, paddingTop: 5 },
  noteText: { color: C.textSecondary, fontSize: 10.5, fontWeight: "500" },
});
