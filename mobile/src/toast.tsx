import * as Haptics from "expo-haptics";
import { createContext, ReactNode, useCallback, useContext, useRef, useState } from "react";
import { Text } from "react-native";
import Animated, { FadeInUp, FadeOutUp } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { C } from "./theme";

type Kind = "ok" | "bad" | "info";
const TCtx = createContext<(msg: string, kind?: Kind) => void>(() => {});
export const useToast = () => useContext(TCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [t, setT] = useState<{ id: number; msg: string; kind: Kind } | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const insets = useSafeAreaInsets();
  const show = useCallback((msg: string, kind: Kind = "info") => {
    void (kind === "ok" ? Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success) : kind === "bad" ? Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error) : Haptics.selectionAsync()).catch(() => {});
    setT({ id: Date.now(), msg, kind });
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setT(null), 2600);
  }, []);
  return (
    <TCtx.Provider value={show}>
      {children}
      {t && (
        <Animated.View key={t.id} entering={FadeInUp.springify().damping(16)} exiting={FadeOutUp.duration(200)} accessibilityLiveRegion="polite"
          style={{ position: "absolute", top: insets.top + 8, left: 16, right: 16, zIndex: 99, backgroundColor: t.kind === "bad" ? C.danger : t.kind === "ok" ? C.forest : C.ink, borderRadius: 16, paddingVertical: 12, paddingHorizontal: 16 }}>
          <Text style={{ color: C.white, fontWeight: "700", fontSize: 14 }}>{t.msg}</Text>
        </Animated.View>
      )}
    </TCtx.Provider>
  );
}
