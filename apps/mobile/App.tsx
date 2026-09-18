import { MaterialCommunityIcons } from "@expo/vector-icons";
import { BarcodeScanningResult, CameraView, useCameraPermissions } from "expo-camera";
import { StatusBar } from "expo-status-bar";
import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Alert,
  Pressable,
  SafeAreaView,
  Share,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import {
  ApiError,
  API_URL,
  AuthSession,
  checkApiHealth,
  configureAuth,
  deleteAccount,
  deleteMealItem,
  exportAccountData,
  confirmMealItem,
  DailySummary,
  fetchDailySummary,
  fetchFoodTrace,
  fetchMealItems,
  fetchNutritionState,
  fetchWeeklySummary,
  fetchRecommendations,
  fetchProfile,
  Food,
  MealItemDetail,
  NutritionState,
  onSessionRejectedByServer,
  ProductBatchTrace,
  ProductIdentifier,
  Recommendation,
  ResolvedProduct,
  resolveScannedIdentifier,
  ScanUnresolvedError,
  saveProfile,
  sendRecommendationFeedback,
  updateMealItem,
  WeeklySummary,
} from "./src/api";
import { AuthenticationScreen } from "./src/AuthenticationScreen";
import { clearAuthSession, loadAuthSession, saveAuthSession } from "./src/authSession";
import { MealItemEditor } from "./src/MealItemEditor";
import { NutritionStateView } from "./src/NutritionStateView";
import { ProduceCodeEntry } from "./src/ProduceCodeEntry";
import { normalizeScan, supportedBarcodeTypes } from "./src/scanner";
import { TasteProfileView } from "./src/TasteProfileView";
import { TasteStandardScreen } from "./src/TasteStandardScreen";
import { PhotographFoodFlow } from "./src/PhotographFoodFlow";
import { WeeklyNutritionView } from "./src/WeeklyNutritionView";

const today = new Date().toISOString().slice(0, 10);

