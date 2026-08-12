import { MaterialCommunityIcons } from "@expo/vector-icons";
import { BarcodeScanningResult, CameraView, useCameraPermissions } from "expo-camera";
import { StatusBar } from "expo-status-bar";
import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import {
  ApiError,
  API_URL,
  checkApiHealth,
  confirmMealItem,
  DailySummary,
  fetchDailySummary,
  fetchRecommendations,
  fetchProfile,
  Food,
  Recommendation,
  resolveFood,
  saveProfile,
} from "./src/api";
import { normalizeScan, supportedBarcodeTypes } from "./src/scanner";
import { PhotographFoodFlow } from "./src/PhotographFoodFlow";

const today = new Date().toISOString().slice(0, 10);

export default function App() {
  const [permission, requestPermission] = useCameraPermissions();
  const [mode, setMode] = useState<"dashboard" | "scanner" | "confirm" | "profile" | "photo">("dashboard");
  const [food, setFood] = useState<Food | null>(null);
  const [mass, setMass] = useState("100");
  const [summary, setSummary] = useState<DailySummary | null>(null);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [allergies, setAllergies] = useState("");
  const [consented, setConsented] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "reachable" | "unreachable">("checking");
  const [apiCategory, setApiCategory] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refreshSummary() {
    try {
      setSummary(await fetchDailySummary(today));
    } catch {
      setSummary(null);
    }
  }

  async function refreshRecommendations() {
    try {
      setRecommendation(await fetchRecommendations(today));
    } catch {
      setRecommendation(null);
    }
  }

  async function refreshApiStatus() {
    setApiStatus("checking");
    try {
      await checkApiHealth();
      setApiStatus("reachable");
      setApiCategory(null);
    } catch (caught) {
      setApiStatus("unreachable");
      setApiCategory(caught instanceof ApiError ? caught.category : "unknown");
    }
  }

  async function openProfile() {
    setError(null);
    try {
      const profile = await fetchProfile();
      setAllergies(profile.allergies.join(", "));
      setConsented(true);
    } catch (caught) {
      if (!(caught instanceof ApiError && caught.status === 404)) {
        setError(caught instanceof Error ? caught.message : "Profile could not be loaded");
      }
    }
    setMode("profile");
  }

  useEffect(() => {
    void refreshSummary();
    void refreshRecommendations();
    void refreshApiStatus();
  }, []);

  async function handleScan(result: BarcodeScanningResult) {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const resolved = await resolveFood(normalizeScan(result.type, result.data));
      setFood(resolved);
      setMode("confirm");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Product could not be resolved");
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    const parsedMass = Number(mass);
    if (!food || !Number.isFinite(parsedMass) || parsedMass <= 0) {
      setError("Enter a valid consumed amount");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await confirmMealItem(food.id, parsedMass, today);
      await refreshSummary();
      await refreshRecommendations();
      setMode("dashboard");
      setFood(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Meal item could not be saved");
    } finally {
      setBusy(false);
    }
  }

  async function submitProfile() {
    if (!consented) {
      setError("Consent is required to store this nutrition profile");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const normalized = allergies.split(",").map((value) => value.trim().toLowerCase()).filter(Boolean);
      await saveProfile(normalized);
      const persisted = await fetchProfile();
      setAllergies(persisted.allergies.join(", "));
      await refreshRecommendations();
      setMode("dashboard");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Profile could not be saved");
    } finally {
      setBusy(false);
    }
  }

  async function photoAdded() {
    await refreshSummary();
    await refreshRecommendations();
    setMode("dashboard");
  }

  if (mode === "photo") {
    return <PhotographFoodFlow date={today} onCancel={() => setMode("dashboard")} onAdded={photoAdded} />;
  }

  if (mode === "scanner") {
    if (!permission) return <SafeAreaView style={styles.screen}><ActivityIndicator /></SafeAreaView>;
    if (!permission.granted) {
      return (
        <SafeAreaView style={styles.permission}>
          <MaterialCommunityIcons name="barcode-scan" size={54} color="#176b55" />
          <Text style={styles.title}>Camera access</Text>
          <Text style={styles.muted}>Camera access is required to scan package identifiers.</Text>
          <Pressable style={styles.primaryButton} onPress={requestPermission}>
            <Text style={styles.primaryButtonText}>Allow camera</Text>
          </Pressable>
        </SafeAreaView>
      );
    }
    return (
      <View style={styles.cameraScreen}>
        <StatusBar style="light" />
        <CameraView
          style={StyleSheet.absoluteFill}
          barcodeScannerSettings={{ barcodeTypes: supportedBarcodeTypes }}
          onBarcodeScanned={busy ? undefined : handleScan}
        />
        <SafeAreaView style={styles.cameraOverlay}>
          <Pressable style={styles.iconButton} onPress={() => setMode("dashboard")} accessibilityLabel="Close scanner">
            <MaterialCommunityIcons name="close" size={26} color="#fff" />
          </Pressable>
          <View style={styles.scanFrame} />
          <Text style={styles.cameraLabel}>{busy ? "Resolving product..." : "Align the package barcode"}</Text>
          {error ? <Text style={styles.cameraError}>{error}</Text> : null}
        </SafeAreaView>
      </View>
    );
  }

  if (mode === "confirm" && food) {
    return (
      <SafeAreaView style={styles.screen}>
        <ScrollView contentContainerStyle={styles.content}>
          <View style={styles.topBar}>
            <Pressable style={styles.lightIconButton} onPress={() => setMode("scanner")} accessibilityLabel="Back to scanner">
              <MaterialCommunityIcons name="arrow-left" size={24} color="#18302a" />
            </Pressable>
            <Text style={styles.topBarTitle}>Confirm food</Text>
          </View>
          <Text style={styles.eyebrow}>{food.brand ?? "Unbranded"}</Text>
          <Text style={styles.foodName}>{food.name}</Text>
          <Text style={styles.source}>Source: {food.source} · {food.source_version}</Text>
          {food.allergens.length ? (
            <View style={styles.warning}>
              <MaterialCommunityIcons name="alert-circle-outline" size={22} color="#8a391f" />
              <Text style={styles.warningText}>Contains: {food.allergens.join(", ")}</Text>
            </View>
          ) : null}
          <Text style={styles.sectionTitle}>Nutrition per 100 g</Text>
          <View style={styles.nutrientList}>
            {food.nutrients.map((nutrient) => (
              <View style={styles.nutrientRow} key={nutrient.code}>
                <Text style={styles.nutrientName}>{nutrient.code.replaceAll("_", " ")}</Text>
                <Text style={styles.nutrientValue}>{nutrient.amount ?? "Unknown"} {nutrient.amount ? nutrient.unit : ""}</Text>
              </View>
            ))}
          </View>
          <Text style={styles.inputLabel}>Amount consumed (g)</Text>
          <TextInput style={styles.input} value={mass} onChangeText={setMass} keyboardType="decimal-pad" />
          {error ? <Text style={styles.errorText}>{error}</Text> : null}
          {__DEV__ ? (
            <View style={styles.diagnostics}>
              <View style={styles.diagnosticHeader}>
                <Text style={styles.diagnosticTitle}>Development connection</Text>
                <Pressable onPress={refreshApiStatus} accessibilityLabel="Retry API health check">
                  <MaterialCommunityIcons name="refresh" size={21} color="#176b55" />
                </Pressable>
              </View>
              <Text style={styles.diagnosticText}>API: {API_URL}</Text>
              <Text style={styles.diagnosticText}>Status: {apiStatus}{apiCategory ? ` (${apiCategory})` : ""}</Text>
            </View>
          ) : null}
          <Pressable style={styles.primaryButton} onPress={confirm} disabled={busy}>
            {busy ? <ActivityIndicator color="#fff" /> : <Text style={styles.primaryButtonText}>Add to today</Text>}
          </Pressable>
        </ScrollView>
      </SafeAreaView>
    );
  }

  if (mode === "profile") {
    return (
      <SafeAreaView style={styles.screen}>
        <ScrollView contentContainerStyle={styles.content}>
          <View style={styles.topBar}>
            <Pressable style={styles.lightIconButton} onPress={() => setMode("dashboard")} accessibilityLabel="Back to dashboard">
              <MaterialCommunityIcons name="arrow-left" size={24} color="#18302a" />
            </Pressable>
            <Text style={styles.topBarTitle}>Nutrition profile</Text>
          </View>
          <Text style={styles.eyebrow}>Safety constraints</Text>
          <Text style={styles.foodName}>Foods that must be excluded</Text>
          <Text style={styles.inputLabel}>Allergies, separated by commas</Text>
          <TextInput style={styles.input} value={allergies} onChangeText={setAllergies} placeholder="gluten, peanut" />
          <Pressable style={styles.consentRow} onPress={() => setConsented((value) => !value)} accessibilityRole="checkbox" accessibilityState={{ checked: consented }}>
            <MaterialCommunityIcons name={consented ? "checkbox-marked" : "checkbox-blank-outline"} size={26} color="#176b55" />
            <Text style={styles.consentText}>Store this information to personalize nutrition results.</Text>
          </Pressable>
          {error ? <Text style={styles.errorText}>{error}</Text> : null}
          <Pressable style={styles.primaryButton} onPress={submitProfile} disabled={busy}>
            {busy ? <ActivityIndicator color="#fff" /> : <Text style={styles.primaryButtonText}>Save profile</Text>}
          </Pressable>
        </ScrollView>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.screen}>
      <StatusBar style="dark" />
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.header}>
          <View>
            <Text style={styles.eyebrow}>{today}</Text>
            <Text style={styles.title}>Today’s nutrition</Text>
          </View>
          <Pressable style={styles.brandMark} onPress={openProfile} accessibilityLabel="Edit nutrition profile">
            <MaterialCommunityIcons name="account-outline" size={24} color="#18302a" />
          </Pressable>
        </View>
        <View style={styles.summaryBand}>
          <Text style={styles.summaryLabel}>Recorded nutrients</Text>
          <Text style={styles.summaryNumber}>{summary?.totals.length ?? 0}</Text>
          <Text style={styles.muted}>Calculated by {summary?.calculation_version ?? "nutrition-v1"}</Text>
        </View>
        <Text style={styles.sectionTitle}>Daily totals</Text>
        <View style={styles.nutrientList}>
          {summary?.totals.length ? summary.totals.map((item) => (
            <View style={styles.nutrientRow} key={item.code}>
              <Text style={styles.nutrientName}>{item.code.replaceAll("_", " ")}</Text>
              <Text style={styles.nutrientValue}>{item.amount ?? "Unknown"} {item.amount ? item.unit : ""}</Text>
            </View>
          )) : <Text style={styles.empty}>No confirmed foods yet today.</Text>}
        </View>
        <Text style={styles.sectionTitle}>Suggested next foods</Text>
        <View style={styles.recommendations}>
          {recommendation?.items.length ? recommendation.items.slice(0, 3).map((item) => (
            <View style={styles.recommendationRow} key={item.food_id}>
              <MaterialCommunityIcons name="sprout-outline" size={22} color="#176b55" />
              <View style={styles.recommendationCopy}>
                <Text style={styles.recommendationName}>{item.name}</Text>
                <Text style={styles.mutedLeft}>{item.reasons[0]?.message}</Text>
              </View>
            </View>
          )) : (
            <Pressable style={styles.profilePrompt} onPress={() => setMode("profile")}>
              <Text style={styles.profilePromptText}>Set up profile for safety-filtered suggestions</Text>
              <MaterialCommunityIcons name="arrow-right" size={20} color="#176b55" />
            </Pressable>
          )}
        </View>
      </ScrollView>
      <View style={styles.actionBar}>
        <Pressable style={styles.actionButton} onPress={() => { setError(null); setMode("scanner"); }}>
          <MaterialCommunityIcons name="barcode-scan" size={23} color="#fff" />
          <Text style={styles.actionButtonText}>Scan barcode</Text>
        </Pressable>
        <Pressable style={styles.photoButton} onPress={() => { setError(null); setMode("photo"); }}>
          <MaterialCommunityIcons name="camera-outline" size={23} color="#18302a" />
          <Text style={styles.photoButtonText}>Photograph food</Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#f6f4ec" },
  content: { padding: 22, paddingBottom: 110 },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 28 },
  title: { fontFamily: "serif", fontSize: 30, lineHeight: 36, color: "#18302a", fontWeight: "700" },
  topBar: { flexDirection: "row", alignItems: "center", gap: 12, marginBottom: 32 },
  topBarTitle: { fontSize: 18, fontWeight: "700", color: "#18302a" },
  eyebrow: { fontSize: 12, textTransform: "uppercase", color: "#527067", fontWeight: "700", marginBottom: 6 },
  brandMark: { width: 42, height: 42, backgroundColor: "#e0b23d", alignItems: "center", justifyContent: "center" },
  brandText: { fontWeight: "900", color: "#18302a" },
  summaryBand: { backgroundColor: "#dbe8df", padding: 22, borderLeftWidth: 5, borderLeftColor: "#176b55", marginBottom: 28 },
  summaryLabel: { color: "#38544c", fontWeight: "600" },
  summaryNumber: { fontFamily: "serif", fontSize: 52, color: "#18302a", fontWeight: "700" },
  muted: { color: "#61716c", lineHeight: 20, textAlign: "center" },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: "#18302a", marginTop: 24, marginBottom: 12 },
  nutrientList: { borderTopWidth: 1, borderTopColor: "#c9cec7" },
  nutrientRow: { flexDirection: "row", justifyContent: "space-between", paddingVertical: 15, borderBottomWidth: 1, borderBottomColor: "#daddd7" },
  nutrientName: { color: "#38544c", textTransform: "capitalize" },
  nutrientValue: { color: "#18302a", fontWeight: "700" },
  empty: { color: "#61716c", paddingVertical: 24 },
  actionBar: { position: "absolute", left: 16, right: 16, bottom: 18, flexDirection: "row", gap: 10 },
  actionButton: { flex: 1, height: 56, backgroundColor: "#176b55", flexDirection: "row", gap: 8, alignItems: "center", justifyContent: "center" },
  actionButtonText: { color: "#fff", fontWeight: "800", fontSize: 14 },
  photoButton: { flex: 1, height: 56, backgroundColor: "#e0b23d", flexDirection: "row", gap: 8, alignItems: "center", justifyContent: "center" },
  photoButtonText: { color: "#18302a", fontWeight: "800", fontSize: 14 },
  primaryButton: { height: 54, backgroundColor: "#176b55", alignItems: "center", justifyContent: "center", paddingHorizontal: 24, marginTop: 20 },
  primaryButtonText: { color: "#fff", fontWeight: "800", fontSize: 16 },
  permission: { flex: 1, backgroundColor: "#f6f4ec", alignItems: "center", justifyContent: "center", padding: 32, gap: 14 },
  cameraScreen: { flex: 1, backgroundColor: "#111" },
  cameraOverlay: { flex: 1, padding: 22, justifyContent: "space-between", alignItems: "center" },
  iconButton: { width: 46, height: 46, alignSelf: "flex-end", backgroundColor: "rgba(0,0,0,0.55)", alignItems: "center", justifyContent: "center" },
  lightIconButton: { width: 42, height: 42, borderWidth: 1, borderColor: "#c9cec7", alignItems: "center", justifyContent: "center" },
  scanFrame: { width: "88%", aspectRatio: 1.6, borderWidth: 3, borderColor: "#e0b23d" },
  cameraLabel: { color: "#fff", backgroundColor: "rgba(0,0,0,0.65)", paddingVertical: 12, paddingHorizontal: 18, fontWeight: "700" },
  cameraError: { color: "#fff", backgroundColor: "#8a391f", padding: 10 },
  foodName: { fontFamily: "serif", color: "#18302a", fontSize: 32, lineHeight: 38, fontWeight: "700" },
  source: { color: "#61716c", marginTop: 8 },
  warning: { flexDirection: "row", alignItems: "center", gap: 10, backgroundColor: "#f4dfd4", borderLeftWidth: 4, borderLeftColor: "#b44d2d", padding: 14, marginTop: 22 },
  warningText: { color: "#6f301d", fontWeight: "700", flex: 1 },
  inputLabel: { color: "#38544c", fontWeight: "700", marginTop: 26, marginBottom: 8 },
  input: { height: 52, borderWidth: 1, borderColor: "#9ea9a3", backgroundColor: "#fff", paddingHorizontal: 14, fontSize: 18, color: "#18302a" },
  errorText: { color: "#9c331f", marginTop: 10 },
  consentRow: { flexDirection: "row", alignItems: "center", gap: 12, marginTop: 24 },
  consentText: { color: "#38544c", lineHeight: 21, flex: 1 },
  recommendations: { borderTopWidth: 1, borderTopColor: "#c9cec7" },
  recommendationRow: { flexDirection: "row", gap: 12, alignItems: "flex-start", paddingVertical: 16, borderBottomWidth: 1, borderBottomColor: "#daddd7" },
  recommendationCopy: { flex: 1 },
  recommendationName: { color: "#18302a", fontWeight: "800", marginBottom: 4 },
  mutedLeft: { color: "#61716c", lineHeight: 19 },
  profilePrompt: { minHeight: 58, flexDirection: "row", alignItems: "center", justifyContent: "space-between", borderBottomWidth: 1, borderBottomColor: "#daddd7" },
  profilePromptText: { color: "#176b55", fontWeight: "700", flex: 1 },
  diagnostics: { marginTop: 22, padding: 14, backgroundColor: "#e8ece8", borderLeftWidth: 3, borderLeftColor: "#527067" },
  diagnosticHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 6 },
  diagnosticTitle: { color: "#18302a", fontWeight: "800" },
  diagnosticText: { color: "#52635d", fontSize: 12, lineHeight: 18 },
});