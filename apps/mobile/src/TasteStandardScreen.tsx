import { MaterialCommunityIcons } from "@expo/vector-icons";
import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";

import {
  fetchMetricRanking,
  fetchTasteStandard,
  TasteMetricDefinition,
  TasteRanking,
  TasteStandard,
} from "./api";

/**
 * In-app reference for the 21-metric taste standard.
 *
 * This exists in the app rather than as a link out because the scores shown on
 * the confirm screen are meaningless without their anchors: 62° pungency only
 * means something once you know 100° is a bird's eye chilli. A reference the
 * user has to leave the app to read is a reference they will not read.
 *
 * Expanding a metric fetches only that metric's ranking. The full profile set
 * is around 650 KB, which is not a reasonable thing to send a phone to draw one
 * axis.
 */
const GROUP_ORDER: Array<[string, string]> = [
  ["taste", "Taste"],
  ["aroma", "Aroma"],
  ["texture", "Texture"],
  ["composition", "Composition"],
  ["state", "State"],
];

const ASSESSMENT_COLOUR: Record<string, string> = {
  computed: "#176b55",
  seed: "#c9992c",
};

function MetricScale({ ranking }: { ranking: TasteRanking }) {
  const top = ranking.entries[0];
  const bottom = ranking.entries[ranking.entries.length - 1];
  return (
    <View style={styles.scaleBlock}>
      <View style={styles.scaleTrack}>
        {ranking.entries.map((entry) => (
          <View
            key={entry.food_id}
            style={[
              styles.scaleMark,
              {
                left: `${Math.min(Math.max(entry.score, 0), 100)}%`,
                backgroundColor: ASSESSMENT_COLOUR[entry.assessment] ?? "#8a978f",
              },
            ]}
          />
        ))}
      </View>
      <View style={styles.scaleEnds}>
        <Text style={styles.scaleEndText}>0°</Text>
        <Text style={styles.scaleEndText}>100°</Text>
      </View>
      {top ? (
        <Text style={styles.rankLine}>
          Highest: <Text style={styles.rankFood}>{top.food_name}</Text> {top.score.toFixed(0)}°
          {bottom && bottom.food_id !== top.food_id
            ? ` · lowest shown: ${bottom.food_name} ${bottom.score.toFixed(0)}°`
            : ""}
        </Text>
      ) : null}
      <Text style={styles.rankCount}>
        {ranking.total_scored} food{ranking.total_scored === 1 ? "" : "s"} scored on this metric
      </Text>
    </View>
  );
}

