import { MaterialCommunityIcons } from "@expo/vector-icons";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { WeeklySummary } from "./api";

interface WeeklyNutritionViewProps {
  summary: WeeklySummary | null;
  onMoveWeek: (days: number) => void;
}

function displayDate(value: string): string {
  return new Date(`${value}T12:00:00`).toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}

export function WeeklyNutritionView({ summary, onMoveWeek }: WeeklyNutritionViewProps) {
  return (
    <View>
      <View style={styles.navigation}>
        <Pressable style={styles.iconButton} onPress={() => onMoveWeek(-7)} accessibilityLabel="Previous week">
          <MaterialCommunityIcons name="chevron-left" size={24} color="#18302a" />
        </Pressable>
        <Text style={styles.weekLabel}>
          {summary ? `Week of ${displayDate(summary.week_start)}` : "Loading week"}
        </Text>
        <Pressable style={styles.iconButton} onPress={() => onMoveWeek(7)} accessibilityLabel="Next week">
          <MaterialCommunityIcons name="chevron-right" size={24} color="#18302a" />
        </Pressable>
      </View>
      <Text style={styles.sectionTitle}>Weekly totals</Text>
      <View style={styles.list}>
        {summary?.totals.length ? summary.totals.map((item) => (
          <View style={styles.row} key={`${item.code}-${item.unit}`}>
            <Text style={styles.name}>{item.code.replaceAll("_", " ")}</Text>
            <Text style={styles.value}>{item.amount ?? "Unknown"} {item.amount ? item.unit : ""}</Text>
          </View>
        )) : <Text style={styles.empty}>No confirmed foods in this week.</Text>}
      </View>
      <Text style={styles.sectionTitle}>Days</Text>
      <View style={styles.list}>
        {summary?.days.map((day) => (
          <View style={styles.row} key={day.consumed_on}>
            <Text style={styles.day}>{displayDate(day.consumed_on)}</Text>
            <Text style={styles.count}>{day.totals.length} nutrients</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  navigation: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 16 },
  iconButton: { width: 42, height: 42, borderWidth: 1, borderColor: "#c9cec7", alignItems: "center", justifyContent: "center" },
  weekLabel: { color: "#18302a", fontWeight: "800" },
  sectionTitle: { fontSize: 16, fontWeight: "800", color: "#18302a", marginTop: 24, marginBottom: 12 },
  list: { borderTopWidth: 1, borderTopColor: "#c9cec7" },
  row: { minHeight: 50, flexDirection: "row", alignItems: "center", justifyContent: "space-between", borderBottomWidth: 1, borderBottomColor: "#daddd7" },
  name: { color: "#38544c", textTransform: "capitalize" },
  value: { color: "#18302a", fontWeight: "700" },
  day: { color: "#18302a", fontWeight: "700" },
  count: { color: "#61716c" },
  empty: { color: "#61716c", paddingVertical: 24 },
});