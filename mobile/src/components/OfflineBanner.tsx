import { Feather } from "@expo/vector-icons";
import { useEffect, useState } from "react";
import { Text } from "react-native";
import Animated, { FadeInUp, FadeOutUp } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { onConnectivity } from "../api";
import { C } from "../theme";

export function OfflineBanner() {
  const [off, setOff] = useState(false);
  const insets = useSafeAreaInsets();
  useEffect(() => onConnectivity(setOff), []);
  if (!off) return null;
  return (
    <Animated.View entering={FadeInUp} exiting={FadeOutUp} accessibilityLiveRegion="polite"
      style={{ position: "absolute", top: 0, left: 0, right: 0, zIndex: 98, backgroundColor: C.warn, paddingTop: insets.top + 6, paddingBottom: 8, paddingHorizontal: 16, flexDirection: "row", gap: 8, alignItems: "center" }}>
      <Feather name="wifi-off" size={15} color={C.white} />
      <Text style={{ color: C.white, fontWeight: "700", fontSize: 13 }}>You're offline. Showing saved content where available.</Text>
    </Animated.View>
  );
}
