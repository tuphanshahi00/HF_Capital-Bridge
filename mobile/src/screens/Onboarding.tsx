import { Feather } from "@expo/vector-icons";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { useEffect, useRef, useState } from "react";
import { FlatList, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import Animated, {
  Extrapolation,
  FadeInDown,
  cancelAnimation,
  interpolate,
  useAnimatedScrollHandler,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withRepeat,
  withSequence,
  withTiming,
} from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { Btn, Press } from "../components/ui";
import { C, R } from "../theme";

const SLIDES = [
  {
    key: "discover",
    img: require("../../assets/onboarding/mountains.webp"),
    icon: "compass" as const,
    eyebrow: "DISCOVER",
    title: "Find projects worth believing in.",
    text: "Explore community-led ideas across Nepal, from local initiatives to projects creating lasting opportunity.",
    feature: "Explore at your own pace",
  },
  {
    key: "trust",
    img: require("../../assets/onboarding/city.webp"),
    icon: "shield" as const,
    eyebrow: "CLARITY & TRUST",
    title: "Know what you are getting behind.",
    text: "Review project information, milestones and updates so you can make thoughtful decisions about what matters to you.",
    feature: "Clear project information",
  },
  {
    key: "follow",
    img: require("../../assets/onboarding/walker.webp"),
    icon: "activity" as const,
    eyebrow: "STAY CONNECTED",
    title: "Stay close to the progress.",
    text: "Follow projects you care about and keep their updates close as ideas move forward.",
    feature: "Updates from projects you follow",
  },
  {
    key: "create",
    img: require("../../assets/onboarding/haze.webp"),
    icon: "edit-3" as const,
    eyebrow: "MAKE AN IMPACT",
    title: "Bring your own idea to life.",
    text: "Start a project draft, shape your story and prepare it for review. Your next step can start right here.",
    feature: "Create a project draft",
  },
];

type SlideItem = (typeof SLIDES)[number];

export function Onboarding({ onDone }: { onDone: () => void }) {
  const { width, height } = useWindowDimensions();
  const x = useSharedValue(0);
  const listRef = useRef<FlatList<SlideItem>>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const reduceMotion = useReducedMotion();
  const last = activeIndex === SLIDES.length - 1;
  const cardHeight = Math.min(Math.max(height * 0.38, 238), 352);

  const onScroll = useAnimatedScrollHandler((event) => {
    x.value = event.contentOffset.x;
  });

  const goTo = (nextIndex: number) => {
    const safeIndex = Math.max(0, Math.min(SLIDES.length - 1, nextIndex));
    setActiveIndex(safeIndex);
    listRef.current?.scrollToOffset({ offset: safeIndex * width, animated: !reduceMotion });
  };

  const continueFlow = () => {
    if (last) {
      onDone();
      return;
    }
    goTo(activeIndex + 1);
  };

  return (
    <SafeAreaView style={styles.root} edges={["top", "bottom"]}>
      <View style={styles.top}>
        <Image
          source={require("../../assets/logo-horizontal.png")}
          style={styles.wordmark}
          contentFit="contain"
          accessibilityLabel="Capital Bridge"
        />
        {last ? <View style={styles.skipPlaceholder} /> : (
          <Press onPress={onDone} label="Skip introduction" style={styles.skipButton}>
            <Text style={styles.skipText}>Skip</Text>
            <Feather name="chevron-right" size={15} color={C.textSecondary} />
          </Press>
        )}
      </View>

      <Animated.FlatList
        ref={listRef as never}
        data={SLIDES}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        keyExtractor={(item) => item.key}
        onScroll={onScroll}
        scrollEventThrottle={16}
        bounces={false}
        getItemLayout={(_, index) => ({ length: width, offset: width * index, index })}
        onMomentumScrollEnd={(event) => setActiveIndex(Math.round(event.nativeEvent.contentOffset.x / width))}
        renderItem={({ item, index }) => (
          <Slide item={item} index={index} x={x} width={width} cardHeight={cardHeight} reduceMotion={!!reduceMotion} isActive={activeIndex === index} />
        )}
      />

      <Animated.View entering={FadeInDown.delay(reduceMotion ? 0 : 120).duration(reduceMotion ? 1 : 380)} style={styles.bottom}>
        <View style={styles.progressHeader}>
          <Text style={styles.progressLabel}>YOUR INTRODUCTION</Text>
          <Text style={styles.progressCount}>{String(activeIndex + 1).padStart(2, "0")} <Text style={styles.progressTotal}>/ {String(SLIDES.length).padStart(2, "0")}</Text></Text>
        </View>
        <View style={styles.progressDots} accessibilityRole="progressbar" accessibilityValue={{ min: 0, max: SLIDES.length, now: activeIndex + 1 }}>
          {SLIDES.map((slide, dotIndex) => <Dot key={slide.key} index={dotIndex} x={x} width={width} />)}
        </View>
        <View style={styles.footerActions}>
          {activeIndex > 0 ? (
            <Press onPress={() => goTo(activeIndex - 1)} label="Previous introduction slide" style={styles.backButton}>
              <Feather name="arrow-left" size={17} color={C.navy} />
            </Press>
          ) : <View style={styles.backPlaceholder} />}
          <View style={styles.continueButton}>
            <Btn
              title={last ? "Let's get started" : "Continue"}
              onPress={continueFlow}
              icon={<Feather name={last ? "arrow-right" : "chevron-right"} size={17} color={C.white} />}
            />
          </View>
        </View>
      </Animated.View>
    </SafeAreaView>
  );
}

function Slide({
  item,
  index,
  x,
  width,
  cardHeight,
  reduceMotion,
  isActive,
}: {
  item: SlideItem;
  index: number;
  x: { value: number };
  width: number;
  cardHeight: number;
  reduceMotion: boolean;
  isActive: boolean;
}) {
  const float = useSharedValue(0);
  useEffect(() => {
    if (reduceMotion || !isActive) {
      cancelAnimation(float);
      float.value = 0;
      return;
    }
    float.value = withRepeat(
      withSequence(withTiming(1, { duration: 1800 }), withTiming(0, { duration: 1800 })),
      -1,
    );
    return () => cancelAnimation(float);
  }, [float, isActive, reduceMotion]);
  const imageStyle = useAnimatedStyle(() => ({
    transform: [
      {
        translateX: reduceMotion ? 0 : interpolate(
          x.value,
          [(index - 1) * width, index * width, (index + 1) * width],
          [width * 0.13, 0, -width * 0.13],
          Extrapolation.CLAMP,
        ),
      },
      { scale: 1.16 },
    ],
  }));
  const contentStyle = useAnimatedStyle(() => ({
    opacity: reduceMotion ? 1 : interpolate(
      x.value,
      [(index - 0.62) * width, index * width, (index + 0.62) * width],
      [0.15, 1, 0.15],
      Extrapolation.CLAMP,
    ),
    transform: [{ translateY: reduceMotion ? 0 : interpolate(x.value, [(index - 1) * width, index * width, (index + 1) * width], [18, 0, 18], Extrapolation.CLAMP) }],
  }));
  const chipFloatStyle = useAnimatedStyle(() => ({ transform: [{ translateY: reduceMotion ? 0 : -4 * float.value }] }));

  return (
    <View style={{ width, paddingHorizontal: 21, flex: 1 }}>
      <Animated.View entering={FadeInDown.delay(reduceMotion ? 0 : 70).duration(reduceMotion ? 1 : 420)} style={[styles.heroCard, { height: cardHeight }]}>
        <Animated.View style={[StyleSheet.absoluteFill, imageStyle]}>
          <Image source={item.img} style={StyleSheet.absoluteFill} contentFit="cover" transition={reduceMotion ? 0 : 400} />
        </Animated.View>
        <LinearGradient
          colors={["rgba(5,22,44,0.02)", "rgba(5,22,44,0.12)", "rgba(5,22,44,0.78)"]}
          locations={[0, 0.48, 1]}
          style={StyleSheet.absoluteFill}
        />
        <View style={styles.heroTopRow}>
          <View style={styles.heroLabel}><View style={styles.liveDot} /><Text style={styles.heroLabelText}>CAPITAL BRIDGE</Text></View>
          <View style={styles.slideNumber}><Text style={styles.slideNumberText}>{String(index + 1).padStart(2, "0")}</Text></View>
        </View>
        <Animated.View style={[styles.featureChip, chipFloatStyle]}>
          <View style={styles.featureIcon}><Feather name={item.icon} size={16} color={C.blueDeep} /></View>
          <Text style={styles.featureText}>{item.feature}</Text>
        </Animated.View>
      </Animated.View>

      <Animated.View style={[styles.copy, contentStyle]}>
        <Text style={styles.eyebrow}>{item.eyebrow}</Text>
        <Text style={styles.title}>{item.title}</Text>
        <Text style={styles.description}>{item.text}</Text>
      </Animated.View>
    </View>
  );
}

function Dot({ index, x, width }: { index: number; x: { value: number }; width: number }) {
  const animated = useAnimatedStyle(() => {
    const distance = Math.abs(x.value / width - index);
    const activeWidth = interpolate(distance, [0, 1], [26, 8], Extrapolation.CLAMP);
    return {
      width: activeWidth,
      opacity: interpolate(distance, [0, 1], [1, 0.5], Extrapolation.CLAMP),
      backgroundColor: distance < 0.5 ? C.blue : "#B7C7DA",
    };
  });
  return <Animated.View style={[styles.dot, animated]} />;
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: C.white },
  top: { height: 58, paddingHorizontal: 22, flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  wordmark: { width: 148, height: 28 },
  skipButton: { minHeight: 44, paddingLeft: 12, flexDirection: "row", alignItems: "center", gap: 2 },
  skipText: { color: C.textSecondary, fontSize: 14, fontWeight: "700" },
  skipPlaceholder: { width: 50, height: 44 },
  heroCard: { marginTop: 4, borderRadius: 30, overflow: "hidden", backgroundColor: C.navy },
  heroTopRow: { position: "absolute", top: 16, left: 16, right: 16, flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  heroLabel: { flexDirection: "row", alignItems: "center", gap: 7, paddingHorizontal: 11, paddingVertical: 8, borderRadius: R.pill, backgroundColor: "rgba(7,25,48,0.48)", borderWidth: 1, borderColor: "rgba(255,255,255,0.2)" },
  liveDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: C.cyan },
  heroLabelText: { color: C.white, fontSize: 9, fontWeight: "800", letterSpacing: 1.35 },
  slideNumber: { width: 34, height: 34, borderRadius: 17, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(7,25,48,0.5)", borderWidth: 1, borderColor: "rgba(255,255,255,0.28)" },
  slideNumberText: { color: C.white, fontSize: 11, fontWeight: "800" },
  featureChip: { position: "absolute", left: 16, bottom: 17, flexDirection: "row", alignItems: "center", gap: 9, paddingVertical: 9, paddingHorizontal: 12, borderRadius: 15, backgroundColor: "rgba(255,255,255,0.96)", shadowColor: C.navy, shadowOpacity: 0.18, shadowRadius: 16, shadowOffset: { width: 0, height: 7 }, elevation: 5 },
  featureIcon: { width: 29, height: 29, borderRadius: 10, alignItems: "center", justifyContent: "center", backgroundColor: "#E9F3FF" },
  featureText: { color: C.navy, fontSize: 12, fontWeight: "700" },
  copy: { paddingHorizontal: 4, paddingTop: 22, gap: 9 },
  eyebrow: { color: C.blueDeep, fontSize: 10, lineHeight: 14, fontWeight: "800", letterSpacing: 1.7 },
  title: { color: C.navy, fontSize: 27, lineHeight: 33, fontWeight: "800", letterSpacing: -0.6 },
  description: { color: C.textSecondary, fontSize: 14.5, lineHeight: 22, fontWeight: "500", marginTop: 1 },
  bottom: { paddingHorizontal: 22, paddingTop: 10, paddingBottom: 12, gap: 12 },
  progressHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  progressLabel: { color: C.textSecondary, fontSize: 9, lineHeight: 13, fontWeight: "800", letterSpacing: 1.3 },
  progressCount: { color: C.navy, fontSize: 11, fontWeight: "800", letterSpacing: 0.4 },
  progressTotal: { color: C.textSecondary, fontWeight: "600" },
  progressDots: { flexDirection: "row", alignItems: "center", gap: 6, height: 9 },
  dot: { height: 6, borderRadius: 4, backgroundColor: "#B7C7DA" },
  footerActions: { flexDirection: "row", alignItems: "center", gap: 12 },
  backButton: { width: 52, height: 52, borderRadius: 18, alignItems: "center", justifyContent: "center", borderWidth: 1, borderColor: C.border, backgroundColor: C.white },
  backPlaceholder: { width: 52, height: 52 },
  continueButton: { flex: 1 },
});
