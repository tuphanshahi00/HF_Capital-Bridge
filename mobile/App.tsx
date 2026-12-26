import { Feather } from "@expo/vector-icons";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { DefaultTheme, NavigationContainer, useNavigationContainerRef } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useCallback, useEffect, useState } from "react";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { SafeAreaProvider } from "react-native-safe-area-context";
import * as Haptics from "expo-haptics";
import Animated, { useAnimatedStyle, useSharedValue, withSequence, withSpring } from "react-native-reanimated";
import { RootStack, Tabs } from "./src/nav";
import { AuthScreen, ForgotScreen, VerifyScreen } from "./src/screens/AuthScreen";
import { AccountSettings } from "./src/screens/AccountSettings";
import { CampaignScreen } from "./src/screens/CampaignScreen";
import { ChatThread, Chats } from "./src/screens/Chat";
import { FinishProject } from "./src/screens/FinishProject";
import { Discover } from "./src/screens/Discover";
import { Home } from "./src/screens/Home";
import { Inbox } from "./src/screens/Inbox";
import { MyProjects } from "./src/screens/MyProjects";
import { OfflineBanner } from "./src/components/OfflineBanner";
import { ErrorBoundary } from "./src/components/ErrorBoundary";
import { NewProject } from "./src/screens/NewProject";
import { Onboarding } from "./src/screens/Onboarding";
import { Profile } from "./src/screens/Profile";
import { ProjectsHub } from "./src/screens/ProjectsHub";
import { Splash } from "./src/screens/Splash";
import { Welcome } from "./src/screens/Welcome";
import { NotifProvider, useNotifs } from "./src/push";
import { SessionProvider } from "./src/session";
import { ToastProvider } from "./src/toast";
import { getItem, KEYS, setItem } from "./src/storage";
import { C } from "./src/theme";
import { resolveLaunchRoute, type LaunchRoute } from "./src/onboarding-flow";

void SplashScreen.preventAutoHideAsync().catch(() => {});

const Stack = createNativeStackNavigator<RootStack>();
const Tab = createBottomTabNavigator<Tabs>();
const linking = { prefixes: ["capitalbridge://"], config: { screens: { Campaign: "campaign/:slug", Main: { screens: { Inbox: "inbox", Discover: "discover", Home: "" } } } } };
const navTheme = { ...DefaultTheme, colors: { ...DefaultTheme.colors, background: C.canvas, primary: C.forest } };
const ICONS: Record<keyof Tabs, React.ComponentProps<typeof Feather>["name"]> = { Home: "home", Discover: "compass", Following: "layers", Inbox: "bell", Profile: "user" };

function TabIcon({ name, color, size, focused }: { name: React.ComponentProps<typeof Feather>["name"]; color: string; size: number; focused: boolean }) {
  const s = useSharedValue(1);
  useEffect(() => { if (focused) s.value = withSequence(withSpring(1.22, { damping: 8, stiffness: 400 }), withSpring(1, { damping: 10 })); }, [focused, s]);
  const st = useAnimatedStyle(() => ({ transform: [{ scale: s.value }] }));
  return <Animated.View style={st}><Feather name={name} size={size - 2} color={color} /></Animated.View>;
}

function MainTabs() {
  const { unread } = useNotifs();
  return (
    <Tab.Navigator screenOptions={({ route }) => ({
      headerShown: false, tabBarActiveTintColor: C.blueDeep, tabBarInactiveTintColor: C.textSecondary,
      tabBarStyle: { backgroundColor: C.white, borderTopColor: C.line, minHeight: 64, paddingBottom: 8, paddingTop: 8 },
      tabBarLabelStyle: { fontSize: 11, fontWeight: "700" },
      tabBarHideOnKeyboard: true,
      tabBarIcon: ({ color, size, focused }) => <TabIcon name={ICONS[route.name]} color={color} size={size} focused={focused} />,
      tabBarBadge: route.name === "Inbox" && unread > 0 ? (unread > 99 ? "99+" : unread) : undefined,
      tabBarBadgeStyle: { backgroundColor: C.danger, color: C.white, fontSize: 10 },
    })} screenListeners={{ tabPress: () => { void Haptics.selectionAsync().catch(() => {}); } }}>
      <Tab.Screen name="Home" component={Home} options={{ tabBarLabel: "Home" }} />
      <Tab.Screen name="Discover" component={Discover as never} options={{ tabBarLabel: "Explore" }} />
      <Tab.Screen name="Following" component={ProjectsHub as never} options={{ tabBarLabel: "Projects" }} />
      <Tab.Screen name="Inbox" component={Inbox} options={{ tabBarLabel: "Updates" }} />
      <Tab.Screen name="Profile" component={Profile} options={{ tabBarLabel: "Profile" }} />
    </Tab.Navigator>
  );
}

