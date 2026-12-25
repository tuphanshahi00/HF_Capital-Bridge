import { Feather } from "@expo/vector-icons";
import { Image } from "expo-image";
import { useRef, useState } from "react";
import { FlatList, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import Animated, { Extrapolation, interpolate, useAnimatedScrollHandler, useAnimatedStyle, useSharedValue } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { Btn, Press } from "../components/ui";
import { C, R } from "../theme";

const SLIDES = [
  { img: require("../../assets/onboarding/mountains.webp"), icon: "compass" as const, title: "Discover projects across Nepal", text: "Browse community, education, health and livelihood projects. No account needed to look around." },
  { img: require("../../assets/onboarding/city.webp"), icon: "shield" as const, title: "Reviewed by people", text: "A person checks every project before it goes live, with the budget, milestones and evidence in plain view." },
  { img: require("../../assets/onboarding/walker.webp"), icon: "bell" as const, title: "Follow and stay updated", text: "Follow projects you care about and hear from their creators. Sign in only when you want to take part." },
  { img: require("../../assets/onboarding/haze.webp"), icon: "edit-3" as const, title: "Have an idea? Start it here", text: "Draft a project from your phone, then finish and submit it for review on the website." },
];

export function Onboarding({ onDone }: { onDone: () => void }) {
  const { width, height } = useWindowDimensions();
  const x = useSharedValue(0);
  const ref = useRef<FlatList>(null);
  const [i, setI] = useState(0);
  const onScroll = useAnimatedScrollHandler((e) => { x.value = e.contentOffset.x; });
  const last = i === SLIDES.length - 1;
  const cardH = Math.min(height * 0.44, 420);
  const next = () => {
    if (last) return onDone();
    setI(i + 1);
    ref.current?.scrollToOffset({ offset: (i + 1) * width, animated: true });
  };
  return (
    <SafeAreaView style={s.root}>
      <View style={s.top}>
        <Image source={require("../../assets/logo-horizontal.png")} style={{ width: 128, height: 22 }} contentFit="contain" accessibilityLabel="Capital Bridge" />
        <Press onPress={onDone} label="Skip onboarding" style={{ opacity: last ? 0 : 1 }} disabled={last}><Text style={s.skip}>Skip</Text></Press>
      </View>
      <Animated.FlatList
        ref={ref as never} data={SLIDES} horizontal pagingEnabled showsHorizontalScrollIndicator={false} keyExtractor={(d) => d.title}
        onScroll={onScroll} scrollEventThrottle={16} bounces={false} getItemLayout={(_, n) => ({ length: width, offset: width * n, index: n })}
        onMomentumScrollEnd={(e) => setI(Math.round(e.nativeEvent.contentOffset.x / width))}
        renderItem={({ item, index }) => <Slide item={item} index={index} x={x} width={width} cardH={cardH} />}
      />
      <View style={s.bottom}>
        <View style={s.dots}>{SLIDES.map((_, d) => <Dot key={d} d={d} x={x} width={width} />)}</View>
        <Btn title={last ? "Get started" : "Continue"} onPress={next} />
      </View>
    </SafeAreaView>
  );
}

function Slide({ item, index, x, width, cardH }: { item: (typeof SLIDES)[number]; index: number; x: { value: number }; width: number; cardH: number }) {
  const img = useAnimatedStyle(() => ({ transform: [{ translateX: interpolate(x.value, [(index - 1) * width, index * width, (index + 1) * width], [width * 0.18, 0, -width * 0.18], Extrapolation.CLAMP) }, { scale: 1.3 }] }));
  const copy = useAnimatedStyle(() => ({
    opacity: interpolate(x.value, [(index - 0.5) * width, index * width, (index + 0.5) * width], [0, 1, 0], Extrapolation.CLAMP),
    transform: [{ translateY: interpolate(x.value, [(index - 1) * width, index * width, (index + 1) * width], [18, 0, 18], Extrapolation.CLAMP) }],
  }));
  return (
    <View style={{ width, paddingHorizontal: 20 }}>
      <View style={[s.card, { height: cardH }]}>
        <Animated.View style={[StyleSheet.absoluteFill, img]}><Image source={item.img} style={StyleSheet.absoluteFill} contentFit="cover" /></Animated.View>
        <View style={s.badge}><Feather name={item.icon} size={20} color={C.forest} /></View>
      </View>
      <Animated.View style={[s.copy, copy]}>
        <Text style={s.title}>{item.title}</Text>
        <Text style={s.text}>{item.text}</Text>
      </Animated.View>
    </View>
  );
}
function Dot({ d, x, width }: { d: number; x: { value: number }; width: number }) {
  const a = useAnimatedStyle(() => ({
    width: interpolate(x.value, [(d - 1) * width, d * width, (d + 1) * width], [8, 24, 8], Extrapolation.CLAMP),
    backgroundColor: x.value > (d - 0.5) * width && x.value < (d + 0.5) * width ? C.forest : "#CBD5CE",
  }));
  return <Animated.View style={[s.dot, a]} />;
}
const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.white },
  top: { height: 52, paddingHorizontal: 22, flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  skip: { color: C.mute, fontWeight: "700", fontSize: 15, padding: 6 },
  card: { borderRadius: 28, overflow: "hidden", backgroundColor: C.mint, marginTop: 6 },
  badge: { position: "absolute", left: 16, bottom: 16, width: 44, height: 44, borderRadius: 14, backgroundColor: C.white, alignItems: "center", justifyContent: "center" },
  copy: { marginTop: 26, gap: 10, paddingHorizontal: 4 },
  title: { color: C.ink, fontSize: 28, lineHeight: 34, fontWeight: "800", letterSpacing: -0.6 },
  text: { color: C.mute, fontSize: 16, lineHeight: 24 },
  bottom: { paddingHorizontal: 20, paddingBottom: 18, gap: 18 },
  dots: { flexDirection: "row", gap: 6, paddingLeft: 4 },
  dot: { height: 8, borderRadius: R.pill },
});
