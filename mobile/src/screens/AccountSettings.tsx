import { Feather } from "@expo/vector-icons";
import { useCallback, useEffect, useState } from "react";
import { Alert, KeyboardAvoidingView, Platform, ScrollView, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { ApiError, del, get, post } from "../api";
import { Btn, Field, Notice, Press, Rise } from "../components/ui";
import { useSession } from "../session";
import { useToast } from "../toast";
import { C, R, S, T } from "../theme";

type ActiveSession = { id: string; device_name: string; is_current: boolean; expires_at: string };

const describeExpiry = (value: string) => {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Expiry unavailable" : `Expires ${date.toLocaleDateString()}`;
};

export function AccountSettings({ navigation }: { navigation: any }) {
  const { user, logout } = useSession();
  const toast = useToast();
  const [sessions, setSessions] = useState<ActiveSession[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [sessionsError, setSessionsError] = useState<string | null>(null);
  const [sessionsUnsupported, setSessionsUnsupported] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);

  const loadSessions = useCallback(async () => {
    setSessionsLoading(true);
    setSessionsError(null);
    setSessionsUnsupported(false);
    try {
      const response = await get<{ sessions: ActiveSession[] }>("/auth/sessions/");
      setSessions(response.sessions || []);
    } catch (cause) {
      const apiError = cause instanceof ApiError ? cause : null;
      if (apiError?.status === 501) setSessionsUnsupported(true);
      else setSessionsError(cause instanceof Error ? cause.message : "Couldn't load active sessions.");
    } finally {
      setSessionsLoading(false);
    }
  }, []);

  useEffect(() => { void loadSessions(); }, [loadSessions]);

  const changePassword = async () => {
    setPasswordError(null);
    if (!currentPassword) { setPasswordError("Enter your current password."); return; }
    if (newPassword.length < 12) { setPasswordError("Use at least 12 characters for your new password."); return; }
    if (newPassword !== confirmPassword) { setPasswordError("The new passwords don't match."); return; }
    if (currentPassword === newPassword) { setPasswordError("Choose a password different from your current one."); return; }

    setChangingPassword(true);
    try {
      await post("/auth/password/change/", { current_password: currentPassword, new_password: newPassword });
      toast("Password changed. Please sign in again.", "ok");
      // The backend intentionally invalidates the current session after a password change.
      await logout().catch(() => undefined);
      navigation.popToTop();
    } catch (cause) {
      const body = cause instanceof ApiError ? cause.body as Record<string, unknown> | undefined : undefined;
      const passwordMessages = body?.new_password;
      setPasswordError(Array.isArray(passwordMessages) ? String(passwordMessages[0]) : cause instanceof Error ? cause.message : "Couldn't change your password.");
    } finally {
      setChangingPassword(false);
    }
  };

  const revoke = (session: ActiveSession) => {
    Alert.alert("Sign out this session?", "That device will need to sign in again to access this account.", [
      { text: "Cancel", style: "cancel" },
      { text: "Revoke session", style: "destructive", onPress: () => void (async () => {
        try {
          await del(`/auth/sessions/${encodeURIComponent(session.id)}/`);
          setSessions((items) => items.filter((item) => item.id !== session.id));
          toast("Session revoked.", "ok");
        } catch (cause) {
          toast(cause instanceof Error ? cause.message : "Couldn't revoke this session.", "bad");
        }
      })() },
    ]);
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top"]}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={{ padding: S.screen, paddingBottom: 36, gap: 18 }} keyboardShouldPersistTaps="handled">
          <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
            <Press onPress={() => navigation.goBack()} label="Back to profile" style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, alignItems: "center", justifyContent: "center" }}>
              <Feather name="arrow-left" size={20} color={C.ink} />
            </Press>
            <View style={{ flex: 1, gap: 2 }}>
              <Text style={T.h2}>Account & security</Text>
              <Text style={T.small}>Manage your sign-in and active devices.</Text>
            </View>
          </View>

          <Rise style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 16, gap: 10 }}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
              <View style={{ width: 42, height: 42, borderRadius: 14, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" }}><Feather name="user-check" size={19} color={C.blueDeep} /></View>
              <View style={{ flex: 1 }}><Text style={T.h3}>Account identity</Text><Text style={T.small}>{user?.email || "Signed-in account"}</Text></View>
              <View style={{ backgroundColor: user?.email_verified ? C.statusSuccessBackground : C.amber, borderRadius: R.pill, paddingHorizontal: 10, paddingVertical: 6 }}>
                <Text style={{ color: user?.email_verified ? C.success : C.warn, fontSize: 11, fontWeight: "800" }}>{user?.email_verified ? "VERIFIED" : "UNVERIFIED"}</Text>
              </View>
            </View>
            {!user?.email_verified ? <Notice tone="warn">Verify your email before creating or publishing projects.</Notice> : null}
          </Rise>

          <Rise i={1} style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 18, gap: 14 }}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
              <Feather name="lock" size={19} color={C.blueDeep} />
              <View style={{ flex: 1, gap: 2 }}><Text style={T.h3}>Change password</Text><Text style={T.small}>You'll be signed out after a successful change.</Text></View>
            </View>
            {!user?.email_verified ? <Notice tone="warn">Verify your email before changing the password. You can request verification from your profile.</Notice> : null}
            {passwordError ? <Notice tone="bad">{passwordError}</Notice> : null}
            <View>
              <Field label="Current password" value={currentPassword} onChangeText={setCurrentPassword} secureTextEntry={!showCurrent} autoCapitalize="none" autoCorrect={false} autoComplete="current-password" />
              <Press onPress={() => setShowCurrent((value) => !value)} label={showCurrent ? "Hide current password" : "Show current password"} style={{ position: "absolute", right: 5, top: 25, width: 48, height: 48, alignItems: "center", justifyContent: "center" }}><Feather name={showCurrent ? "eye-off" : "eye"} size={17} color={C.textSecondary} /></Press>
            </View>
            <View>
              <Field label="New password" value={newPassword} onChangeText={setNewPassword} secureTextEntry={!showNew} autoCapitalize="none" autoCorrect={false} autoComplete="new-password" hint="Use at least 12 characters and avoid common passwords." />
              <Press onPress={() => setShowNew((value) => !value)} label={showNew ? "Hide new password" : "Show new password"} style={{ position: "absolute", right: 5, top: 25, width: 48, height: 48, alignItems: "center", justifyContent: "center" }}><Feather name={showNew ? "eye-off" : "eye"} size={17} color={C.textSecondary} /></Press>
            </View>
            <Field label="Confirm new password" value={confirmPassword} onChangeText={setConfirmPassword} secureTextEntry={!showNew} autoCapitalize="none" autoCorrect={false} autoComplete="new-password" />
            <Btn title="Update password" loading={changingPassword} disabled={!user?.email_verified || changingPassword || !currentPassword || !newPassword || !confirmPassword} onPress={() => void changePassword()} />
          </Rise>

          <Rise i={2} style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 18, gap: 12 }}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
              <Feather name="smartphone" size={19} color={C.blueDeep} />
              <View style={{ flex: 1, gap: 2 }}><Text style={T.h3}>Active sessions</Text><Text style={T.small}>Sign out devices you no longer recognize.</Text></View>
              <Press onPress={() => void loadSessions()} label="Refresh active sessions" style={{ width: 44, height: 44, alignItems: "center", justifyContent: "center" }}><Feather name="refresh-cw" size={17} color={C.blueDeep} /></Press>
            </View>
            {sessionsLoading ? <Text style={T.small}>Loading active sessions…</Text> : null}
            {sessionsUnsupported ? <Notice tone="info">Session management is not available with the current server session configuration. Your account remains protected by the normal sign-in and password controls.</Notice> : null}
            {sessionsError ? <Notice tone="bad">{sessionsError}</Notice> : null}
            {!sessionsLoading && !sessionsUnsupported && !sessionsError && sessions.length === 0 ? <Text style={T.small}>No active sessions were returned by the server.</Text> : null}
            {sessions.map((session) => (
              <View key={session.id} style={{ flexDirection: "row", alignItems: "center", gap: 10, borderTopWidth: 1, borderTopColor: C.line, paddingTop: 12 }}>
                <View style={{ width: 38, height: 38, borderRadius: 13, backgroundColor: C.surfaceSubtle, alignItems: "center", justifyContent: "center" }}><Feather name={session.device_name.toLowerCase().includes("mobile") ? "smartphone" : "monitor"} size={17} color={C.blueDeep} /></View>
                <View style={{ flex: 1, gap: 2 }}>
                  <Text style={{ color: C.ink, fontWeight: "700", fontSize: 13 }}>{session.device_name}{session.is_current ? " · Current" : ""}</Text>
                  <Text style={T.caption}>{describeExpiry(session.expires_at)}</Text>
                </View>
                {session.is_current ? <Text style={{ color: C.success, fontWeight: "800", fontSize: 11 }}>THIS DEVICE</Text> : <Press onPress={() => revoke(session)} label={`Revoke ${session.device_name}`} style={{ paddingHorizontal: 10, paddingVertical: 8, borderRadius: R.pill, backgroundColor: C.statusDangerBackground }}><Text style={{ color: C.danger, fontWeight: "800", fontSize: 11 }}>Revoke</Text></Press>}
              </View>
            ))}
          </Rise>

          <Text style={[T.caption, { textAlign: "center" }]}>Capital Bridge never asks you to share your password or verification code with another person.</Text>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
