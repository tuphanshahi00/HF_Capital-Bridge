import { Image } from "expo-image";
import { useEffect } from "react";
import { StyleSheet, Text, View } from "react-native";
import Animated, { Easing, FadeIn, useAnimatedStyle, useSharedValue, withDelay, withRepeat, withTiming } from "react-native-reanimated";
import { C } from "../theme";

export function Splash({ onDone }: { onDone: () => void }) {
  const logo = useSharedValue(0), ring = useSharedValue(0), bar = useSharedValue(0);
  useEffect(() => {
    logo.value = withTiming(1, { duration: 650, easing: Easing.out(Easing.cubic) });
    ring.value = withRepeat(withTiming(1, { duration: 1600, easing: Easing.out(Easing.quad) }), -1, false);
    bar.value = withDelay(250, withTiming(1, { duration: 1500, easing: Easing.inOut(Easing.cubic) }));
    const t = setTimeout(onDone, 2000);
    return () => clearTimeout(t);
  }, [logo, ring, bar, onDone]);
  const l = useAnimatedStyle(() => ({ opacity: logo.value, transform: [{ scale: 0.88 + 0.12 * logo.value }] }));
  const r = useAnimatedStyle(() => ({ opacity: 0.35 * (1 - ring.value), transform: [{ scale: 1 + ring.value * 0.9 }] }));
  const b = useAnimatedStyle(() => ({ width: `${bar.value * 100}%` }));
  return (
    <View style={s.root}>
      <View style={s.center}>
        <Animated.View style={[s.ring, r]} />
        <Animated.View style={l}><Image source={require("../../assets/icon.png")} style={s.logo} contentFit="contain" /></Animated.View>
      </View>
      <Animated.View entering={FadeIn.delay(450).duration(500)} style={s.words}>
        <Text style={s.name}>Capital Bridge</Text>
        <Text style={s.tag}>BUILD  •  GROW  •  PROSPER</Text>
      </Animated.View>
      <View style={s.track}><Animated.View style={[s.fill, b]} /></View>
    </View>
  );
}
const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.white, alignItems: "center", justifyContent: "center" },
  center: { alignItems: "center", justifyContent: "center", width: 220, height: 220 },
  ring: { position: "absolute", width: 150, height: 150, borderRadius: 75, borderWidth: 1.5, borderColor: C.sage },
  logo: { width: 150, height: 150 },
  words: { alignItems: "center", marginTop: 4, gap: 6 },
  name: { color: C.ink, fontSize: 24, fontWeight: "800", letterSpacing: -0.3 },
  tag: { color: C.mute, fontSize: 11, letterSpacing: 2.2, fontWeight: "600" },
  track: { position: "absolute", bottom: 56, width: 96, height: 3, borderRadius: 3, backgroundColor: C.mint, overflow: "hidden" },
  fill: { height: 3, backgroundColor: C.sage },
});
