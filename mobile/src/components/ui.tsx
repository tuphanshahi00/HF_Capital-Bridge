import * as Haptics from "expo-haptics";
import { ReactNode, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  StyleProp,
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  View,
  ViewStyle,
} from "react-native";
import Animated, {
  FadeInDown,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withSpring,
  withTiming,
} from "react-native-reanimated";
import { C, R, S, T } from "../theme";

const AnimatedPressable = Animated.createAnimatedComponent(Pressable);

export function Press({
  onPress,
  style,
  children,
  disabled,
  label,
}: {
  onPress?: () => void;
  style?: StyleProp<ViewStyle>;
  children: ReactNode;
  disabled?: boolean;
  label?: string;
}) {
  const scale = useSharedValue(1);
  const reduceMotion = useReducedMotion();
  const animatedStyle = useAnimatedStyle(() => ({
    transform: [{ scale: reduceMotion ? 1 : scale.value }],
  }));

  return (
    <AnimatedPressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: !!disabled }}
      disabled={disabled}
      onPress={onPress}
      onPressIn={() => {
        if (!reduceMotion && !disabled) scale.value = withSpring(0.98, { damping: 18, stiffness: 320 });
      }}
      onPressOut={() => {
        if (!reduceMotion) scale.value = withSpring(1, { damping: 14, stiffness: 260 });
      }}
      style={[animatedStyle, { minHeight: S.tapTargetMin }, style, disabled && { opacity: 0.55 }]}
    >
      {children}
    </AnimatedPressable>
  );
}

export function Btn({
  title,
  onPress,
  kind = "primary",
  loading,
  disabled,
  icon,
}: {
  title: string;
  onPress?: () => void;
  kind?: "primary" | "ghost" | "light" | "ink" | "outline";
  loading?: boolean;
  disabled?: boolean;
  icon?: ReactNode;
}) {
  const backgrounds = {
    primary: C.blueDeep,
    ghost: C.white,
    light: C.white,
    ink: C.navy,
    outline: "transparent",
  } as const;
  const foregrounds = {
    primary: C.white,
    ghost: C.blueDeep,
    light: C.ink,
    ink: C.white,
    outline: C.white,
  } as const;
  const foreground = foregrounds[kind];

  return (
    <Press
      disabled={disabled || loading}
      label={title}
      onPress={() => {
        void Haptics.selectionAsync().catch(() => {});
        onPress?.();
      }}
      style={[
        st.btn,
        { backgroundColor: backgrounds[kind] },
        kind === "ghost" && { borderWidth: 1, borderColor: C.border },
        kind === "outline" && { borderWidth: 1.5, borderColor: "rgba(255,255,255,.75)" },
      ]}
    >
      {loading ? (
        <ActivityIndicator color={foreground} />
      ) : (
        <>
          {icon}
          <Text style={[st.btnText, { color: foreground }]}>{title}</Text>
        </>
      )}
    </Press>
  );
}

export function Field({
  label,
  error,
  hint,
  required,
  ...inputProps
}: TextInputProps & { label: string; error?: string | null; hint?: string; required?: boolean }) {
  const [focused, setFocused] = useState(false);
  const { onFocus, onBlur, multiline, accessibilityLabel, ...rest } = inputProps;

  return (
    <View style={{ gap: 6 }}>
      <Text style={st.label}>{label}{required ? " *" : ""}</Text>
      <TextInput
        placeholderTextColor={C.textSecondary}
        {...rest}
        multiline={multiline}
        accessibilityLabel={accessibilityLabel || label}
        accessibilityState={{ disabled: inputProps.editable === false }}
        onFocus={(event) => {
          setFocused(true);
          onFocus?.(event);
        }}
        onBlur={(event) => {
          setFocused(false);
          onBlur?.(event);
        }}
        style={[
          st.input,
          focused && !error ? { borderColor: C.blue, borderWidth: 2, paddingHorizontal: 13 } : null,
          error ? { borderColor: C.danger, borderWidth: 2, paddingHorizontal: 13 } : null,
          multiline && { minHeight: 120, textAlignVertical: "top", paddingTop: 12 },
          inputProps.style,
        ]}
      />
      {error ? (
        <Text accessibilityRole="alert" style={{ color: C.danger, fontSize: 12.5, lineHeight: 18 }}>{error}</Text>
      ) : hint ? (
        <Text style={T.small}>{hint}</Text>
      ) : null}
    </View>
  );
}

