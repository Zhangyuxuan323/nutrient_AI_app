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

import { confirmMealItem, DailySummary, fetchDailySummary, Food, resolveFood } from "./src/api";
import { normalizeScan, supportedBarcodeTypes } from "./src/scanner";

const today = new Date().toISOString().slice(0, 10);

export default function App() {
  const [permission, requestPermission] = useCameraPermissions();
  const [mode, setMode] = useState<"dashboard" | "scanner" | "confirm">("dashboard");
  const [food, setFood] = useState<Food | null>(null);
  const [mass, setMass] = useState("100");
  const [summary, setSummary] = useState<DailySummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refreshSummary() {
    try {
      setSummary(await fetchDailySummary(today));
    } catch {
      setSummary(null);
    }
  }

  useEffect(() => {
    void refreshSummary();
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
      setMode("dashboard");
      setFood(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Meal item could not be saved");
    } finally {
      setBusy(false);
    }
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
          <Pressable style={styles.primaryButton} onPress={confirm} disabled={busy}>
            {busy ? <ActivityIndicator color="#fff" /> : <Text style={styles.primaryButtonText}>Add to today</Text>}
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
          <View style={styles.brandMark}><Text style={styles.brandText}>FT</Text></View>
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
      </ScrollView>
      <Pressable style={styles.scanButton} onPress={() => { setError(null); setMode("scanner"); }}>
        <MaterialCommunityIcons name="barcode-scan" size={24} color="#fff" />
        <Text style={styles.primaryButtonText}>Scan packaged food</Text>
      </Pressable>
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
  scanButton: { position: "absolute", left: 22, right: 22, bottom: 24, height: 56, backgroundColor: "#176b55", flexDirection: "row", gap: 10, alignItems: "center", justifyContent: "center" },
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
});