import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import * as SplashScreen from "expo-splash-screen";
import { useCallback, useEffect } from "react";
import { StyleSheet, Text, View } from "react-native";
import Animated, {
  Easing,
  FadeInDown,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withRepeat,
  withSequence,
  withTiming,
} from "react-native-reanimated";
import { C } from "../theme";

export function Splash({ onDone }: { onDone: () => void }) {
  const logo = useSharedValue(0);
  const halo = useSharedValue(0);
  const orbit = useSharedValue(0);
  const progress = useSharedValue(0);
  const reduceMotion = useReducedMotion();

  const hideNativeSplash = useCallback(() => {
    void SplashScreen.hideAsync().catch(() => {});
  }, []);

  useEffect(() => {
    logo.value = withTiming(1, { duration: reduceMotion ? 1 : 720, easing: Easing.out(Easing.back(1.25)) });
    progress.value = withTiming(1, { duration: reduceMotion ? 1 : 1450, easing: Easing.inOut(Easing.cubic) });
    if (!reduceMotion) {
      halo.value = withRepeat(
        withSequence(
          withTiming(1, { duration: 1150, easing: Easing.inOut(Easing.quad) }),
          withTiming(0, { duration: 1150, easing: Easing.inOut(Easing.quad) }),
        ),
        -1,
      );
      orbit.value = withRepeat(withTiming(1, { duration: 6500, easing: Easing.linear }), -1, false);
    } else {
      halo.value = 0;
      orbit.value = 0;
    }

    const timer = setTimeout(onDone, reduceMotion ? 950 : 1900);
    return () => clearTimeout(timer);
  }, [halo, logo, onDone, orbit, progress, reduceMotion]);

  const logoStyle = useAnimatedStyle(() => ({
    opacity: logo.value,
    transform: [{ scale: 0.82 + 0.18 * logo.value }, { translateY: (1 - logo.value) * 14 }],
  }));
  const haloStyle = useAnimatedStyle(() => ({
    opacity: 0.16 + halo.value * 0.18,
    transform: [{ scale: 0.92 + halo.value * 0.16 }],
  }));
  const orbitStyle = useAnimatedStyle(() => ({ transform: [{ rotate: `${orbit.value * 360}deg` }] }));
  const progressStyle = useAnimatedStyle(() => ({ width: `${progress.value * 100}%` }));

  return (
    <View style={styles.root} onLayout={hideNativeSplash}>
      <LinearGradient
        colors={["#F9FCFF", "#EEF5FF", "#F4F8FF"]}
        locations={[0, 0.58, 1]}
        style={StyleSheet.absoluteFill}
      />
      <View pointerEvents="none" style={styles.topGlow} />
      <View style={styles.center}>
        <Animated.View style={[styles.halo, haloStyle]} />
        <Animated.View style={[styles.orbitTrack, orbitStyle]}>
          <View style={styles.orbitDot} />
        </Animated.View>
        <Animated.View style={[styles.logoCard, logoStyle]}>
          <Image
            source={require("../../assets/icon.png")}
            style={styles.logo}
            contentFit="contain"
            accessibilityLabel="Capital Bridge logo"
          />
        </Animated.View>
      </View>

      <Animated.View entering={FadeInDown.delay(reduceMotion ? 0 : 260).duration(reduceMotion ? 1 : 540)} style={styles.brand}>
        <Text style={styles.name}>Capital Bridge</Text>
        <Text style={styles.tagline}>CONNECTING IDEAS TO OPPORTUNITY</Text>
      </Animated.View>

      <Animated.View entering={FadeInDown.delay(reduceMotion ? 0 : 430).duration(reduceMotion ? 1 : 500)} style={styles.footer}>
        <Text style={styles.promise}>Build something that matters.</Text>
        <View style={styles.progressTrack}>
          <Animated.View style={[styles.progressFill, progressStyle]} />
        </View>
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: "#F4F8FF" },
  topGlow: {
    position: "absolute", top: -120, right: -90, width: 300, height: 300,
    borderRadius: 150, backgroundColor: "rgba(10,124,240,0.055)",
  },
  center: { width: 226, height: 226, alignItems: "center", justifyContent: "center" },
  halo: {
    position: "absolute", width: 202, height: 202, borderRadius: 101,
    borderWidth: 1.5, borderColor: C.cyan, backgroundColor: "rgba(10,124,240,0.025)",
  },
  orbitTrack: {
    position: "absolute", width: 218, height: 218, borderRadius: 109,
    borderWidth: 1, borderColor: "rgba(10,124,240,0.12)",
  },
  orbitDot: {
    position: "absolute", top: 22, right: 20, width: 9, height: 9, borderRadius: 5,
    backgroundColor: C.cyan, shadowColor: C.blue, shadowOpacity: 0.22, shadowRadius: 8,
  },
  logoCard: {
    width: 154, height: 154, borderRadius: 42, backgroundColor: C.white,
    alignItems: "center", justifyContent: "center", overflow: "hidden",
    shadowColor: C.navy, shadowOpacity: 0.1, shadowRadius: 28, shadowOffset: { width: 0, height: 12 }, elevation: 8,
  },
  logo: { width: 146, height: 146 },
  brand: { alignItems: "center", marginTop: 22, gap: 8 },
  name: { color: C.navy, fontSize: 29, lineHeight: 36, fontWeight: "800", letterSpacing: -0.8 },
  tagline: { color: C.blueDeep, fontSize: 10, lineHeight: 14, fontWeight: "800", letterSpacing: 2.1 },
  footer: { position: "absolute", left: 42, right: 42, bottom: 58, alignItems: "center", gap: 15 },
  promise: { color: C.textSecondary, fontSize: 13, fontWeight: "600", letterSpacing: 0.15 },
  progressTrack: { width: 108, height: 4, borderRadius: 4, overflow: "hidden", backgroundColor: "#DCE8F6" },
  progressFill: { height: 4, borderRadius: 4, backgroundColor: C.blue },
});
