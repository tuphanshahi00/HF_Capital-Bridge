import { Feather } from "@expo/vector-icons";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  Text,
  View,
} from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { Image } from "expo-image";
import { SafeAreaView } from "react-native-safe-area-context";
import { ApiError, get, post } from "../api";
import { Btn, Field, Notice, Press, Rise } from "../components/ui";
import { useSession } from "../session";
import { C, R, S, T } from "../theme";

const fieldErr = (error: unknown, key: string): string | null => {
  const body = error instanceof ApiError ? error.body as Record<string, unknown> | undefined : undefined;
  const value = body?.[key];
  return Array.isArray(value) ? String(value[0]) : typeof value === "string" ? value : null;
};
const validEmail = (value: string) => /^\S+@\S+\.\S+$/.test(value.trim());

type Availability = {
  email?: { available: boolean; message?: string; code?: string };
  display_name?: { available: boolean; message?: string; code?: string };
};

export function AuthScreen({ route, navigation }: { route: { params?: { mode?: "login" | "register"; reason?: string } }; navigation: any }) {
  const { login } = useSession();
  const [mode, setMode] = useState<"login" | "register">(route.params?.mode || "login");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmation, setShowConfirmation] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string | null>>({});
  const [availability, setAvailability] = useState<Availability>({});
  const [checkingAvailability, setCheckingAvailability] = useState(false);
  const availabilityRequest = useRef(0);
  const isRegister = mode === "register";

  useEffect(() => {
    if (route.params?.mode) setMode(route.params.mode);
  }, [route.params?.mode]);

  const emailLooksValid = useMemo(() => validEmail(email), [email]);

  const checkAvailability = async () => {
    if (!isRegister) return;
    const cleanName = name.trim();
    if (!emailLooksValid && cleanName.length < 3) return;
    const requestId = ++availabilityRequest.current;
    const emailSnapshot = email.trim();
    const nameSnapshot = cleanName;
    setCheckingAvailability(true);
    try {
      const params = new URLSearchParams();
      if (emailLooksValid) params.set("email", emailSnapshot);
      if (cleanName.length >= 3) params.set("display_name", nameSnapshot);
      const result = await get<Availability>(`/auth/availability/?${params.toString()}`);
      if (requestId === availabilityRequest.current && email.trim() === emailSnapshot && name.trim() === nameSnapshot) {
        setAvailability(result);
      }
    } catch {
      // The server validates uniqueness and policy again at registration time.
    } finally {
      if (requestId === availabilityRequest.current) setCheckingAvailability(false);
    }
  };

  const validate = (): boolean => {
    const next: Record<string, string | null> = {};
    if (!emailLooksValid) next.email = "Enter a valid email address.";
    if (isRegister && (name.trim().length < 3 || name.trim().length > 40)) {
      next.display_name = "Your name must be between 3 and 40 characters.";
    }
    if (!password) next.password = "Enter your password.";
    if (isRegister && password.length < 12) next.password = "Use at least 12 characters for a stronger password.";
    if (isRegister && confirmPassword !== password) next.confirm_password = "The passwords don't match.";
    if (isRegister && availability.email?.available === false) next.email = availability.email.message || "This email cannot be used.";
    if (isRegister && availability.display_name?.available === false) next.display_name = availability.display_name.message || "Choose another display name.";
    setFieldErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async () => {
    setError(null);
    if (!validate()) return;
    setBusy(true);
    try {
      if (isRegister) {
        await post("/auth/register/", { email: email.trim().toLowerCase(), display_name: name.trim(), password });
        navigation.replace("Verify", { email: email.trim().toLowerCase() });
      } else {
        await login(email.trim().toLowerCase(), password);
        navigation.goBack();
      }
    } catch (cause) {
      if (cause instanceof ApiError && (
        cause.code === "email_unverified"
        || (cause.status === 403 && /verify your email/i.test(cause.message))
      )) {
        // The current login endpoint reports an unverified account as a 403 detail
        // (registration uses the structured `email_unverified` code).
        navigation.replace("Verify", { email: email.trim().toLowerCase() });
        return;
      }
      setFieldErrors({
        email: fieldErr(cause, "email"),
        display_name: fieldErr(cause, "display_name"),
        password: fieldErr(cause, "password"),
      });
      setError(cause instanceof Error ? cause.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const switchMode = () => {
    availabilityRequest.current += 1;
    setCheckingAvailability(false);
    setMode(isRegister ? "login" : "register");
    setError(null);
    setFieldErrors({});
    setAvailability({});
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top", "bottom"]}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={{ flexGrow: 1, padding: S.screen, paddingBottom: 30, gap: 18 }} keyboardShouldPersistTaps="handled">
          <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
            <Image source={require("../../assets/logo-horizontal.png")} style={{ width: 158, height: 34 }} contentFit="contain" />
            <Press onPress={() => navigation.goBack()} label="Close authentication" style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: C.white, alignItems: "center", justifyContent: "center", borderWidth: 1, borderColor: C.line }}>
              <Feather name="x" size={21} color={C.ink} />
            </Press>
          </View>

          <Rise>
            <LinearGradient colors={[C.navy, C.blueDeep, C.blue]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ borderRadius: R.xl, padding: 22, overflow: "hidden", gap: 12 }}>
              <View style={{ width: 42, height: 42, borderRadius: 14, backgroundColor: "rgba(255,255,255,0.16)", alignItems: "center", justifyContent: "center", borderWidth: 1, borderColor: "rgba(255,255,255,0.22)" }}>
                <Feather name={isRegister ? "users" : "shield"} size={20} color={C.white} />
              </View>
              <Text style={{ color: C.white, fontSize: 27, lineHeight: 34, fontWeight: "800", letterSpacing: -0.6 }}>
                {isRegister ? "Start something meaningful." : "Welcome back."}
              </Text>
              <Text style={{ color: "rgba(255,255,255,0.86)", fontSize: 14, lineHeight: 21 }}>
                {isRegister ? "Create your Capital Bridge account to discover, support and launch projects." : "Sign in securely to continue where your community left off."}
              </Text>
              <View pointerEvents="none" style={{ position: "absolute", right: -35, top: -45, width: 150, height: 150, borderRadius: 75, borderWidth: 1, borderColor: "rgba(255,255,255,0.2)" }} />
              <View pointerEvents="none" style={{ position: "absolute", right: 12, top: 76, width: 60, height: 60, borderRadius: 30, borderWidth: 1, borderColor: "rgba(255,255,255,0.17)" }} />
            </LinearGradient>
          </Rise>

          <View style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 18, gap: 16 }}>
            <View style={{ flexDirection: "row", padding: 4, backgroundColor: C.surfaceSubtle, borderRadius: R.pill, gap: 4 }}>
              <Press onPress={() => { if (isRegister) switchMode(); }} label="Sign in" style={{ flex: 1, minHeight: 42, borderRadius: R.pill, backgroundColor: !isRegister ? C.white : "transparent", alignItems: "center", justifyContent: "center", borderWidth: !isRegister ? 1 : 0, borderColor: C.line }}>
                <Text style={{ color: !isRegister ? C.blueDeep : C.textSecondary, fontWeight: "800", fontSize: 13 }}>Sign in</Text>
              </Press>
              <Press onPress={() => { if (!isRegister) switchMode(); }} label="Create account" style={{ flex: 1, minHeight: 42, borderRadius: R.pill, backgroundColor: isRegister ? C.white : "transparent", alignItems: "center", justifyContent: "center", borderWidth: isRegister ? 1 : 0, borderColor: C.line }}>
                <Text style={{ color: isRegister ? C.blueDeep : C.textSecondary, fontWeight: "800", fontSize: 13 }}>Create account</Text>
              </Press>
            </View>

            <View style={{ gap: 4 }}>
              <Text style={T.h2}>{isRegister ? "Create your account" : "Sign in to Capital Bridge"}</Text>
              <Text style={T.small}>{isRegister ? "Your email will be verified before you can publish a project." : "Use the email address linked to your account."}</Text>
            </View>

            {route.params?.reason ? <Notice tone="info">{route.params.reason}</Notice> : null}
            {error ? <Notice tone="bad">{error}</Notice> : null}

            <View style={{ gap: 14 }}>
              {isRegister ? (
                <Field label="Full name" value={name} onChangeText={(value) => { availabilityRequest.current += 1; setCheckingAvailability(false); setName(value); setAvailability((old) => ({ ...old, display_name: undefined })); }} onBlur={checkAvailability} maxLength={40} autoCapitalize="words" autoComplete="name" error={fieldErrors.display_name || availability.display_name?.message} hint="Use the name you want people to see on your profile." />
              ) : null}
              <Field label="Email address" value={email} onChangeText={(value) => { availabilityRequest.current += 1; setCheckingAvailability(false); setEmail(value); setAvailability((old) => ({ ...old, email: undefined })); }} onBlur={checkAvailability} keyboardType="email-address" autoCapitalize="none" autoCorrect={false} autoComplete="email" error={fieldErrors.email || availability.email?.message} />
              <View>
                <Field label="Password" value={password} onChangeText={setPassword} secureTextEntry={!showPassword} autoCapitalize="none" autoCorrect={false} autoComplete={isRegister ? "new-password" : "current-password"} textContentType={isRegister ? "newPassword" : "password"} error={fieldErrors.password} hint={isRegister ? "At least 12 characters. Avoid common words and your email name." : undefined} />
                <Press onPress={() => setShowPassword((value) => !value)} label={showPassword ? "Hide password" : "Show password"} style={{ position: "absolute", right: 8, top: 29, width: 48, height: 48, alignItems: "center", justifyContent: "center" }}>
                  <Feather name={showPassword ? "eye-off" : "eye"} size={18} color={C.textSecondary} />
                </Press>
              </View>
              {isRegister ? (
                <View>
                  <Field label="Confirm password" value={confirmPassword} onChangeText={setConfirmPassword} secureTextEntry={!showConfirmation} autoCapitalize="none" autoCorrect={false} autoComplete="new-password" textContentType="newPassword" error={fieldErrors.confirm_password} />
                  <Press onPress={() => setShowConfirmation((value) => !value)} label={showConfirmation ? "Hide confirmation" : "Show confirmation"} style={{ position: "absolute", right: 8, top: 29, width: 48, height: 48, alignItems: "center", justifyContent: "center" }}>
                    <Feather name={showConfirmation ? "eye-off" : "eye"} size={18} color={C.textSecondary} />
                  </Press>
                </View>
              ) : null}
            </View>

            {isRegister && (checkingAvailability || (availability.email?.available === true && availability.display_name?.available === true)) ? (
              <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
                <Feather name={checkingAvailability ? "loader" : "check-circle"} size={14} color={C.success} />
                <Text style={{ color: C.success, fontSize: 12, fontWeight: "600" }}>{checkingAvailability ? "Checking availability…" : "Both details appear available. The server will confirm again when you submit."}</Text>
              </View>
            ) : null}

            <Btn title={isRegister ? "Create my account" : "Sign in securely"} loading={busy} disabled={busy || !email.trim() || !password || (isRegister && (!name.trim() || !confirmPassword))} onPress={submit} />
            {!isRegister ? (
              <Press onPress={() => navigation.navigate("Forgot")} label="Forgot your password" style={{ alignSelf: "center", padding: 8 }}>
                <Text style={{ color: C.blueDeep, fontWeight: "800", fontSize: 13 }}>Forgot your password?</Text>
              </Press>
            ) : (
              <Text style={[T.caption, { textAlign: "center", lineHeight: 17 }]}>By creating an account, you agree to use Capital Bridge responsibly. Verification is required before publishing projects.</Text>
            )}
          </View>
          <Text style={[T.caption, { textAlign: "center" }]}>Your account is protected by Capital Bridge security controls.</Text>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