type Phase = "splash" | LaunchRoute;

export default function App() {
  const [phase, setPhase] = useState<Phase>("splash");
  const [launchRoute, setLaunchRoute] = useState<LaunchRoute | null>(null);
  const [authAfter, setAuthAfter] = useState<"login" | "register" | null>(null);

  useEffect(() => {
    let active = true;
    void Promise.all([getItem(KEYS.introSeen), getItem(KEYS.onboarded)]).then(([introSeen, appEntered]) => {
      if (active) setLaunchRoute(resolveLaunchRoute(introSeen, appEntered));
    });
    return () => { active = false; };
  }, []);

  const [splashDone, setSplashDone] = useState(false);
  const onSplashDone = useCallback(() => setSplashDone(true), []);
  useEffect(() => { if (splashDone && launchRoute !== null && phase === "splash") setPhase(launchRoute); }, [splashDone, launchRoute, phase]);
  const navRef = useNavigationContainerRef<RootStack>();
  const finishOnboarding = () => { void setItem(KEYS.introSeen, "1"); setPhase("welcome"); };
  const enterApp = (mode: "login" | "register" | null) => { void setItem(KEYS.onboarded, "1"); setAuthAfter(mode); setPhase("app"); };

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <SessionProvider>
          <ErrorBoundary><ToastProvider>
          <OfflineBanner />
          <NotifProvider onOpen={() => { if (navRef.isReady()) navRef.navigate("Main", { screen: "Inbox" } as never); }}>
          <StatusBar style="dark" />
          {phase === "splash" && <Splash onDone={onSplashDone} />}
          {phase === "onboarding" && <Onboarding onDone={finishOnboarding} />}
          {phase === "welcome" && <Welcome onGuest={() => enterApp(null)} onAuth={(m) => enterApp(m)} />}
          {phase === "app" && (
            <NavigationContainer theme={navTheme} linking={linking as never} ref={navRef} onReady={() => { if (authAfter) navRef.navigate("Auth", { mode: authAfter }); }}>
              <Stack.Navigator screenOptions={{ headerShown: false, animation: "slide_from_right" }}
                initialRouteName="Main">
                <Stack.Screen name="Main" component={MainTabs} />
                <Stack.Screen name="Campaign" component={CampaignScreen as never} />
                <Stack.Screen name="Auth" component={AuthScreen as never} options={{ presentation: "modal", animation: "slide_from_bottom" }} />
                <Stack.Screen name="Verify" component={VerifyScreen as never} />
                <Stack.Screen name="Chats" component={Chats as never} />
                <Stack.Screen name="ChatThread" component={ChatThread as never} />
                <Stack.Screen name="FinishProject" component={FinishProject as never} />
                <Stack.Screen name="MyProjects" component={MyProjects as never} />
                <Stack.Screen name="Forgot" component={ForgotScreen as never} options={{ presentation: "card", animation: "slide_from_right" }} />
                <Stack.Screen name="AccountSettings" component={AccountSettings as never} options={{ presentation: "card", animation: "slide_from_right" }} />
                <Stack.Screen name="NewProject" component={NewProject as never} options={{ presentation: "modal", animation: "slide_from_bottom" }} />
              </Stack.Navigator>
            </NavigationContainer>
          )}
          </NotifProvider>
          </ToastProvider></ErrorBoundary>
        </SessionProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}