export default function App() {
  const [session, setSession] = useState<AuthSession | null | undefined>(undefined);
  const [permission, requestPermission] = useCameraPermissions();
  const [mode, setMode] = useState<
    "dashboard" | "scanner" | "produce" | "confirm" | "profile" | "photo" | "taste-standard"
  >("dashboard");
  // Remembered so the reference screen returns to wherever it was opened from.
  const [tasteStandardReturn, setTasteStandardReturn] = useState<"dashboard" | "confirm" | "profile">("dashboard");
  const [food, setFood] = useState<Food | null>(null);
  const [scanResult, setScanResult] = useState<ResolvedProduct | null>(null);
  const [scanHint, setScanHint] = useState<string | null>(null);
  const [foodTrace, setFoodTrace] = useState<ProductBatchTrace[]>([]);
  const [mass, setMass] = useState("100");
  const [summary, setSummary] = useState<DailySummary | null>(null);
  const [mealItems, setMealItems] = useState<MealItemDetail[]>([]);
  const [nutritionState, setNutritionState] = useState<NutritionState | null>(null);
  const [feedbackByFood, setFeedbackByFood] = useState<Record<string, "liked" | "disliked">>({});
  const [weeklySummary, setWeeklySummary] = useState<WeeklySummary | null>(null);
  const [dashboardView, setDashboardView] = useState<"daily" | "weekly">("daily");
  const [weekOf, setWeekOf] = useState(today);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [allergies, setAllergies] = useState("");
  const [dietaryRestrictions, setDietaryRestrictions] = useState("");
  const [tastePreferences, setTastePreferences] = useState("");
  const [consented, setConsented] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "reachable" | "unreachable">("checking");
  const [apiCategory, setApiCategory] = useState<string | null>(null);
  const [apiHttpStatus, setApiHttpStatus] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refreshSummary() {
    try {
      const [dailySummary, items] = await Promise.all([
        fetchDailySummary(today),
        fetchMealItems(today),
      ]);
      setSummary(dailySummary);
      setMealItems(items);
    } catch {
      setSummary(null);
      setMealItems([]);
    }
  }

  async function refreshRecommendations() {
    try {
      setRecommendation(await fetchRecommendations(today));
    } catch {
      setRecommendation(null);
    }
  }

  async function refreshNutritionState() {
    try {
      setNutritionState(await fetchNutritionState(today));
    } catch {
      setNutritionState(null);
    }
  }

  async function refreshWeekly(requestedWeek = weekOf) {
    try {
      const result = await fetchWeeklySummary(requestedWeek);
      setWeeklySummary(result);
      setWeekOf(result.week_start);
    } catch {
      setWeeklySummary(null);
    }
  }

  function moveWeek(days: number) {
    const next = new Date(`${weekOf}T12:00:00`);
    next.setDate(next.getDate() + days);
    void refreshWeekly(next.toISOString().slice(0, 10));
  }

  async function refreshApiStatus() {
    setApiStatus("checking");
    setApiHttpStatus(null);
    try {
      const health = await checkApiHealth();
      setApiStatus("reachable");
      setApiCategory(null);
      setApiHttpStatus(health.status);
    } catch (caught) {
      setApiStatus("unreachable");
      setApiCategory(caught instanceof ApiError ? caught.category : "unknown");
      setApiHttpStatus(caught instanceof ApiError ? (caught.status ?? null) : null);
    }
  }

  async function openProfile() {
    setError(null);
    try {
      const profile = await fetchProfile();
      setAllergies(profile.allergies.join(", "));
      setDietaryRestrictions(profile.dietary_restrictions.join(", "));
      setTastePreferences(profile.taste_preferences.join(", "));
      setConsented(true);
    } catch (caught) {
      if (!(caught instanceof ApiError && caught.status === 404)) {
        setError(caught instanceof Error ? caught.message : "Profile could not be loaded");
      }
    }
    setMode("profile");
  }

  useEffect(() => {
    void loadAuthSession().then((stored) => {
      configureAuth(stored);
      setSession(stored);
    });
  }, []);

  useEffect(() => {
    onSessionRejectedByServer(() => {
      void signOut();
      setError("Your session expired. Please sign in again.");
    });
    return () => onSessionRejectedByServer(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!session) return;
    configureAuth(session);
    void refreshSummary();
    void refreshWeekly();
    void refreshRecommendations();
    void refreshNutritionState();
    void refreshApiStatus();
  }, [session]);

  async function authenticated(authSession: AuthSession) {
    configureAuth(authSession);
    await saveAuthSession(authSession);
    setSession(authSession);
  }

  async function signOut() {
    await clearAuthSession();
    configureAuth(null);
    setSession(null);
    setMode("dashboard");
    setSummary(null);
    setRecommendation(null);
  }

  async function shareAccountExport() {
    setError(null);
    try {
      const data = await exportAccountData();
      await Share.share({ message: JSON.stringify(data, null, 2), title: "FoodTaste account data" });
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Account data could not be exported");
    }
  }

  function confirmAccountDeletion() {
    Alert.alert(
      "Delete FoodTaste account?",
      "This permanently removes your profile, meals, scans, images, and recommendations.",
      [
        { text: "Keep account", style: "cancel" },
        {
          text: "Delete account",
          style: "destructive",
          onPress: () => {
            void deleteAccount().then(signOut).catch((caught: unknown) => {
              setError(caught instanceof Error ? caught.message : "Account could not be deleted");
            });
          },
        },
      ],
    );
  }

  async function resolveIdentifier(identifier: ProductIdentifier) {
    if (busy) return;
    setBusy(true);
    setError(null);
    setScanHint(null);
    try {
      const resolved = await resolveScannedIdentifier(identifier);
      setFood(resolved.food);
      setScanResult(resolved);
      // A label that states its own net weight beats asking the user to guess.
      if (resolved.suggested_portion_g) setMass(String(Number(resolved.suggested_portion_g)));
      setFoodTrace([]);
      setMode("confirm");
      fetchFoodTrace(resolved.food.id).then(setFoodTrace).catch(() => setFoodTrace([]));
    } catch (caught) {
      if (caught instanceof ScanUnresolvedError) {
        // The scan failed to name a food but may still have carried a weight.
        setError(caught.unresolved.detail);
        setScanHint(caught.unresolved.hint);
      } else {
        setError(caught instanceof Error ? caught.message : "Product could not be resolved");
      }
    } finally {
      setBusy(false);
    }
  }

  async function handleScan(result: BarcodeScanningResult) {
    if (busy) return;
    try {
      await resolveIdentifier(normalizeScan(result.type, result.data));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Product could not be resolved");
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
      await refreshWeekly();
      await refreshRecommendations();
      await refreshNutritionState();
      setMode("dashboard");
      setFood(null);
      setScanResult(null);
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
      const normalizeTerms = (value: string) => value
        .split(",")
        .map((term) => term.trim().toLowerCase().replaceAll(/[-\s]+/g, "_"))
        .filter(Boolean);
      await saveProfile(
        normalizeTerms(allergies),
        normalizeTerms(dietaryRestrictions),
        normalizeTerms(tastePreferences),
      );
      const persisted = await fetchProfile();
      setAllergies(persisted.allergies.join(", "));
      setDietaryRestrictions(persisted.dietary_restrictions.join(", "));
      setTastePreferences(persisted.taste_preferences.join(", "));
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
    await refreshWeekly();
    await refreshRecommendations();
    await refreshNutritionState();
    setMode("dashboard");
  }

  async function correctMealItem(id: string, massG: number) {
    await updateMealItem(id, massG);
    await Promise.all([
      refreshSummary(),
      refreshWeekly(),
      refreshRecommendations(),
      refreshNutritionState(),
    ]);
  }

  async function removeMealItem(id: string) {
    await deleteMealItem(id);
    await Promise.all([
      refreshSummary(),
      refreshWeekly(),
      refreshRecommendations(),
      refreshNutritionState(),
    ]);
  }

  async function submitRecommendationFeedback(foodId: string, eventType: "liked" | "disliked") {
    if (!recommendation) return;
    await sendRecommendationFeedback(recommendation.id, foodId, eventType);
    setFeedbackByFood((current) => ({ ...current, [foodId]: eventType }));
  }

  if (session === undefined) {
    return <SafeAreaView style={styles.screen}><ActivityIndicator /></SafeAreaView>;
  }

  if (session === null) {
    return <AuthenticationScreen onAuthenticated={authenticated} />;
  }

  if (mode === "photo") {
    return <PhotographFoodFlow date={today} onCancel={() => setMode("dashboard")} onAdded={photoAdded} />;
  }

  function openTasteStandard(from: "dashboard" | "confirm" | "profile") {
    setTasteStandardReturn(from);
    setMode("taste-standard");
  }

  if (mode === "taste-standard") {
    return <TasteStandardScreen onClose={() => setMode(tasteStandardReturn)} />;
  }

  if (mode === "produce") {
    return (
      <ProduceCodeEntry
        busy={busy}
        error={error ? [error, scanHint].filter(Boolean).join(" ") : null}
        onCancel={() => { setError(null); setScanHint(null); setMode("dashboard"); }}
        onSubmit={(identifier) => { void resolveIdentifier(identifier); }}
      />
    );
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
          {scanHint ? <Text style={styles.cameraHint}>{scanHint}</Text> : null}
          <Pressable
            style={styles.produceSwitch}
            onPress={() => { setError(null); setScanHint(null); setMode("produce"); }}
          >
            <MaterialCommunityIcons name="numeric" size={20} color="#fff" />
            <Text style={styles.produceSwitchText}>No barcode? Enter produce code</Text>
          </Pressable>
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
          {scanResult?.context.notes.length ? (
            <View style={styles.scanNotes}>
              {scanResult.context.organic ? (
                <View style={styles.organicRow}>
                  <MaterialCommunityIcons name="leaf" size={16} color="#176b55" />
                  <Text style={styles.organicLabel}>Certified organic</Text>
                </View>
              ) : null}
              {scanResult.context.notes.map((note) => (
                <Text key={note} style={styles.scanNote}>{note}</Text>
              ))}
            </View>
          ) : null}
          {foodTrace.length ? (
            <View style={styles.traceSection}>
              <Text style={styles.sectionTitle}>Product journey</Text>
              {foodTrace.map((batch) => (
                <View key={batch.batch_id} style={styles.traceBatch}>
                  <Text style={styles.traceLot}>Lot {batch.lot_code}</Text>
                  <Text style={styles.mutedLeft}>Source: {batch.source}</Text>
                  {batch.best_before ? <Text style={styles.mutedLeft}>Best before: {batch.best_before}</Text> : null}
                  {batch.events.map((event) => (
                    <View key={`${event.event_time}-${event.event_type}`} style={styles.traceEvent}>
                      <MaterialCommunityIcons name="map-marker-path" size={19} color="#176b55" />
                      <View style={styles.traceCopy}>
                        <Text style={styles.traceEventName}>{event.event_type.replaceAll("_", " ")}</Text>
                        <Text style={styles.mutedLeft}>{event.location ?? "Location unavailable"} · {new Date(event.event_time).toLocaleString()}</Text>
                      </View>
                    </View>
                  ))}
                </View>
              ))}
            </View>
          ) : null}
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
          <TasteProfileView foodId={food.id} onExplain={() => openTasteStandard("confirm")} />
          <Text style={styles.inputLabel}>Amount consumed (g)</Text>
          {scanResult?.suggested_portion_label ? (
            <Text style={styles.portionHint}>
              {scanResult.context.weight_confirmed
                ? `Net weight read from the label: ${scanResult.suggested_portion_g} g.`
                : `Prefilled with ${scanResult.suggested_portion_label} (${scanResult.suggested_portion_g} g). Adjust if yours differs.`}
            </Text>
          ) : null}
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
              <Text style={styles.diagnosticText}>API base URL: {API_URL || "not configured"}</Text>
              <Text style={styles.diagnosticText}>Health: {apiStatus}</Text>
              <Text style={styles.diagnosticText}>HTTP status: {apiHttpStatus ?? "not available"}</Text>
              <Text style={styles.diagnosticText}>Failure category: {apiCategory ?? "none"}</Text>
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
          <Text style={styles.inputLabel}>Dietary requirements</Text>
          <TextInput
            style={styles.input}
            value={dietaryRestrictions}
            onChangeText={setDietaryRestrictions}
            placeholder="vegan, gluten_free"
          />
          <Text style={styles.inputLabel}>Taste and texture preferences</Text>
          <TextInput
            style={styles.input}
            value={tastePreferences}
            onChangeText={setTastePreferences}
            placeholder="sweet, savory, crisp"
          />
          <Pressable style={styles.consentRow} onPress={() => setConsented((value) => !value)} accessibilityRole="checkbox" accessibilityState={{ checked: consented }}>
            <MaterialCommunityIcons name={consented ? "checkbox-marked" : "checkbox-blank-outline"} size={26} color="#176b55" />
            <Text style={styles.consentText}>Store this information to personalize nutrition results.</Text>
          </Pressable>
          {error ? <Text style={styles.errorText}>{error}</Text> : null}
          <Pressable style={styles.primaryButton} onPress={submitProfile} disabled={busy}>
            {busy ? <ActivityIndicator color="#fff" /> : <Text style={styles.primaryButtonText}>Save profile</Text>}
          </Pressable>
          <Pressable style={styles.signOutButton} onPress={signOut}>
            <MaterialCommunityIcons name="logout" size={20} color="#8a391f" />
            <Text style={styles.signOutText}>Sign out</Text>
          </Pressable>
          <Pressable style={styles.accountAction} onPress={() => openTasteStandard("profile")}>
            <MaterialCommunityIcons name="book-open-variant" size={20} color="#176b55" />
            <Text style={styles.accountActionText}>Taste standard reference</Text>
          </Pressable>
          <Pressable style={styles.accountAction} onPress={shareAccountExport}>
            <MaterialCommunityIcons name="export-variant" size={20} color="#176b55" />
            <Text style={styles.accountActionText}>Export account data</Text>
          </Pressable>
          <Pressable style={styles.accountAction} onPress={confirmAccountDeletion}>
            <MaterialCommunityIcons name="delete-outline" size={20} color="#8a391f" />
            <Text style={styles.deleteAccountText}>Delete account</Text>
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
        <View style={styles.dashboardTabs}>
          <Pressable
            style={[styles.dashboardTab, dashboardView === "daily" && styles.activeDashboardTab]}
            onPress={() => setDashboardView("daily")}
          >
            <Text style={[styles.dashboardTabText, dashboardView === "daily" && styles.activeDashboardTabText]}>Today</Text>
          </Pressable>
          <Pressable
            style={[styles.dashboardTab, dashboardView === "weekly" && styles.activeDashboardTab]}
            onPress={() => setDashboardView("weekly")}
          >
            <Text style={[styles.dashboardTabText, dashboardView === "weekly" && styles.activeDashboardTabText]}>Week</Text>
          </Pressable>
        </View>
        {dashboardView === "daily" ? <>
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
        <Text style={styles.sectionTitle}>Recorded foods</Text>
        <MealItemEditor items={mealItems} onUpdate={correctMealItem} onDelete={removeMealItem} />
        <Text style={styles.sectionTitle}>Target status</Text>
        <NutritionStateView state={nutritionState} />
        <Text style={styles.sectionTitle}>Suggested next foods</Text>
        <View style={styles.recommendations}>
          {recommendation?.items.length ? recommendation.items.slice(0, 3).map((item) => (
            <View style={styles.recommendationRow} key={item.food_id}>
              <MaterialCommunityIcons name="sprout-outline" size={22} color="#176b55" />
              <View style={styles.recommendationCopy}>
                <Text style={styles.recommendationName}>{item.name}</Text>
                <Text style={styles.mutedLeft}>{item.reasons[0]?.message}</Text>
              </View>
              <View style={styles.feedbackActions}>
                <Pressable onPress={() => submitRecommendationFeedback(item.food_id, "liked")} accessibilityLabel={`Like ${item.name}`}>
                  <MaterialCommunityIcons
                    name={feedbackByFood[item.food_id] === "liked" ? "thumb-up" : "thumb-up-outline"}
                    size={20}
                    color="#176b55"
                  />
                </Pressable>
                <Pressable onPress={() => submitRecommendationFeedback(item.food_id, "disliked")} accessibilityLabel={`Dislike ${item.name}`}>
                  <MaterialCommunityIcons
                    name={feedbackByFood[item.food_id] === "disliked" ? "thumb-down" : "thumb-down-outline"}
                    size={20}
                    color="#8a391f"
                  />
                </Pressable>
              </View>
            </View>
          )) : !consented ? (
            <Pressable style={styles.profilePrompt} onPress={() => setMode("profile")}>
              <Text style={styles.profilePromptText}>Set up profile for safety-filtered suggestions</Text>
              <MaterialCommunityIcons name="arrow-right" size={20} color="#176b55" />
            </Pressable>
          ) : (
            <Pressable style={styles.profilePrompt} onPress={() => void refreshRecommendations()}>
              <Text style={styles.profilePromptText}>No eligible foods found. Review profile or retry.</Text>
              <MaterialCommunityIcons name="refresh" size={20} color="#176b55" />
            </Pressable>
          )}
        </View>
        </> : <WeeklyNutritionView summary={weeklySummary} onMoveWeek={moveWeek} />}
      </ScrollView>
      <View style={styles.actionBar}>
        <Pressable style={styles.actionButton} onPress={() => { setError(null); setScanHint(null); setMode("scanner"); }}>
          <MaterialCommunityIcons name="barcode-scan" size={23} color="#fff" />
          <Text style={styles.actionButtonText}>Scan</Text>
        </Pressable>
        <Pressable style={styles.produceButton} onPress={() => { setError(null); setScanHint(null); setMode("produce"); }}>
          <MaterialCommunityIcons name="numeric" size={23} color="#18302a" />
          <Text style={styles.photoButtonText}>Produce</Text>
        </Pressable>
        <Pressable style={styles.photoButton} onPress={() => { setError(null); setMode("photo"); }}>
          <MaterialCommunityIcons name="camera-outline" size={23} color="#18302a" />
          <Text style={styles.photoButtonText}>Photo</Text>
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
  cameraHint: { color: "#f6f4ec", backgroundColor: "rgba(0,0,0,0.65)", padding: 10, fontSize: 13, textAlign: "center" },
  produceSwitch: { flexDirection: "row", gap: 8, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(0,0,0,0.65)", borderWidth: 1, borderColor: "#e0b23d", paddingVertical: 12, paddingHorizontal: 18, alignSelf: "stretch" },
  produceSwitchText: { color: "#fff", fontWeight: "700", fontSize: 14 },
  produceButton: { flex: 1, height: 56, backgroundColor: "#f0e2b8", flexDirection: "row", gap: 6, alignItems: "center", justifyContent: "center" },
  scanNotes: { marginTop: 14, backgroundColor: "#f1efe4", borderLeftWidth: 3, borderLeftColor: "#e0b23d", padding: 12, gap: 6 },
  scanNote: { color: "#4a5b55", fontSize: 13, lineHeight: 18 },
  organicRow: { flexDirection: "row", gap: 6, alignItems: "center" },
  organicLabel: { color: "#176b55", fontWeight: "800", fontSize: 13 },
  portionHint: { color: "#61716c", fontSize: 13, lineHeight: 18, marginBottom: 8, marginTop: -2 },
  foodName: { fontFamily: "serif", color: "#18302a", fontSize: 32, lineHeight: 38, fontWeight: "700" },
  source: { color: "#61716c", marginTop: 8 },
  traceSection: { marginTop: 22, borderTopWidth: 1, borderTopColor: "#c9cec7" },
  traceBatch: { paddingVertical: 14, borderBottomWidth: 1, borderBottomColor: "#daddd7" },
  traceLot: { color: "#18302a", fontWeight: "800", marginBottom: 4 },
  traceEvent: { flexDirection: "row", gap: 10, alignItems: "flex-start", paddingTop: 12 },
  traceCopy: { flex: 1 },
  traceEventName: { color: "#18302a", fontWeight: "700", textTransform: "capitalize" },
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
  feedbackActions: { flexDirection: "row", gap: 14, paddingTop: 2 },
  mutedLeft: { color: "#61716c", lineHeight: 19 },
  profilePrompt: { minHeight: 58, flexDirection: "row", alignItems: "center", justifyContent: "space-between", borderBottomWidth: 1, borderBottomColor: "#daddd7" },
  profilePromptText: { color: "#176b55", fontWeight: "700", flex: 1 },
  diagnostics: { marginTop: 22, padding: 14, backgroundColor: "#e8ece8", borderLeftWidth: 3, borderLeftColor: "#527067" },
  diagnosticHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", marginBottom: 6 },
  diagnosticTitle: { color: "#18302a", fontWeight: "800" },
  diagnosticText: { color: "#52635d", fontSize: 12, lineHeight: 18 },
  dashboardTabs: { flexDirection: "row", borderWidth: 1, borderColor: "#9ea9a3", marginBottom: 22 },
  dashboardTab: { flex: 1, minHeight: 44, alignItems: "center", justifyContent: "center" },
  activeDashboardTab: { backgroundColor: "#18302a" },
  dashboardTabText: { color: "#38544c", fontWeight: "700" },
  activeDashboardTabText: { color: "#fff" },
  signOutButton: { minHeight: 48, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8, marginTop: 18 },
  signOutText: { color: "#8a391f", fontWeight: "800" },
  accountAction: { minHeight: 48, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8 },
  accountActionText: { color: "#176b55", fontWeight: "800" },
  deleteAccountText: { color: "#8a391f", fontWeight: "800" },
});