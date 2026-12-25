/**
 * Capital Bridge cross-platform design tokens.
 *
 * Source of truth for native UI foundations. Keep values platform-neutral;
 * map shadows, font loading and safe-area behavior in the platform adapters.
 */
export const capitalBridgeTokens = {
  metadata: {
    name: "Capital Bridge",
    version: "1.0.0",
    colorMode: "light",
    sourceArtwork: "frontend/public/logo-full.svg",
  },
  colors: {
    brand: {
      navy: "#06183F",
      blue: "#0A7CF0",
      blueDeep: "#0A65D6",
      blueBright: "#1A8BFF",
      cyan: "#12B4FF",
      gradient: ["#0A7CF0", "#12B4FF"],
    },
    background: {
      canvas: "#F4F7FB",
      subtle: "#EEF4FB",
      inverse: "#06183F",
    },
    surface: {
      primary: "#FFFFFF",
      secondary: "#F8FAFD",
      elevated: "#FFFFFF",
      inverse: "#06183F",
    },
    text: {
      primary: "#071833",
      secondary: "#4D5D75",
      muted: "#66758A",
      disabled: "#75849A",
      inverse: "#FFFFFF",
      link: "#0A65D6",
    },
    border: {
      subtle: "#E8EEF5",
      default: "#DCE5F0",
      strong: "#B8C7D9",
      focus: "#0A7CF0",
    },
    status: {
      success: { foreground: "#176B45", background: "#EAF7F0" },
      warning: { foreground: "#8A4F0D", background: "#FFF4DF" },
      danger: { foreground: "#B42318", background: "#FEF3F2" },
      info: { foreground: "#075FCB", background: "#EAF3FF" },
    },
    overlay: {
      scrim: "rgba(6, 24, 63, 0.48)",
      pressed: "rgba(6, 24, 63, 0.06)",
    },
  },
  typography: {
    fontFamily: {
      display: "Montserrat",
      body: "Inter",
      system: "System",
    },
    fontWeight: {
      regular: "400",
      medium: "500",
      semibold: "600",
      bold: "700",
    },
    scale: {
      display: { fontSize: 32, lineHeight: 40, letterSpacing: -0.7 },
      h1: { fontSize: 28, lineHeight: 36, letterSpacing: -0.5 },
      h2: { fontSize: 24, lineHeight: 32, letterSpacing: -0.35 },
      h3: { fontSize: 20, lineHeight: 28, letterSpacing: -0.2 },
      title: { fontSize: 18, lineHeight: 26, letterSpacing: 0 },
      body: { fontSize: 16, lineHeight: 24, letterSpacing: 0 },
      bodySmall: { fontSize: 14, lineHeight: 20, letterSpacing: 0 },
      caption: { fontSize: 12, lineHeight: 16, letterSpacing: 0.1 },
      micro: { fontSize: 11, lineHeight: 14, letterSpacing: 0.15 },
      button: { fontSize: 15, lineHeight: 20, letterSpacing: 0.1 },
    },
  },
  spacing: {
    0: 0,
    1: 4,
    2: 8,
    3: 12,
    4: 16,
    5: 20,
    6: 24,
    8: 32,
    10: 40,
    12: 48,
    16: 64,
    20: 80,
  },
  radius: {
    none: 0,
    small: 8,
    medium: 12,
    large: 16,
    card: 20,
    xlarge: 24,
    pill: 999,
    circular: 9999,
  },
  borders: {
    hairline: 1,
    standard: 1,
    emphasis: 2,
  },
  elevation: {
    none: { android: 0, iosOpacity: 0 },
    card: { android: 1, iosOpacity: 0.05, iosRadius: 6, iosOffsetY: 2 },
    raised: { android: 3, iosOpacity: 0.09, iosRadius: 12, iosOffsetY: 5 },
    modal: { android: 8, iosOpacity: 0.14, iosRadius: 20, iosOffsetY: 10 },
  },
  layout: {
    screenGutter: 20,
    screenGutterCompact: 16,
    contentMaxWidth: 560,
    headerMinHeight: 56,
    bottomBarMinHeight: 64,
    bottomBarSafeAreaHandledByPlatform: true,
    tapTargetMin: 48,
    iconTapTargetMin: 48,
    cardPadding: 16,
    cardPaddingLarge: 20,
    formFieldMinHeight: 52,
    buttonMinHeight: 48,
    buttonLargeMinHeight: 56,
  },
  motion: {
    duration: { instant: 0, fast: 120, standard: 180, deliberate: 240 },
    easing: {
      standard: [0.2, 0, 0, 1],
      emphasized: [0.2, 0.8, 0.2, 1],
    },
    respectReducedMotion: true,
  },
  navigation: {
    mainDestinations: ["home", "explore", "projects", "updates", "profile"],
  },
  layering: {
    base: 0,
    sticky: 10,
    navigation: 20,
    scrim: 30,
    sheet: 40,
    modal: 50,
    toast: 60,
  },
  accessibility: {
    minimumTapTarget: 48,
    focusRingWidth: 2,
    supportDynamicType: true,
    supportScreenReaders: true,
    announceAsyncStatus: true,
    doNotUseColorAsTheOnlyStatusSignal: true,
  },
} as const;

export type CapitalBridgeTokens = typeof capitalBridgeTokens;
export type ButtonVariant = "primary" | "secondary" | "tertiary" | "destructive";
export type ButtonSize = "small" | "medium" | "large";
export type FieldState = "default" | "focused" | "invalid" | "disabled" | "readOnly";
export type StatusVariant = "success" | "warning" | "danger" | "info";
export type MainNavigationKey = typeof capitalBridgeTokens.navigation.mainDestinations[number];