function MetricRow({ metric }: { metric: TasteMetricDefinition }) {
  const [open, setOpen] = useState(false);
  const [ranking, setRanking] = useState<TasteRanking | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open || ranking || loading) return;
    setLoading(true);
    fetchMetricRanking(metric.key, 14)
      .then(setRanking)
      .catch(() => setRanking(null))
      .finally(() => setLoading(false));
  }, [open, ranking, loading, metric.key]);

  return (
    <View style={styles.metricRow}>
      <Pressable
        style={styles.metricHeader}
        onPress={() => setOpen((value) => !value)}
        accessibilityRole="button"
        accessibilityState={{ expanded: open }}
      >
        <Text style={styles.ordinal}>{metric.ordinal}</Text>
        <View style={styles.metricNames}>
          <View style={styles.nameRow}>
            <Text style={styles.nameEn}>{metric.name_en}</Text>
            {metric.derived ? (
              <View style={styles.badge}>
                <Text style={styles.badgeText}>computed</Text>
              </View>
            ) : null}
          </View>
          <Text style={styles.nameZh}>{metric.name_zh}</Text>
        </View>
        <MaterialCommunityIcons
          name={open ? "chevron-up" : "chevron-down"}
          size={22}
          color="#8a978f"
        />
      </Pressable>

      <View style={styles.anchorRow}>
        <Text style={styles.anchorDeg}>0°</Text>
        <Text style={styles.anchorText} numberOfLines={open ? undefined : 1}>
          {metric.anchor_zero}
        </Text>
      </View>
      <View style={styles.anchorRow}>
        <Text style={styles.anchorDeg}>100°</Text>
        <Text style={styles.anchorText} numberOfLines={open ? undefined : 1}>
          {metric.anchor_hundred}
        </Text>
      </View>

      {open ? (
        <View style={styles.expanded}>
          <Text style={styles.reading}>{metric.reading}.</Text>
          {metric.note ? <Text style={styles.note}>{metric.note}</Text> : null}
          {loading ? <ActivityIndicator style={styles.loader} /> : null}
          {ranking && ranking.entries.length ? <MetricScale ranking={ranking} /> : null}
          {!loading && ranking && !ranking.entries.length ? (
            <Text style={styles.note}>No food in the catalog is scored on this metric yet.</Text>
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

export function TasteStandardScreen({ onClose }: { onClose: () => void }) {
  const [standard, setStandard] = useState<TasteStandard | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchTasteStandard()
      .then(setStandard)
      .catch((caught: unknown) =>
        setError(caught instanceof Error ? caught.message : "The standard could not be loaded"),
      );
  }, []);

  return (
    <SafeAreaView style={styles.screen}>
      <View style={styles.topBar}>
        <Pressable style={styles.lightIconButton} onPress={onClose} accessibilityLabel="Back">
          <MaterialCommunityIcons name="arrow-left" size={24} color="#18302a" />
        </Pressable>
        <Text style={styles.topBarTitle}>Taste standard</Text>
      </View>

      {error ? <Text style={styles.error}>{error}</Text> : null}
      {!standard && !error ? <ActivityIndicator style={styles.loader} /> : null}

      {standard ? (
        <ScrollView contentContainerStyle={styles.content}>
          <Text style={styles.lede}>
            Twenty-one qualities, each on a 0–100 degree scale fixed by two physical substances.
            A score is a ratio against something nameable, not an opinion.
          </Text>
          <Text style={styles.zhTitle}>{standard.title_zh}</Text>

          <View style={styles.legend}>
            <View style={styles.legendItem}>
              <View style={[styles.swatch, { backgroundColor: ASSESSMENT_COLOUR.computed }]} />
              <Text style={styles.legendText}>Computed from composition</Text>
            </View>
            <View style={styles.legendItem}>
              <View style={[styles.swatch, { backgroundColor: ASSESSMENT_COLOUR.seed }]} />
              <Text style={styles.legendText}>Reference score, awaiting panel data</Text>
            </View>
          </View>

          {GROUP_ORDER.map(([group, label]) => {
            const members = standard.metrics.filter((metric) => metric.group === group);
            if (!members.length) return null;
            return (
              <View key={group} style={styles.group}>
                <Text style={styles.groupLabel}>{label}</Text>
                {members.map((metric) => (
                  <MetricRow key={metric.key} metric={metric} />
                ))}
              </View>
            );
          })}

          <Text style={styles.version}>{standard.version}</Text>
        </ScrollView>
      ) : null}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#fff" },
  content: { padding: 22, paddingBottom: 48 },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 22,
    paddingTop: 16,
    paddingBottom: 12,
  },
  topBarTitle: { fontSize: 18, fontWeight: "700", color: "#18302a" },
  lightIconButton: {
    width: 42,
    height: 42,
    borderWidth: 1,
    borderColor: "#c9cec7",
    alignItems: "center",
    justifyContent: "center",
  },
  lede: { fontSize: 14, color: "#4a5b55", lineHeight: 21 },
  zhTitle: { fontSize: 13, color: "#8a978f", marginTop: 8, letterSpacing: 0.5 },
  legend: { marginTop: 18, gap: 6 },
  legendItem: { flexDirection: "row", alignItems: "center", gap: 8 },
  swatch: { width: 11, height: 11 },
  legendText: { fontSize: 12, color: "#61716c" },
  group: { marginTop: 26 },
  groupLabel: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1,
    textTransform: "uppercase",
    color: "#176b55",
    borderBottomWidth: 2,
    borderBottomColor: "#176b55",
    paddingBottom: 6,
    marginBottom: 4,
  },
  metricRow: { paddingVertical: 12, borderBottomWidth: 1, borderBottomColor: "#e4e2d6" },
  metricHeader: { flexDirection: "row", alignItems: "center", gap: 10 },
  ordinal: {
    width: 22,
    fontSize: 12,
    color: "#8a978f",
    fontVariant: ["tabular-nums"],
  },
  metricNames: { flex: 1 },
  nameRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  nameEn: { fontSize: 15, fontWeight: "700", color: "#18302a" },
  nameZh: { fontSize: 12, color: "#8a978f", marginTop: 1 },
  badge: { borderWidth: 1, borderColor: "#176b55", paddingHorizontal: 5, paddingVertical: 1 },
  badgeText: { fontSize: 9, color: "#176b55", letterSpacing: 0.6, textTransform: "uppercase" },
  anchorRow: { flexDirection: "row", gap: 10, marginTop: 6, paddingLeft: 32 },
  anchorDeg: {
    width: 34,
    fontSize: 12,
    color: "#18302a",
    fontWeight: "700",
    fontVariant: ["tabular-nums"],
  },
  anchorText: { flex: 1, fontSize: 12, color: "#61716c", lineHeight: 17 },
  expanded: { marginTop: 12, paddingLeft: 32, gap: 8 },
  reading: { fontSize: 13, color: "#4a5b55" },
  note: { fontSize: 12, color: "#61716c", lineHeight: 17, fontStyle: "italic" },
  loader: { marginVertical: 12 },
  scaleBlock: { marginTop: 6, gap: 4 },
  scaleTrack: { height: 22, backgroundColor: "#f1efe4", justifyContent: "center" },
  scaleMark: { position: "absolute", width: 2, height: 22 },
  scaleEnds: { flexDirection: "row", justifyContent: "space-between" },
  scaleEndText: { fontSize: 10, color: "#8a978f", fontVariant: ["tabular-nums"] },
  rankLine: { fontSize: 12, color: "#61716c", lineHeight: 17 },
  rankFood: { color: "#18302a", fontWeight: "700" },
  rankCount: { fontSize: 11, color: "#8a978f" },
  error: { color: "#8a391f", paddingHorizontal: 22, fontSize: 13 },
  version: { fontSize: 11, color: "#a9b3ad", marginTop: 28 },
});
