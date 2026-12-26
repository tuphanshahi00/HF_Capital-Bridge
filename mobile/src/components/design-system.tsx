import { Feather } from "@expo/vector-icons";
import { ReactNode } from "react";
import {
  ActivityIndicator,
  Modal,
  Pressable,
  StyleProp,
  StyleSheet,
  Text,
  View,
  ViewStyle,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { C, R, S, T } from "../theme";
import { Btn, Notice, Press } from "./ui";

export type StatusVariant = "success" | "warning" | "danger" | "info";

export function Card({
  children,
  style,
  selected = false,
  onPress,
  accessibilityLabel,
}: {
  children: ReactNode;
  style?: StyleProp<ViewStyle>;
  selected?: boolean;
  onPress?: () => void;
  accessibilityLabel?: string;
}) {
  const cardStyle = [
    styles.card,
    selected && { borderColor: C.blue, borderWidth: 2, padding: S.card - 1 },
    style,
  ];
  if (onPress) {
    return (
      <Press onPress={onPress} label={accessibilityLabel} style={cardStyle}>
        {children}
      </Press>
    );
  }
  return <View style={cardStyle}>{children}</View>;
}

export function ScreenHeader({
  title,
  subtitle,
  leadingAction,
  trailingAction,
}: {
  title: string;
  subtitle?: string;
  leadingAction?: ReactNode;
  trailingAction?: ReactNode;
}) {
  return (
    <View style={styles.header}>
      {leadingAction ? <View style={styles.headerAction}>{leadingAction}</View> : null}
      <View style={styles.headerText}>
        <Text accessibilityRole="header" style={T.h2}>{title}</Text>
        {subtitle ? <Text style={T.small}>{subtitle}</Text> : null}
      </View>
      {trailingAction ? <View style={styles.headerAction}>{trailingAction}</View> : null}
    </View>
  );
}

export function StatusBadge({
  label,
  variant = "info",
  icon,
}: {
  label: string;
  variant?: StatusVariant;
  icon?: React.ComponentProps<typeof Feather>["name"];
}) {
  const palette = {
    success: { background: C.statusSuccessBackground, foreground: C.success },
    warning: { background: C.amber, foreground: C.warn },
    danger: { background: C.statusDangerBackground, foreground: C.danger },
    info: { background: C.statusInfoBackground, foreground: C.blueDeep },
  }[variant];
  return (
    <View accessibilityLabel={`${label}, ${variant}`} style={[styles.badge, { backgroundColor: palette.background }]}>
      {icon ? <Feather name={icon} size={13} color={palette.foreground} /> : null}
      <Text style={{ color: palette.foreground, fontSize: 12, fontWeight: "700" }}>{label}</Text>
    </View>
  );
}

export function FeedbackState({
  status,
  title,
  description,
  actionLabel,
  onAction,
}: {
  status: "loading" | "empty" | "error" | "offline";
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  if (status === "loading") {
    return (
      <View accessibilityRole="progressbar" style={styles.feedback}>
        <ActivityIndicator size="large" color={C.blue} />
        <Text style={T.h3}>{title}</Text>
        <Text style={[T.small, styles.centerText]}>{description}</Text>
      </View>
    );
  }
  if (status === "offline") {
    return (
      <View style={styles.feedback}>
        <Feather name="wifi-off" size={28} color={C.warn} />
        <Text style={T.h3}>{title}</Text>
        <Text style={[T.small, styles.centerText]}>{description}</Text>
        {actionLabel && onAction ? <Btn title={actionLabel} kind="ghost" onPress={onAction} /> : null}
      </View>
    );
  }
  return (
    <View style={styles.feedback}>
      <Feather name={status === "error" ? "alert-circle" : "inbox"} size={28} color={status === "error" ? C.danger : C.mute} />
      <Text style={T.h3}>{title}</Text>
      <Text style={[T.small, styles.centerText]}>{description}</Text>
      {actionLabel && onAction ? <Btn title={actionLabel} kind="ghost" onPress={onAction} /> : null}
    </View>
  );
}

export function ModalSheet({
  visible,
  title,
  children,
  onDismiss,
  dismissible = true,
}: {
  visible: boolean;
  title: string;
  children: ReactNode;
  onDismiss: () => void;
  dismissible?: boolean;
}) {
  return (
    <Modal
      visible={visible}
      transparent
      animationType="slide"
      statusBarTranslucent
      onRequestClose={dismissible ? onDismiss : undefined}
    >
      <View style={styles.scrim}>
        {dismissible ? (
          <Pressable accessibilityRole="button" accessibilityLabel="Close dialog" onPress={onDismiss} style={StyleSheet.absoluteFill} />
        ) : null}
        <SafeAreaView edges={["bottom"]} style={styles.sheet}>
          <View style={styles.sheetHandle} />
          <View style={styles.sheetHeader}>
            <Text accessibilityRole="header" style={T.h2}>{title}</Text>
            {dismissible ? (
              <Press onPress={onDismiss} label="Close">
                <Feather name="x" size={20} color={C.ink} />
              </Press>
            ) : null}
          </View>
          {children}
        </SafeAreaView>
      </View>
    </Modal>
  );
}

export function Divider() {
  return <View style={styles.divider} />;
}

export function FeedbackNotice({ children, variant = "info" }: { children: ReactNode; variant?: StatusVariant }) {
  const tone = variant === "success" ? "good" : variant === "warning" ? "warn" : variant === "danger" ? "bad" : "info";
  return <Notice tone={tone}>{children}</Notice>;
}

const styles = StyleSheet.create({
  card: {
    padding: S.card,
    borderWidth: 1,
    borderColor: C.border,
    borderRadius: R.card,
    backgroundColor: C.surface,
    gap: S.space3,
  },
  header: {
    minHeight: 56,
    flexDirection: "row",
    alignItems: "center",
    gap: S.space3,
    paddingVertical: S.space2,
  },
  headerText: { flex: 1, gap: 2 },
  headerAction: { minWidth: S.tapTargetMin, minHeight: S.tapTargetMin, alignItems: "center", justifyContent: "center" },
  badge: { minHeight: 26, flexDirection: "row", alignItems: "center", alignSelf: "flex-start", gap: 5, paddingHorizontal: 10, borderRadius: R.pill },
  feedback: { alignItems: "center", justifyContent: "center", padding: S.space8, gap: S.space3 },
  centerText: { textAlign: "center" },
  scrim: { flex: 1, backgroundColor: "rgba(6,24,63,0.48)", justifyContent: "flex-end" },
  sheet: { backgroundColor: C.surface, borderTopLeftRadius: R.xl, borderTopRightRadius: R.xl, paddingHorizontal: S.screen, paddingTop: S.space3, gap: S.space4 },
  sheetHandle: { alignSelf: "center", width: 40, height: 4, borderRadius: R.pill, backgroundColor: C.border },
  sheetHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: S.space3 },
  divider: { height: StyleSheet.hairlineWidth, backgroundColor: C.border, width: "100%" },
});
