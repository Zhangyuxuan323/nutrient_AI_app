import { MaterialCommunityIcons } from "@expo/vector-icons";
import { useRef, useState } from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { API_URL, ApiError, AuthSession, login, registerAccount } from "./api";

interface AuthenticationScreenProps {
  onAuthenticated: (session: AuthSession) => Promise<void>;
}

export function AuthenticationScreen({ onAuthenticated }: AuthenticationScreenProps) {
  const passwordInput = useRef<TextInput>(null);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Kept out of `error` so a connection fault reads differently from a wrong
  // password. A tester who cannot reach the API needs to be able to tell us
  // which address failed and how, without a debug build.
  const [diagnostic, setDiagnostic] = useState<string | null>(null);

  async function submit() {
    if (!email.trim()) {
      setError("Enter your email address.");
      return;
    }
    if (password.length < 12) {
      setError("Password must contain at least 12 characters.");
      passwordInput.current?.focus();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const session = mode === "login"
        ? await login(email.trim(), password)
        : await registerAccount(email.trim(), password);
      await onAuthenticated(session);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Account request failed");
      if (caught instanceof ApiError && caught.category !== "authentication" && caught.status !== 401) {
        setDiagnostic(
          `${caught.category}${caught.status ? ` (HTTP ${caught.status})` : ""} · ${API_URL || "no API URL in this build"}`,
        );
      } else {
        setDiagnostic(null);
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <SafeAreaView style={styles.screen}>
      <KeyboardAvoidingView
        style={styles.keyboardView}
        behavior={Platform.OS === "ios" ? "padding" : "height"}
      >
        <ScrollView
          contentContainerStyle={styles.content}
          keyboardShouldPersistTaps="handled"
          keyboardDismissMode="interactive"
        >
        <View style={styles.mark}>
          <MaterialCommunityIcons name="sprout" size={34} color="#18302a" />
        </View>
        <Text style={styles.eyebrow}>FoodTaste</Text>
        <Text style={styles.title}>Your nutrition ledger</Text>
        <View style={styles.segmented}>
          <Pressable
            style={[styles.segment, mode === "login" && styles.activeSegment]}
            onPress={() => setMode("login")}
          >
            <Text style={[styles.segmentText, mode === "login" && styles.activeSegmentText]}>Sign in</Text>
          </Pressable>
          <Pressable
            style={[styles.segment, mode === "register" && styles.activeSegment]}
            onPress={() => setMode("register")}
          >
            <Text style={[styles.segmentText, mode === "register" && styles.activeSegmentText]}>Create account</Text>
          </Pressable>
        </View>
        <Text style={styles.label}>Email</Text>
        <TextInput
          style={styles.input}
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          autoComplete="email"
          keyboardType="email-address"
          returnKeyType="next"
          blurOnSubmit={false}
          onSubmitEditing={() => passwordInput.current?.focus()}
        />
        <Text style={styles.label}>Password</Text>
        <TextInput
          ref={passwordInput}
          style={styles.input}
          value={password}
          onChangeText={setPassword}
          secureTextEntry
          autoComplete={mode === "login" ? "current-password" : "new-password"}
          returnKeyType="done"
          onSubmitEditing={() => { if (!busy) void submit(); }}
        />
        {mode === "register" ? <Text style={styles.hint}>Use at least 12 characters.</Text> : null}
        {error ? <Text style={styles.error}>{error}</Text> : null}
        {diagnostic ? <Text style={styles.diagnostic}>{diagnostic}</Text> : null}
        <Pressable
          style={({ pressed }) => [styles.button, pressed && styles.buttonPressed]}
          onPress={() => void submit()}
          disabled={busy}
        >
          {busy ? <ActivityIndicator color="#fff" /> : (
            <Text style={styles.buttonText}>{mode === "login" ? "Sign in" : "Create account"}</Text>
          )}
        </Pressable>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#f6f4ec" },
  keyboardView: { flex: 1 },
  content: { flexGrow: 1, justifyContent: "center", padding: 28, maxWidth: 520, width: "100%", alignSelf: "center" },
  mark: { width: 58, height: 58, backgroundColor: "#e0b23d", alignItems: "center", justifyContent: "center", marginBottom: 24 },
  eyebrow: { color: "#527067", fontSize: 12, fontWeight: "800", textTransform: "uppercase", marginBottom: 6 },
  title: { color: "#18302a", fontFamily: "serif", fontSize: 34, lineHeight: 40, fontWeight: "700", marginBottom: 30 },
  segmented: { flexDirection: "row", borderWidth: 1, borderColor: "#9ea9a3", marginBottom: 24 },
  segment: { flex: 1, minHeight: 46, alignItems: "center", justifyContent: "center" },
  activeSegment: { backgroundColor: "#18302a" },
  segmentText: { color: "#38544c", fontWeight: "700" },
  activeSegmentText: { color: "#fff" },
  label: { color: "#38544c", fontWeight: "700", marginBottom: 8 },
  input: { height: 52, borderWidth: 1, borderColor: "#9ea9a3", backgroundColor: "#fff", paddingHorizontal: 14, fontSize: 17, color: "#18302a", marginBottom: 18 },
  hint: { color: "#61716c", marginTop: -10, marginBottom: 12 },
  error: { color: "#9c331f", marginBottom: 10 },
  diagnostic: { color: "#61716c", fontSize: 12, marginTop: 6, fontFamily: Platform.OS === "ios" ? "Menlo" : "monospace" },
  button: { height: 54, backgroundColor: "#176b55", alignItems: "center", justifyContent: "center", marginTop: 8 },
  buttonPressed: { opacity: 0.75 },
  buttonText: { color: "#fff", fontWeight: "800", fontSize: 16 },
});