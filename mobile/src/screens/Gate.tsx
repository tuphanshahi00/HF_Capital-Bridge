import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { ComponentProps } from "react";
import { Text, View } from "react-native";
import { Btn, Rise } from "../components/ui";
import { RootStack } from "../nav";
import { C, T } from "../theme";

/** Shown inside a tab when a guest opens a screen that needs an account. */
export function Gate({ icon, title, text }: { icon: ComponentProps<typeof Feather>["name"]; title: string; text: string }) {
  const nav = useNavigation<NativeStackNavigationProp<RootStack>>();
  return (
    <View style={{ flex: 1, alignItems: "center", justifyContent: "center", padding: 28, gap: 12, backgroundColor: C.canvas }}>
      <Rise style={{ alignItems: "center", gap: 10 }}>
        <View style={{ width: 72, height: 72, borderRadius: 24, backgroundColor: C.mint, alignItems: "center", justifyContent: "center" }}><Feather name={icon} size={30} color={C.forest} /></View>
        <Text style={[T.h2, { textAlign: "center" }]}>{title}</Text>
        <Text style={[T.small, { textAlign: "center", fontSize: 14 }]}>{text}</Text>
      </Rise>
      <View style={{ width: "100%", gap: 10, marginTop: 8 }}>
        <Btn title="Sign in" onPress={() => nav.navigate("Auth", { mode: "login" })} />
        <Btn title="Create an account" kind="ghost" onPress={() => nav.navigate("Auth", { mode: "register" })} />
      </View>
    </View>
  );
}
