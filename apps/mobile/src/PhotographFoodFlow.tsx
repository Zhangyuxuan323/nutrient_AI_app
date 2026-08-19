import { MaterialCommunityIcons } from "@expo/vector-icons";
import { CameraView, useCameraPermissions } from "expo-camera";
import { useReducer, useRef, useState } from "react";
import { ActivityIndicator, Image, Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { cancelPhotoScan, confirmPhotoScan, fetchFood, previewFoodNutrition, searchFoods, uploadFoodPhoto, type Food } from "./api";
import { initialPhotoFlowState, photoFlowReducer } from "./photoFlow";

interface Props {
  date: string;
  onCancel: () => void;
  onAdded: () => void;
}

export function PhotographFoodFlow({ date, onCancel, onAdded }: Props) {
  const [permission, requestPermission] = useCameraPermissions();
  const camera = useRef<CameraView>(null);
  const [state, dispatch] = useReducer(photoFlowReducer, initialPhotoFlowState);
  const [mass, setMass] = useState("170");
  const [search, setSearch] = useState("");
  const [searchResults, setSearchResults] = useState<Food[]>([]);
  const cancelled = useRef(false);

  async function cancel() {
    if (state.phase === "saving") return;
    cancelled.current = true;
    if (state.scan?.status === "awaiting_confirmation") {
      try { await cancelPhotoScan(state.scan.id); } catch { /* Closing remains available offline. */ }
    }
    onCancel();
  }

  async function retake() {
    if (state.scan?.status === "awaiting_confirmation") {
      try { await cancelPhotoScan(state.scan.id); } catch { /* The local flow can still reset offline. */ }
    }
    dispatch({ type: "RETAKE" });
  }

  async function capture() {
    const picture = await camera.current?.takePictureAsync({ quality: 0.7 });
    if (picture?.uri) dispatch({ type: "CAPTURED", uri: picture.uri });
  }

  async function recognize() {
    if (!state.photoUri) return;
    dispatch({ type: "UPLOAD" });
    try {
      const scan = await uploadFoodPhoto(state.photoUri);
      if (cancelled.current) {
        try { await cancelPhotoScan(scan.id); } catch { /* The upload timeout still bounds this request. */ }
        return;
      }
      dispatch({ type: "CANDIDATES", scan });
    } catch (error) {
      dispatch({ type: "FAIL", message: error instanceof Error ? error.message : "We could not check this photo." });
    }
  }

  async function choose(foodId: string) {
    try {
      dispatch({ type: "SELECT", food: await fetchFood(foodId) });
    } catch (error) {
      dispatch({ type: "FAIL", message: error instanceof Error ? error.message : "Food details could not be loaded." });
    }
  }

  async function runSearch() {
    if (!search.trim()) return;
    try {
      setSearchResults(await searchFoods(search.trim()));
    } catch (error) {
      dispatch({ type: "FAIL", message: error instanceof Error ? error.message : "Food search failed." });
    }
  }

  async function preview() {
    const grams = Number(mass);
    if (!state.selectedFood || !Number.isFinite(grams) || grams <= 0) {
      dispatch({ type: "FAIL", message: "Enter a valid amount in grams." });
      return;
    }
    try {
      dispatch({ type: "PREVIEW", preview: await previewFoodNutrition(state.selectedFood.id, grams) });
    } catch (error) {
      dispatch({ type: "FAIL", message: error instanceof Error ? error.message : "Nutrition preview failed." });
    }
  }

  async function addMeal() {
    if (!state.scan || !state.selectedFood) return;
    dispatch({ type: "SAVING" });
    try {
      await confirmPhotoScan(state.scan.id, state.selectedFood.id, Number(mass), date);
      onAdded();
    } catch (error) {
      dispatch({ type: "FAIL", message: error instanceof Error ? error.message : "This food could not be added." });
    }
  }

  if (state.phase === "camera") {
    if (!permission) return <SafeAreaView style={styles.center}><ActivityIndicator /></SafeAreaView>;
    if (!permission.granted) return (
      <SafeAreaView style={styles.center}>
        <MaterialCommunityIcons name="camera-outline" size={54} color="#176b55" />
        <Text style={styles.title}>Camera access</Text>
        <Text style={styles.muted}>Camera access is needed to photograph food.</Text>
        <Pressable style={styles.primary} onPress={requestPermission}><Text style={styles.primaryText}>Allow camera</Text></Pressable>
        <Pressable style={styles.textButton} onPress={cancel}><Text style={styles.textButtonLabel}>Cancel</Text></Pressable>
      </SafeAreaView>
    );
    return (
      <View style={styles.cameraScreen}>
        <CameraView ref={camera} style={StyleSheet.absoluteFill} facing="back" />
        <SafeAreaView style={styles.cameraControls}>
          <Pressable style={styles.close} onPress={cancel} accessibilityLabel="Cancel photo"><MaterialCommunityIcons name="close" size={26} color="#fff" /></Pressable>
          <Text style={styles.cameraLabel}>Photograph the food clearly</Text>
          <Pressable style={styles.shutter} onPress={capture} accessibilityLabel="Take photo"><View style={styles.shutterInner} /></Pressable>
        </SafeAreaView>
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.topBar}>
          <Pressable style={[styles.iconButton, state.phase === "saving" && styles.disabled]} onPress={cancel} disabled={state.phase === "saving"}><MaterialCommunityIcons name="close" size={24} color="#18302a" /></Pressable>
          <Text style={styles.topBarTitle}>Photograph food</Text>
        </View>
        {state.photoUri ? <Image source={{ uri: state.photoUri }} style={styles.previewImage} /> : null}

        {state.phase === "captured" ? <>
          <Text style={styles.title}>Use this photo?</Text>
          <Text style={styles.mutedLeft}>We’ll suggest possible foods. You will confirm the identity and amount.</Text>
          <Pressable style={styles.primary} onPress={recognize}><Text style={styles.primaryText}>Identify food</Text></Pressable>
          <Pressable style={styles.secondary} onPress={retake}><Text style={styles.secondaryText}>Retake</Text></Pressable>
        </> : null}

        {state.phase === "uploading" ? <View style={styles.loading}><ActivityIndicator color="#176b55" /><Text style={styles.mutedLeft}>Checking the photo…</Text></View> : null}

        {state.phase === "candidates" && state.scan ? <>
          <Text style={styles.title}>Choose the correct food</Text>
          <Text style={styles.mutedLeft}>These are development suggestions. Select another food if needed.</Text>
          {state.scan.food_candidates.length === 0 ? (
            <Text style={styles.warning}>{state.scan.warnings[0] ?? "No matching food was recognized. Search below instead."}</Text>
          ) : null}
          {state.scan.food_candidates.map((candidate) => (
            <Pressable key={candidate.label} style={styles.candidate} disabled={!candidate.food_id} onPress={() => candidate.food_id && choose(candidate.food_id)}>
              <View><Text style={styles.candidateName}>{candidate.label}</Text><Text style={styles.confidence}>{Math.round(Number(candidate.confidence) * 100)}% match</Text></View>
              <MaterialCommunityIcons name="chevron-right" size={23} color="#176b55" />
            </Pressable>
          ))}
          <Text style={styles.inputLabel}>Can’t find it? Search foods</Text>
          <View style={styles.searchRow}><TextInput style={styles.searchInput} value={search} onChangeText={setSearch} placeholder="Apple, banana, carrot…" /><Pressable style={styles.searchButton} onPress={runSearch}><MaterialCommunityIcons name="magnify" size={22} color="#fff" /></Pressable></View>
          {searchResults.map((food) => <Pressable key={food.id} style={styles.candidate} onPress={() => choose(food.id)}><Text style={styles.candidateName}>{food.name}</Text><MaterialCommunityIcons name="chevron-right" size={23} color="#176b55" /></Pressable>)}
          <Pressable style={styles.secondary} onPress={retake}><Text style={styles.secondaryText}>Retake photo</Text></Pressable>
        </> : null}

        {(state.phase === "selected" || state.phase === "preview" || state.phase === "saving") && state.selectedFood ? <>
          <Text style={styles.eyebrow}>Selected food</Text>
          <Text style={styles.title}>{state.selectedFood.name}</Text>
          {state.selectedFood.allergens.length ? <Text style={styles.warning}>Contains: {state.selectedFood.allergens.join(", ")}</Text> : null}
          <Text style={styles.inputLabel}>Amount eaten (g)</Text>
          <TextInput style={styles.input} value={mass} onChangeText={(value) => { setMass(value); if (state.phase === "preview") dispatch({ type: "SELECT", food: state.selectedFood! }); }} keyboardType="decimal-pad" />
          {state.preview ? <View style={styles.nutrients}>{state.preview.nutrients.map((item) => <View style={styles.nutrientRow} key={item.code}><Text style={styles.nutrientName}>{item.code.replaceAll("_", " ")}</Text><Text style={styles.nutrientValue}>{item.amount ?? "Unknown"} {item.amount ? item.unit : ""}</Text></View>)}</View> : null}
          {state.phase === "selected" ? <Pressable style={styles.primary} onPress={preview}><Text style={styles.primaryText}>Preview nutrition</Text></Pressable> : null}
          {state.phase === "preview" ? <Pressable style={styles.primary} onPress={addMeal}><Text style={styles.primaryText}>Add to today</Text></Pressable> : null}
          {state.phase === "saving" ? <View style={styles.loading}><ActivityIndicator color="#176b55" /><Text style={styles.mutedLeft}>Adding food…</Text></View> : null}
          <Pressable style={styles.secondary} onPress={() => state.scan && dispatch({ type: "CANDIDATES", scan: state.scan })}><Text style={styles.secondaryText}>Choose another food</Text></Pressable>
        </> : null}

        {state.phase === "error" ? <>
          <MaterialCommunityIcons name="alert-circle-outline" size={36} color="#9c331f" />
          <Text style={styles.title}>Something went wrong</Text><Text style={styles.error}>{state.error}</Text>
          <Pressable style={styles.primary} onPress={() => dispatch({ type: "RETRY" })}><Text style={styles.primaryText}>Try again</Text></Pressable>
          <Pressable style={styles.secondary} onPress={retake}><Text style={styles.secondaryText}>Retake photo</Text></Pressable>
        </> : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#f6f4ec" }, content: { padding: 22, paddingBottom: 60 }, center: { flex: 1, backgroundColor: "#f6f4ec", alignItems: "center", justifyContent: "center", padding: 30, gap: 14 },
  cameraScreen: { flex: 1, backgroundColor: "#111" }, cameraControls: { flex: 1, justifyContent: "space-between", alignItems: "center", padding: 22 }, close: { width: 46, height: 46, alignSelf: "flex-end", backgroundColor: "rgba(0,0,0,.55)", alignItems: "center", justifyContent: "center" }, cameraLabel: { color: "#fff", backgroundColor: "rgba(0,0,0,.65)", padding: 12, fontWeight: "700" }, shutter: { width: 76, height: 76, borderRadius: 38, borderWidth: 4, borderColor: "#fff", alignItems: "center", justifyContent: "center", marginBottom: 20 }, shutterInner: { width: 58, height: 58, borderRadius: 29, backgroundColor: "#e0b23d" },
  topBar: { flexDirection: "row", alignItems: "center", gap: 12, marginBottom: 20 }, iconButton: { width: 42, height: 42, borderWidth: 1, borderColor: "#c9cec7", alignItems: "center", justifyContent: "center" }, topBarTitle: { color: "#18302a", fontSize: 18, fontWeight: "800" }, previewImage: { width: "100%", aspectRatio: 4 / 3, resizeMode: "cover", marginBottom: 22 },
  title: { fontFamily: "serif", color: "#18302a", fontSize: 28, lineHeight: 34, fontWeight: "700", marginBottom: 8 }, eyebrow: { color: "#527067", fontSize: 12, fontWeight: "800", textTransform: "uppercase", marginTop: 20, marginBottom: 6 }, muted: { color: "#61716c", textAlign: "center" }, mutedLeft: { color: "#61716c", lineHeight: 20 }, primary: { height: 54, backgroundColor: "#176b55", alignItems: "center", justifyContent: "center", marginTop: 20, paddingHorizontal: 24 }, primaryText: { color: "#fff", fontWeight: "800", fontSize: 16 }, secondary: { height: 50, borderWidth: 1, borderColor: "#9eaaa4", alignItems: "center", justifyContent: "center", marginTop: 12 }, secondaryText: { color: "#176b55", fontWeight: "800" }, textButton: { padding: 12 }, textButtonLabel: { color: "#176b55", fontWeight: "700" }, loading: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 30 },
  candidate: { minHeight: 66, flexDirection: "row", justifyContent: "space-between", alignItems: "center", borderBottomWidth: 1, borderBottomColor: "#daddd7" }, candidateName: { color: "#18302a", fontWeight: "800", fontSize: 16 }, confidence: { color: "#61716c", marginTop: 3 }, inputLabel: { color: "#38544c", fontWeight: "700", marginTop: 24, marginBottom: 8 }, input: { height: 52, borderWidth: 1, borderColor: "#9ea9a3", backgroundColor: "#fff", paddingHorizontal: 14, fontSize: 18 }, searchRow: { flexDirection: "row" }, searchInput: { flex: 1, height: 50, backgroundColor: "#fff", borderWidth: 1, borderColor: "#9ea9a3", paddingHorizontal: 12 }, searchButton: { width: 52, backgroundColor: "#176b55", alignItems: "center", justifyContent: "center" }, warning: { color: "#7a341f", backgroundColor: "#f4dfd4", padding: 12, marginTop: 12, fontWeight: "700" },
  nutrients: { borderTopWidth: 1, borderTopColor: "#c9cec7", marginTop: 22 }, nutrientRow: { flexDirection: "row", justifyContent: "space-between", paddingVertical: 14, borderBottomWidth: 1, borderBottomColor: "#daddd7" }, nutrientName: { color: "#38544c", textTransform: "capitalize" }, nutrientValue: { color: "#18302a", fontWeight: "800" }, error: { color: "#9c331f", lineHeight: 20 },
  disabled: { opacity: 0.45 },
});