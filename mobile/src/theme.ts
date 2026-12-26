/**
 * Native theme adapter for the shared Stage 12B Capital Bridge token source.
 * Keep platform-specific styling out of shared/design-system/tokens.ts.
 */
import { capitalBridgeTokens as tokens } from "../../shared/design-system/tokens.ts";

const { colors, typography, spacing, radius, layout } = tokens;

/** Legacy aliases remain available while screens migrate to semantic token names. */
export const C = {
  canvas: colors.background.canvas,
  olive: colors.brand.navy,
  forest: colors.brand.blueDeep,
  sage: colors.brand.blueDeep,
  mint: colors.background.subtle,
  amber: colors.status.warning.background,
  ink: colors.text.primary,
  mute: colors.text.secondary,
  line: colors.border.default,
  white: colors.surface.primary,
  danger: colors.status.danger.foreground,
  warn: colors.status.warning.foreground,
  success: colors.status.success.foreground,
  statusSuccessBackground: colors.status.success.background,
  statusDangerBackground: colors.status.danger.background,
  statusInfoBackground: colors.status.info.background,
  navy: colors.brand.navy,
  blue: colors.brand.blue,
  cyan: colors.brand.cyan,
  blueDeep: colors.brand.blueDeep,
  surface: colors.surface.primary,
  surfaceSubtle: colors.surface.secondary,
  textSecondary: colors.text.secondary,
  border: colors.border.default,
} as const;

export const R = {
  sm: radius.small,
  md: radius.medium,
  lg: radius.large,
  card: radius.card,
  xl: radius.xlarge,
  pill: radius.pill,
} as const;

export const S = {
  screen: layout.screenGutter,
  screenCompact: layout.screenGutterCompact,
  card: layout.cardPadding,
  cardLarge: layout.cardPaddingLarge,
  buttonMinHeight: layout.buttonMinHeight,
  buttonLargeMinHeight: layout.buttonLargeMinHeight,
  fieldMinHeight: layout.formFieldMinHeight,
  tapTargetMin: layout.tapTargetMin,
  space1: spacing[1],
  space2: spacing[2],
  space3: spacing[3],
  space4: spacing[4],
  space5: spacing[5],
  space6: spacing[6],
  space8: spacing[8],
} as const;

export const T = {
  display: {
    fontSize: typography.scale.display.fontSize,
    lineHeight: typography.scale.display.lineHeight,
    letterSpacing: typography.scale.display.letterSpacing,
    fontWeight: "700" as const,
    color: colors.text.primary,
  },
  h1: {
    fontSize: typography.scale.h1.fontSize,
    lineHeight: typography.scale.h1.lineHeight,
    letterSpacing: typography.scale.h1.letterSpacing,
    fontWeight: "700" as const,
    color: colors.text.primary,
  },
  h2: {
    fontSize: typography.scale.h2.fontSize,
    lineHeight: typography.scale.h2.lineHeight,
    letterSpacing: typography.scale.h2.letterSpacing,
    fontWeight: "700" as const,
    color: colors.text.primary,
  },
  h3: {
    fontSize: typography.scale.h3.fontSize,
    lineHeight: typography.scale.h3.lineHeight,
    letterSpacing: typography.scale.h3.letterSpacing,
    fontWeight: "600" as const,
    color: colors.text.primary,
  },
  title: {
    fontSize: typography.scale.title.fontSize,
    lineHeight: typography.scale.title.lineHeight,
    fontWeight: "600" as const,
    color: colors.text.primary,
  },
  body: {
    fontSize: typography.scale.body.fontSize,
    lineHeight: typography.scale.body.lineHeight,
    color: colors.text.primary,
  },
  small: {
    fontSize: typography.scale.bodySmall.fontSize,
    lineHeight: typography.scale.bodySmall.lineHeight,
    color: colors.text.secondary,
  },
  caption: {
    fontSize: typography.scale.caption.fontSize,
    lineHeight: typography.scale.caption.lineHeight,
    color: colors.text.muted,
  },
} as const;

export { tokens as designTokens };
