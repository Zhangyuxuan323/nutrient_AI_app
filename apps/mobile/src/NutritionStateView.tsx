import { MaterialCommunityIcons } from "@expo/vector-icons";
import { StyleSheet, Text, View } from "react-native";

import { NutritionState } from "./api";

const statePresentation = {
  deficit: { icon: "arrow-down-circle-outline" as const, color: "#9c331f", label: "Below target" },
  excess: { icon: "arrow-up-circle-outline" as const, color: "#8a391f", label: "Above target" },
  within_target: { icon: "check-circle-outline" as const, color: "#176b55", label: "Within target" },
  unknown: { icon: "help-circle-outline" as const, color: "#61716c", label: "Unknown" },
};

export function NutritionStateView({ state }: { state: NutritionState | null }) {
  return (
    <View>
      <Text style={styles.version}>Guideline {state?.guideline_version ?? "not available"}</Text>
      <View style={styles.list}>
        {state?.gaps.map((gap) => {
          const presentation = statePresentation[gap.state];
          return (
            <View style={styles.row} key={gap.nutrient_code}>
              <MaterialCommunityIcons name={presentation.icon} size={21} color={presentation.color} />
              <View style={styles.copy}>
                <Text style={styles.name}>{gap.nutrient_code.replaceAll("_", " ")}</Text>
                <Text style={styles.detail}>{presentation.label} · target {gap.target ?? "unknown"} {gap.unit}</Text>
              </View>
            </View>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  version: { color: "#61716c", marginBottom: 10 },
  list: { borderTopWidth: 1, borderTopColor: "#c9cec7" },
  row: { flexDirection: "row", alignItems: "center", gap: 10, minHeight: 58, borderBottomWidth: 1, borderBottomColor: "#daddd7" },
  copy: { flex: 1 },
  name: { color: "#18302a", fontWeight: "800", textTransform: "capitalize" },
  detail: { color: "#61716c", marginTop: 3 },
});