export function VerifyScreen({ route, navigation }: { route: { params: { email: string } }; navigation: any }) {
  const { email } = route.params;
  const { refresh } = useSession();
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [resending, setResending] = useState(false);
  const [retryAfter, setRetryAfter] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  useEffect(() => {
    if (retryAfter <= 0) return;
    const timer = setInterval(() => setRetryAfter((value) => Math.max(0, value - 1)), 1000);
    return () => clearInterval(timer);
  }, [retryAfter > 0]);

  const verify = async () => {
    if (!/^\d{6}$/.test(code.trim())) {
      setError("Enter the six-digit code from your email.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await post("/auth/verify-email/", { email, token: code.trim() });
      await refresh();
      navigation.popToTop();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Couldn't verify your email. Try again.");
      setCode("");
    } finally {
      setBusy(false);
    }
  };

  const resend = async () => {
    setError(null);
    setInfo(null);
    setResending(true);
    try {
      const response = await post<{ delivery?: { message?: string }; retry_after?: number; detail?: string }>("/auth/resend-verification/", { email });
      setInfo(response.delivery?.message || response.detail || "A new verification code was requested.");
      setRetryAfter(Math.max(1, response.retry_after || 60));
    } catch (cause) {
      const apiError = cause instanceof ApiError ? cause : null;
      const retry = (apiError?.body as { retry_after?: number } | undefined)?.retry_after;
      if (retry) setRetryAfter(retry);
      setError(cause instanceof Error ? cause.message : "Couldn't resend the code.");
    } finally {
      setResending(false);
    }
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top", "bottom"]}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={{ flexGrow: 1, padding: S.screen, gap: 18 }} keyboardShouldPersistTaps="handled">
          <Press onPress={() => navigation.goBack()} label="Back" style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: C.white, alignItems: "center", justifyContent: "center", borderWidth: 1, borderColor: C.line }}>
            <Feather name="arrow-left" size={20} color={C.ink} />
          </Press>
          <Rise style={{ alignItems: "center", gap: 12, paddingVertical: 8 }}>
            <LinearGradient colors={[C.blueDeep, C.cyan]} style={{ width: 84, height: 84, borderRadius: 28, alignItems: "center", justifyContent: "center" }}>
              <Feather name="mail" size={34} color={C.white} />
            </LinearGradient>
            <Text style={[T.h1, { textAlign: "center" }]}>Verify your email</Text>
            <Text style={[T.body, { textAlign: "center", color: C.textSecondary }]}>Enter the six-digit code sent to</Text>
            <Text style={{ color: C.navy, fontSize: 15, fontWeight: "800" }}>{email}</Text>
          </Rise>
          <View style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 18, gap: 16 }}>
            {info ? <Notice tone="good">{info}</Notice> : null}
            {error ? <Notice tone="bad">{error}</Notice> : null}
            <Field label="Six-digit verification code" value={code} onChangeText={(value) => setCode(value.replace(/\D/g, "").slice(0, 6))} keyboardType="number-pad" maxLength={6} autoFocus textContentType="oneTimeCode" placeholder="000000" />
            <Btn title="Verify email" loading={busy} disabled={busy || code.trim().length !== 6} onPress={verify} />
            <View style={{ alignItems: "center", gap: 8 }}>
              <Text style={T.small}>Didn't receive the email?</Text>
              <Press onPress={() => void resend()} disabled={resending || retryAfter > 0} label="Resend verification code" style={{ padding: 8 }}>
                <Text style={{ color: resending || retryAfter > 0 ? C.textSecondary : C.blueDeep, fontWeight: "800" }}>{resending ? "Requesting a new code…" : retryAfter > 0 ? `Resend available in ${retryAfter}s` : "Resend code"}</Text>
              </Press>
            </View>
          </View>
          <Notice tone="info">For your security, verification codes expire and repeated incorrect attempts may temporarily lock verification.</Notice>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

