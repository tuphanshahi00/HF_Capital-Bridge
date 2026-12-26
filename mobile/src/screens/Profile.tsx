import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useState } from "react";
import { Image } from "expo-image";
import * as ImagePicker from "expo-image-picker";
import { Alert, ScrollView, Text, View } from "react-native";
import { LinearGradient } from "expo-linear-gradient";
import { del, mediaUrl, upload } from "../api";
import { SafeAreaView } from "react-native-safe-area-context";
import { Btn, Field, Notice, Press, Rise } from "../components/ui";
import { API_URL } from "../config";
import { RootStack } from "../nav";
import { openSystemSettings, useNotifs } from "../push";
import { useToast } from "../toast";
import { useSession } from "../session";
import { C, R, S, T } from "../theme";

export function Profile() {
  const nav = useNavigation<NativeStackNavigationProp<RootStack>>();
  const { user, logout, updateProfile, refresh } = useSession();
  const [edit, setEdit] = useState(false);
  const [name, setName] = useState(user?.display_name || "");
  const [bio, setBio] = useState(user?.bio || "");
  const [location, setLocation] = useState(user?.location || "");
  const [website, setWebsite] = useState(user?.website || "");
  const [busy, setBusy] = useState(false);
  const nt = useNotifs();
  const toast = useToast();

  const pickAvatar = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) { toast("Allow photo access to choose a picture.", "bad"); return; }
    const result = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], allowsEditing: true, aspect: [1, 1], quality: 0.8 });
    if (result.canceled || !result.assets[0]) return;
    const asset = result.assets[0];
    if (asset.fileSize && asset.fileSize > 2 * 1024 * 1024) { toast("Choose a profile picture smaller than 2 MB.", "bad"); return; }
    const form = new FormData();
    form.append("file", { uri: asset.uri, name: asset.fileName || "avatar.jpg", type: asset.mimeType || "image/jpeg" } as unknown as Blob);
    try {
      await upload("/auth/avatar/", form);
      await refresh();
      toast("Profile picture updated.", "ok");
    } catch (cause) {
      toast(cause instanceof Error ? cause.message : "Upload failed.", "bad");
    }
  };

  const removeAvatar = () => Alert.alert("Remove profile picture?", "Your profile will use your initials instead.", [
    { text: "Cancel", style: "cancel" },
    { text: "Remove", style: "destructive", onPress: () => void (async () => {
      try { await del("/auth/avatar/"); await refresh(); toast("Profile picture removed.", "ok"); }
      catch (cause) { toast(cause instanceof Error ? cause.message : "Couldn't remove the picture.", "bad"); }
    })() },
  ]);

  const save = async () => {
    if (website.trim() && !/^https?:\/\//i.test(website.trim())) {
      toast("Website links must start with https:// or http://.", "bad");
      return;
    }
    setBusy(true);
    try {
      await updateProfile({ display_name: name.trim(), bio: bio.trim(), location: location.trim(), website: website.trim() });
      setEdit(false);
      toast("Your profile has been updated.", "ok");
    } catch (cause) {
      Alert.alert("Couldn't save profile", cause instanceof Error ? cause.message : "Please check your details and try again.");
    } finally {
      setBusy(false);
    }
  };

  const openVerify = () => {
    if (user?.email) nav.navigate("Verify", { email: user.email });
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top"]}>
      <ScrollView contentContainerStyle={{ padding: S.screenCompact, paddingBottom: 34, gap: 16 }}>
        <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
          <View style={{ gap: 2 }}><Text style={T.h1}>Your profile</Text><Text style={T.small}>Manage your Capital Bridge identity.</Text></View>
          {user ? <Press onPress={() => nav.navigate("AccountSettings")} label="Account and security settings" style={{ width: 48, height: 48, borderRadius: 16, backgroundColor: C.white, borderWidth: 1, borderColor: C.line, alignItems: "center", justifyContent: "center" }}><Feather name="settings" size={19} color={C.navy} /></Press> : null}
        </View>

        {user ? (
          <>
            <Rise>
              <LinearGradient colors={[C.navy, C.blueDeep, C.blue]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ borderRadius: R.xl, padding: 18, gap: 14, overflow: "hidden" }}>
                <View style={{ flexDirection: "row", alignItems: "center", gap: 14 }}>
                  <Press onPress={pickAvatar} label="Change profile picture" style={{ width: 72, height: 72, borderRadius: 25, backgroundColor: "rgba(255,255,255,0.16)", borderWidth: 1, borderColor: "rgba(255,255,255,0.35)", alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
                    {user.avatar_url ? <Image source={{ uri: mediaUrl(user.avatar_url) }} style={{ width: 72, height: 72 }} contentFit="cover" /> : <Text style={{ color: C.white, fontWeight: "800", fontSize: 27 }}>{(user.display_name || user.email)[0].toUpperCase()}</Text>}
                  </Press>
                  <View style={{ flex: 1, gap: 5 }}>
                    <Text style={{ color: C.white, fontSize: 19, fontWeight: "800" }}>{user.display_name || "Your account"}</Text>
                    <Text style={{ color: "rgba(255,255,255,0.82)", fontSize: 12 }}>{user.email}</Text>
                    <View style={{ flexDirection: "row", alignItems: "center", gap: 5 }}>
                      <Feather name={user.email_verified ? "shield" : "alert-circle"} size={12} color={user.email_verified ? "#9EF0CB" : "#FFE2A8"} />
                      <Text style={{ color: user.email_verified ? "#C9F7E1" : "#FFE2A8", fontSize: 11, fontWeight: "800" }}>{user.email_verified ? "Verified account" : "Email verification required"}</Text>
                    </View>
                  </View>
                </View>
                <View style={{ flexDirection: "row", gap: 8 }}>
                  <Press onPress={pickAvatar} label="Update picture" style={{ flex: 1, minHeight: 42, borderRadius: R.pill, backgroundColor: "rgba(255,255,255,0.16)", borderWidth: 1, borderColor: "rgba(255,255,255,0.24)", alignItems: "center", justifyContent: "center", flexDirection: "row", gap: 7 }}>
                    <Feather name="camera" color={C.white} size={15} /><Text style={{ color: C.white, fontWeight: "800", fontSize: 12 }}>Update photo</Text>
                  </Press>
                  {user.avatar_url ? <Press onPress={removeAvatar} label="Remove profile picture" style={{ width: 44, minHeight: 42, borderRadius: R.pill, backgroundColor: "rgba(255,255,255,0.16)", alignItems: "center", justifyContent: "center" }}><Feather name="trash-2" color={C.white} size={15} /></Press> : null}
                </View>
                <View pointerEvents="none" style={{ position: "absolute", width: 150, height: 150, borderRadius: 75, borderWidth: 1, borderColor: "rgba(255,255,255,0.15)", right: -60, top: -70 }} />
              </LinearGradient>
            </Rise>

            {!user.email_verified ? (
              <Rise i={1}>
                <View style={{ backgroundColor: C.amber, borderRadius: R.lg, padding: 14, gap: 9 }}>
                  <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}><Feather name="mail" size={17} color={C.warn} /><Text style={{ color: C.warn, fontWeight: "800", fontSize: 13 }}>Verify your email</Text></View>
                  <Text style={{ color: C.warn, fontSize: 12, lineHeight: 18 }}>Email verification is required before you can create and publish projects.</Text>
                  <Btn title="Verify email address" kind="light" onPress={openVerify} />
                </View>
              </Rise>
            ) : null}

            {edit ? (
              <Rise style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 17, gap: 13 }}>
                <Text style={T.h3}>Edit profile details</Text>
                <Field label="Display name" value={name} onChangeText={setName} maxLength={40} autoCapitalize="words" hint="3–40 characters. This name is visible to the community." />
                <Field label="About you" value={bio} onChangeText={setBio} multiline maxLength={300} hint={`${bio.length}/300 characters`} />
                <Field label="Location" value={location} onChangeText={setLocation} maxLength={100} placeholder="City, country" />
                <Field label="Website" value={website} onChangeText={setWebsite} maxLength={200} keyboardType="url" autoCapitalize="none" autoCorrect={false} placeholder="https://example.com" />
                <Btn title="Save changes" loading={busy} disabled={busy || !name.trim()} onPress={() => void save()} />
                <Btn title="Cancel" kind="ghost" disabled={busy} onPress={() => setEdit(false)} />
              </Rise>
            ) : (
              <Rise i={1} style={{ gap: 10 }}>
                <Text style={T.h3}>Account</Text>
                <Item icon="edit-3" label="Edit profile" detail="Name, bio, location and website" onPress={() => { setName(user.display_name || ""); setBio(user.bio || ""); setLocation(user.location || ""); setWebsite(user.website || ""); setEdit(true); }} />
                <Item icon="shield" label="Account & security" detail="Password and active sessions" onPress={() => nav.navigate("AccountSettings")} />
                <Item icon="bell" label={nt.state === "granted" ? "Notifications are on" : nt.state === "denied" ? "Notifications are blocked" : "Turn on notifications"} detail={nt.state === "denied" ? "Open device settings to enable" : "Receive important project updates"} onPress={() => { if (nt.state === "granted") toast("Notifications are enabled.", "ok"); else if (nt.state === "denied") openSystemSettings(); else void nt.turnOn().then(() => toast("Notification permission updated.", "ok")); }} />
                <Item icon="message-circle" label="Messages" detail="Chat with innovators and investors" onPress={() => nav.navigate("Chats")} />
                <Item icon="folder" label="My projects" detail="Manage your drafts and submissions" onPress={() => nav.navigate("MyProjects")} />
                <Item icon="plus-circle" label="Start a project" detail="Create a new project submission" onPress={() => (user.email_verified ? nav.navigate("NewProject") : Alert.alert("Verify your email first", "Projects can only be created by verified accounts."))} />
              </Rise>
            )}

            <Rise i={2}>
              <Btn title="Sign out" kind="ghost" onPress={() => Alert.alert("Sign out?", "You can continue browsing Capital Bridge as a guest.", [{ text: "Cancel", style: "cancel" }, { text: "Sign out", style: "destructive", onPress: () => void logout().catch((cause) => toast(cause instanceof Error ? cause.message : "Signed out locally.", "info")) }])} />
            </Rise>
          </>
        ) : (
          <Rise style={{ backgroundColor: C.white, borderRadius: R.xl, borderWidth: 1, borderColor: C.line, padding: 20, gap: 14 }}>
            <View style={{ width: 64, height: 64, borderRadius: 22, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center", alignSelf: "center" }}><Feather name="user" size={28} color={C.blueDeep} /></View>
            <Text style={[T.h2, { textAlign: "center" }]}>Your Capital Bridge account</Text>
            <Text style={[T.small, { textAlign: "center", lineHeight: 20 }]}>Sign in or create an account to follow projects, join discussions and manage your own project submissions.</Text>
            <Btn title="Sign in" onPress={() => nav.navigate("Auth", { mode: "login" })} />
            <Btn title="Create an account" kind="ghost" onPress={() => nav.navigate("Auth", { mode: "register" })} />
          </Rise>
        )}
        <Text style={[T.caption, { textAlign: "center", marginTop: 6 }]}>Capital Bridge · v0.5.0{__DEV__ ? `\n${API_URL}` : ""}</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

function Item({ icon, label, detail, onPress }: { icon: React.ComponentProps<typeof Feather>["name"]; label: string; detail: string; onPress: () => void }) {
  return (
    <Press onPress={onPress} label={label} style={{ minHeight: 68, flexDirection: "row", alignItems: "center", gap: 12, backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, paddingHorizontal: 15, paddingVertical: 11 }}>
      <View style={{ width: 40, height: 40, borderRadius: 13, backgroundColor: C.statusInfoBackground, alignItems: "center", justifyContent: "center" }}><Feather name={icon} size={17} color={C.blueDeep} /></View>
      <View style={{ flex: 1, gap: 2 }}><Text style={{ color: C.ink, fontWeight: "800", fontSize: 14 }}>{label}</Text><Text style={T.caption}>{detail}</Text></View>
      <Feather name="chevron-right" size={19} color={C.textSecondary} />
    </Press>
  );
}
