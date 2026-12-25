import { Feather } from "@expo/vector-icons";
import { useState } from "react";
import { KeyboardAvoidingView, Platform, ScrollView, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { ApiError, get, post } from "../api";
import { Btn, Field, Notice, Press, Rise } from "../components/ui";
import { useSession } from "../session";
import { C, T } from "../theme";

const fieldErr = (e: unknown, k: string): string | null => {
  const b = e instanceof ApiError ? (e.body as Record<string, unknown> | undefined) : undefined;
  const v = b?.[k];
  return Array.isArray(v) ? String(v[0]) : typeof v === "string" ? v : null;
};

export function AuthScreen({ route, navigation }: { route: { params?: { mode?: "login" | "register"; reason?: string } }; navigation: any }) {
  const { login } = useSession();
  const [mode, setMode] = useState<"login" | "register">(route.params?.mode || "login");
  const [email, setEmail] = useState(""); const [name, setName] = useState(""); const [password, setPassword] = useState("");
  const [show, setShow] = useState(false); const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null); const [fe, setFe] = useState<Record<string, string | null>>({});
  const [avail, setAvail] = useState<string | null>(null);
  const reg = mode === "register";

  const check = async () => {
    if (!reg || !/^\S+@\S+\.\S+$/.test(email)) return;
    try { const a = await get<{ email?: { available: boolean; message?: string }; display_name?: { available: boolean; message?: string } }>(`/auth/availability/?email=${encodeURIComponent(email.trim())}&display_name=${encodeURIComponent(name.trim())}`); setAvail(a.email && !a.email.available ? a.email.message || "That email is already in use." : null); } catch { /* optional check */ }
  };

  const submit = async () => {
    setErr(null); setFe({}); setBusy(true);
    try {
      if (reg) {
        await post("/auth/register/", { email: email.trim(), display_name: name.trim(), password });
        navigation.replace("Verify", { email: email.trim() });
      } else {
        await login(email.trim(), password);
        navigation.goBack();
      }
    } catch (e) {
      if (e instanceof ApiError && e.code === "email_unverified") { navigation.replace("Verify", { email: email.trim() }); return; }
      setFe({ email: fieldErr(e, "email"), display_name: fieldErr(e, "display_name"), password: fieldErr(e, "password") });
      setErr(e instanceof Error ? e.message : "Something went wrong.");
    } finally { setBusy(false); }
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={{ padding: 20, gap: 16 }} keyboardShouldPersistTaps="handled">
          <Press onPress={() => navigation.goBack()} label="Close" style={{ alignSelf: "flex-start", padding: 6 }}><Feather name="x" size={24} color={C.ink} /></Press>
          <Rise>
            <Text style={T.h1}>{reg ? "Create your account" : "Welcome back"}</Text>
            <Text style={[T.small, { fontSize: 14, marginTop: 4 }]}>{reg ? "One account to follow, discuss and launch projects." : "Sign in to continue."}</Text>
          </Rise>
          {route.params?.reason && <Rise i={1}><Notice tone="good">{route.params.reason}</Notice></Rise>}
          {err && <Notice tone="bad">{err}</Notice>}
          <Rise i={2} style={{ gap: 14 }}>
            {reg && <Field label="Display name" value={name} onChangeText={setName} maxLength={40} autoCapitalize="words" error={fe.display_name} hint="Shown publicly. 3–40 characters." />}
            <Field label="Email" value={email} onChangeText={(v) => { setEmail(v); setAvail(null); }} onBlur={check} keyboardType="email-address" autoCapitalize="none" autoCorrect={false} autoComplete="email" error={fe.email || avail} />
            <View>
              <Field label="Password" value={password} onChangeText={setPassword} secureTextEntry={!show} autoCapitalize="none" autoComplete={reg ? "new-password" : "current-password"} error={fe.password} hint={reg ? "At least 12 characters, not common, not containing your email name." : undefined} />
              <Press onPress={() => setShow(!show)} label={show ? "Hide password" : "Show password"} style={{ position: "absolute", right: 14, top: 34 }}><Feather name={show ? "eye-off" : "eye"} size={18} color={C.mute} /></Press>
            </View>
            <Btn title={reg ? "Create account" : "Sign in"} loading={busy} disabled={!email || !password || (reg && !name)} onPress={submit} />
            {!reg && <Press onPress={() => navigation.navigate("Forgot")} label="Forgot password" style={{ alignSelf: "center", padding: 6 }}><Text style={{ color: C.forest, fontWeight: "700" }}>Forgot your password?</Text></Press>}
          </Rise>
          <Press onPress={() => { setMode(reg ? "login" : "register"); setErr(null); setFe({}); }} label="Switch mode" style={{ alignItems: "center", padding: 10 }}>
            <Text style={T.body}>{reg ? "Already have an account? " : "New here? "}<Text style={{ color: C.forest, fontWeight: "800" }}>{reg ? "Sign in" : "Create an account"}</Text></Text>
          </Press>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

export function VerifyScreen({ route, navigation }: { route: { params: { email: string } }; navigation: any }) {
  const { email } = route.params;
  const { refresh } = useSession();
  const [code, setCode] = useState(""); const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null); const [info, setInfo] = useState<string | null>(null);
  const verify = async () => {
    setBusy(true); setErr(null);
    try { await post("/auth/verify-email/", { email, token: code.trim() }); await refresh(); navigation.popToTop(); }
    catch (e) { setErr(e instanceof Error ? e.message : "Couldn't verify."); setCode(""); } finally { setBusy(false); }
  };
  const resend = async () => {
    setErr(null); setInfo(null);
    try { const r = await post<{ delivery?: { message?: string } }>("/auth/resend-verification/", { email }); setInfo(r.delivery?.message || "A new code was requested."); }
    catch (e) { setErr(e instanceof Error ? e.message : "Couldn't resend."); }
  };
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <ScrollView contentContainerStyle={{ padding: 20, gap: 16 }} keyboardShouldPersistTaps="handled">
        <Press onPress={() => navigation.goBack()} label="Back" style={{ alignSelf: "flex-start", padding: 6 }}><Feather name="arrow-left" size={24} color={C.ink} /></Press>
        <Rise><Text style={T.h1}>Enter your code</Text><Text style={[T.small, { fontSize: 14, marginTop: 4 }]}>We sent a verification code to {email}. It expires in 10 minutes.</Text></Rise>
        {info && <Notice tone="good">{info}</Notice>}{err && <Notice tone="bad">{err}</Notice>}
        <Field label="Verification code" value={code} onChangeText={setCode} keyboardType="number-pad" maxLength={8} autoFocus />
        <Btn title="Verify email" loading={busy} disabled={code.trim().length < 4} onPress={verify} />
        <Btn title="Resend code" kind="ghost" onPress={resend} />
      </ScrollView>
    </SafeAreaView>
  );
}