export function Chip({ label, on, onPress }: { label: string; on?: boolean; onPress?: () => void }) {
  return (
    <Press onPress={onPress} label={label} style={[st.chip, on && { backgroundColor: C.navy, borderColor: C.navy }]}>
      <Text style={{ color: on ? C.white : C.ink, fontWeight: "600", fontSize: 13 }}>{label}</Text>
    </Press>
  );
}

export function Bar({ pct }: { pct: number }) {
  const width = useSharedValue(0);
  const reduceMotion = useReducedMotion();
  useEffect(() => {
    width.value = reduceMotion ? pct : withTiming(pct, { duration: 500 });
  }, [pct, reduceMotion, width]);
  const animatedStyle = useAnimatedStyle(() => ({ width: `${width.value}%` }));
  return (
    <View
      accessibilityRole="progressbar"
      accessibilityValue={{ min: 0, max: 100, now: Math.max(0, Math.min(100, pct)) }}
      style={st.track}
    >
      <Animated.View style={[st.fill, animatedStyle]} />
    </View>
  );
}

export function Rise({ i = 0, children, style }: { i?: number; children: ReactNode; style?: StyleProp<ViewStyle> }) {
  const reduceMotion = useReducedMotion();
  return (
    <Animated.View
      entering={reduceMotion ? undefined : FadeInDown.delay(Math.min(i, 8) * 45).duration(220)}
      style={style}
    >
      {children}
    </Animated.View>
  );
}

export function Notice({ tone = "info", children }: { tone?: "info" | "warn" | "bad" | "good"; children: ReactNode }) {
  const background = tone === "bad"
    ? C.statusDangerBackground
    : tone === "warn"
      ? C.amber
      : tone === "good"
        ? C.statusSuccessBackground
        : C.statusInfoBackground;
  const foreground = tone === "bad" ? C.danger : tone === "warn" ? C.warn : tone === "good" ? C.success : C.blueDeep;
  return (
    <View accessibilityRole="alert" style={{ backgroundColor: background, borderRadius: R.md, padding: 12 }}>
      <Text style={{ color: foreground, fontSize: 13.5, lineHeight: 19 }}>{children}</Text>
    </View>
  );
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
  return (
    <Empty
      title="Couldn't load this"
      text={message}
      action={<View style={{ marginTop: 8, width: 160 }}><Btn title="Try again" kind="ghost" onPress={onRetry} /></View>}
    />
  );
}

export function Skeleton({ h = 120, style }: { h?: number; style?: StyleProp<ViewStyle> }) {
  const opacity = useSharedValue(0.62);
  const reduceMotion = useReducedMotion();
  useEffect(() => {
    if (reduceMotion) {
      opacity.value = 0.62;
      return;
    }
    let active = true;
    const pulse = () => {
      if (!active) return;
      opacity.value = withTiming(opacity.value > 0.7 ? 0.48 : 0.82, { duration: 700 });
      timer = setTimeout(pulse, 720);
    };
    let timer: ReturnType<typeof setTimeout> | undefined;
    pulse();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [opacity, reduceMotion]);
  const animatedStyle = useAnimatedStyle(() => ({ opacity: opacity.value }));
  return <Animated.View style={[{ height: h, borderRadius: R.lg, backgroundColor: C.border }, animatedStyle, style]} />;
}

const st = StyleSheet.create({
  btn: {
    minHeight: S.buttonMinHeight,
    borderRadius: R.pill,
    paddingHorizontal: 22,
    flexDirection: "row",
    gap: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  btnText: { fontWeight: "700", fontSize: 15 },
  label: { fontSize: 13, fontWeight: "700", color: C.ink },
  input: {
    minHeight: S.fieldMinHeight,
    borderRadius: R.md,
    borderWidth: 1,
    borderColor: C.border,
    backgroundColor: C.white,
    paddingHorizontal: 14,
    fontSize: 15,
    color: C.ink,
  },
  chip: {
    minHeight: S.tapTargetMin,
    paddingHorizontal: 14,
    borderRadius: R.pill,
    borderWidth: 1,
    borderColor: C.line,
    backgroundColor: C.white,
    alignItems: "center",
    justifyContent: "center",
  },
  track: { height: 6, borderRadius: 6, backgroundColor: C.surfaceSubtle, overflow: "hidden" },
  fill: { height: 6, borderRadius: 6, backgroundColor: C.blue },
});