export function ForgotScreen({ navigation }: { navigation: any }) {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<{ title: string; message: string } | null>(null);

  const send = async () => {
    if (!validEmail(email)) {
      setError("Enter a valid email address.");
      return;
    }
    setBusy(true);
    setError(null);
    setSuccess(null);
    try {
      const response = await post<{ detail?: string; delivery?: { message?: string } }>("/auth/password/reset/request/", { email: email.trim().toLowerCase() });
      setSuccess({ title: "Reset request received", message: response.delivery?.message || response.detail || "Follow the password reset instructions sent to your email." });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Couldn't request a password reset. Try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top", "bottom"]}>
      <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={{ flexGrow: 1, padding: S.screen, gap: 18 }} keyboardShouldPersistTaps="handled">
          <Press onPress={() => navigation.goBack()} label="Back" style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: C.white, alignItems: "center", justifyContent: "center", borderWidth: 1, borderColor: C.line }}>
            <Feather name="arrow-left" size={20} color={C.ink} />
          </Press>
          <Rise style={{ gap: 10, paddingTop: 12 }}>
            <LinearGradient colors={[C.navy, C.blueDeep]} style={{ width: 68, height: 68, borderRadius: 22, alignItems: "center", justifyContent: "center" }}>
              <Feather name="key" size={28} color={C.white} />
            </LinearGradient>
            <Text style={T.h1}>Reset your password</Text>
            <Text style={[T.body, { color: C.textSecondary }]}>Enter the email address on your account. We'll request a secure reset link from Capital Bridge.</Text>
          </Rise>
          <View style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 18, gap: 16 }}>
            {success ? (
              <>
                <Notice tone="good">{success.message}</Notice>
                <Text style={T.h3}>{success.title}</Text>
                <Text style={T.small}>If the server reports that email delivery is not configured, the link may not have reached your inbox. Contact the platform administrator to enable production email delivery.</Text>
                <Btn title="Back to sign in" onPress={() => navigation.goBack()} />
              </>
            ) : (
              <>
                {error ? <Notice tone="bad">{error}</Notice> : null}
                <Field label="Account email" value={email} onChangeText={setEmail} keyboardType="email-address" autoCapitalize="none" autoCorrect={false} autoComplete="email" />
                <Btn title="Send reset link" loading={busy} disabled={busy || !email.trim()} onPress={() => void send()} />
                <Text style={[T.caption, { lineHeight: 17 }]}>Reset links are time-limited and can only be used once. Your existing password remains active until a valid reset is completed.</Text>
              </>
            )}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