export function ForgotScreen({ navigation }: { navigation: any }) {
  const [email, setEmail] = useState(""); const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null); const [ok, setOk] = useState<string | null>(null);
  const send = async () => {
    setBusy(true); setErr(null); setOk(null);
    try { const r = await post<{ detail?: string; delivery?: { message?: string } }>("/auth/password/reset/request/", { email: email.trim() }); setOk(r.delivery?.message || r.detail || "Request received."); }
    catch (e) { setErr(e instanceof Error ? e.message : "Couldn't send."); } finally { setBusy(false); }
  };
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }}>
      <ScrollView contentContainerStyle={{ padding: 20, gap: 16 }} keyboardShouldPersistTaps="handled">
        <Press onPress={() => navigation.goBack()} label="Back" style={{ alignSelf: "flex-start", padding: 6 }}><Feather name="arrow-left" size={24} color={C.ink} /></Press>
        <Text style={T.h1}>Reset your password</Text>
        <Text style={[T.small, { fontSize: 14 }]}>Enter your account email. If mail delivery is configured, we'll send a reset link that opens in your browser.</Text>
        {ok && <Notice tone="good">{ok}</Notice>}{err && <Notice tone="bad">{err}</Notice>}
        <Field label="Email" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" autoCorrect={false} />
        <Btn title="Send reset link" loading={busy} disabled={!email} onPress={send} />
      </ScrollView>
    </SafeAreaView>
  );
}
