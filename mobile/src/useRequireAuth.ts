import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useCallback } from "react";
import { RootStack } from "./nav";
import { useSession } from "./session";

/**
 * Guests can browse everything. Anything that changes data calls `ensure(reason)`
 * first: signed-in users continue, guests are sent to the sign-in sheet.
 */
export function useRequireAuth() {
  const { user } = useSession();
  const nav = useNavigation<NativeStackNavigationProp<RootStack>>();
  const ensure = useCallback((reason: string): boolean => {
    if (user) return true;
    nav.navigate("Auth", { mode: "login", reason });
    return false;
  }, [user, nav]);
  return { user, ensure };
}
