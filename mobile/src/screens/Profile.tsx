import { Feather } from "@expo/vector-icons";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { useState } from "react";
import { Image } from "expo-image";
import * as ImagePicker from "expo-image-picker";
import { Alert, ScrollView, Text, View } from "react-native";
import { mediaUrl, upload } from "../api";
import { SafeAreaView } from "react-native-safe-area-context";
import { Btn, Field, Notice, Press, Rise } from "../components/ui";
import { API_URL } from "../config";
import { RootStack } from "../nav";
import { openSystemSettings, useNotifs } from "../push";
import { useToast } from "../toast";
import { useSession } from "../session";
import { C, R, T } from "../theme";

export function Profile() {
  const nav = useNavigation<NativeStackNavigationProp<RootStack>>();
  const { user, logout, updateProfile, refresh } = useSession();
  const [edit, setEdit] = useState(false);
  const [name, setName] = useState(user?.display_name || "");
  const [bio, setBio] = useState(user?.bio || "");
  const [busy, setBusy] = useState(false);
  const nt = useNotifs();
  const toast = useToast();
  const pickAvatar = async () => {
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) { toast("Allow photo access to choose a picture.", "bad"); return; }
    const r = await ImagePicker.launchImageLibraryAsync({ mediaTypes: ["images"], allowsEditing: true, aspect: [1, 1], quality: 0.8 });
    if (r.canceled || !r.assets[0]) return;
    const a = r.assets[0];
    if (a.fileSize && a.fileSize > 5 * 1024 * 1024) { toast("Pick a picture under 5 MB.", "bad"); return; }
    const form = new FormData();
    form.append("file", { uri: a.uri, name: a.fileName || "avatar.jpg", type: a.mimeType || "image/jpeg" } as unknown as Blob);
    try { await upload("/auth/avatar/", form); await refresh(); toast("Profile picture updated.", "ok"); }
    catch (e) { toast(e instanceof Error ? e.message : "Upload failed.", "bad"); }
  };
  const save = async () => {
    setBusy(true);
    try { await updateProfile({ display_name: name.trim(), bio: bio.trim() }); setEdit(false); }
    catch (e) { Alert.alert("Couldn't save", e instanceof Error ? e.message : "Try again."); } finally { setBusy(false); }
  };
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: C.canvas }} edges={["top"]}>
      <ScrollView contentContainerStyle={{ padding: 16, gap: 16 }}>
        <Text style={T.h1}>Profile</Text>
        {user ? (
          <Rise style={{ gap: 14 }}>
            <View style={{ backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, padding: 16, flexDirection: "row", gap: 14, alignItems: "center" }}>
              <Press onPress={pickAvatar} label="Change profile picture" style={{ width: 56, height: 56, borderRadius: 28, backgroundColor: C.forest, alignItems: "center", justifyContent: "center", overflow: "hidden" }}>
                {user.avatar_url ? <Image source={{ uri: mediaUrl(user.avatar_url) }} style={{ width: 56, height: 56 }} contentFit="cover" /> : <Text style={{ color: C.white, fontWeight: "800", fontSize: 22 }}>{(user.display_name || user.email)[0].toUpperCase()}</Text>}
              </Press>
              <View style={{ flex: 1 }}><Text style={T.h3}>{user.display_name || "Unnamed"}</Text><Text style={T.small}>{user.email}</Text></View>
            </View>
            {!user.email_verified && <Notice tone="warn">Your email isn't verified yet. Verify it to create projects and get notifications.</Notice>}
            {edit ? (
              <View style={{ gap: 12 }}>
                <Field label="Display name" value={name} onChangeText={setName} maxLength={40} />
                <Field label="Bio" value={bio} onChangeText={setBio} multiline maxLength={300} />
                <Btn title="Save" loading={busy} onPress={save} /><Btn title="Cancel" kind="ghost" onPress={() => setEdit(false)} />
              </View>
            ) : (
              <>
                <Item icon="edit-2" label="Edit profile" onPress={() => { setName(user.display_name); setBio(user.bio); setEdit(true); }} />
                <Item icon="bell" label={nt.state === "granted" ? "Notifications are on" : nt.state === "denied" ? "Notifications are blocked · open settings" : "Turn on notifications (with sound)"}
                  onPress={() => { if (nt.state === "granted") toast("You'll get an alert with sound for new updates.", "ok"); else if (nt.state === "denied") openSystemSettings(); else void nt.turnOn().then(() => toast("Notifications enabled.", "ok")); }} />
                <Item icon="folder" label="My projects" onPress={() => nav.navigate("MyProjects")} />
                <Item icon="plus-circle" label="Start a new project" onPress={() => (user.email_verified ? nav.navigate("NewProject") : Alert.alert("Verify your email first", "Projects can only be created by verified accounts."))} />
              </>
            )}
            <Btn title="Sign out" kind="ghost" onPress={() => Alert.alert("Sign out?", "You can keep browsing as a guest.", [{ text: "Cancel", style: "cancel" }, { text: "Sign out", style: "destructive", onPress: () => void logout() }])} />
          </Rise>
        ) : (
          <Rise style={{ gap: 12 }}>
            <Notice>You're exploring as a guest. Create an account to follow projects, join discussions and launch your own.</Notice>
            <Btn title="Sign in" onPress={() => nav.navigate("Auth", { mode: "login" })} />
            <Btn title="Create an account" kind="ghost" onPress={() => nav.navigate("Auth", { mode: "register" })} />
          </Rise>
        )}
        <Text style={[T.small, { textAlign: "center", marginTop: 12 }]}>Capital Bridge for Android · v0.1.0{__DEV__ ? `\n${API_URL}` : ""}</Text>
      </ScrollView>
    </SafeAreaView>
  );
}
const Item = ({ icon, label, onPress }: { icon: React.ComponentProps<typeof Feather>["name"]; label: string; onPress: () => void }) => (
  <Press onPress={onPress} label={label} style={{ flexDirection: "row", alignItems: "center", gap: 12, backgroundColor: C.white, borderRadius: R.lg, borderWidth: 1, borderColor: C.line, padding: 16 }}>
    <Feather name={icon} size={18} color={C.forest} /><Text style={[T.h3, { flex: 1 }]}>{label}</Text><Feather name="chevron-right" size={18} color={C.mute} />
  </Press>
);
