import { MaterialCommunityIcons } from "@expo/vector-icons";
import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from "react-native";

import { fetchTasteProfile, TasteProfile, TasteScore } from "./api";

const GROUP_LABELS: Record<string, string> = {
  taste: "Taste",
  aroma: "Aroma",
  texture: "Texture",
  composition: "Composition",
  state: "State",
};

/** Bar colour by how the score was established, not by its value. */
const ASSESSMENT_COLOUR: Record<string, string> = {
  computed: "#176b55",
  seed: "#8a978f",
};

function ScoreRow({ score }: { score: TasteScore }) {
  if (score.score === null) return null;
  return (
    <View style={styles.row}>
      <View style={styles.labelColumn}>
        <Text style={styles.metricName} numberOfLines={1}>
          {score.name_en}
        </Text>
        <Text style={styles.metricZh}>{score.name_zh}</Text>
      </View>
      <View style={styles.track}>
        <View
          style={[
            styles.fill,
            {
              width: `${Math.max(score.score, 1)}%`,
              backgroundColor: ASSESSMENT_COLOUR[score.assessment] ?? "#8a978f",
            },
          ]}
        />
      </View>
      <Text style={styles.degrees}>{score.score.toFixed(0)}°</Text>
    </View>
  );
}

export function TasteProfileView({ foodId, onExplain }: { foodId: string; onExplain?: () => void }) {
  const [profile, setProfile] = useState<TasteProfile | null>(null);
  const [failed, setFailed] = useState(false);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setProfile(null);
    setFailed(false);
    fetchTasteProfile(foodId)
      .then((result) => {
        if (!cancelled) setProfile(result);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [foodId]);

  if (failed) return null;
  if (!profile) return <ActivityIndicator style={styles.loading} />;

  const assessed = profile.scores.filter((score) => score.score !== null);
  if (assessed.length === 0) return null;

  const unassessed = profile.scores.length - assessed.length;
  const groups = ["taste", "aroma", "texture", "composition", "state"].filter((group) =>
    assessed.some((score) => score.group === group),
  );

  return (
    <View style={styles.container}>
      <Pressable style={styles.header} onPress={() => setExpanded((value) => !value)}>
        <View style={styles.headerCopy}>
          <Text style={styles.title}>Taste profile</Text>
          <Text style={styles.subtitle}>
            {assessed.length} of {profile.scores.length} metrics scored
          </Text>
        </View>
        <MaterialCommunityIcons
          name={expanded ? "chevron-up" : "chevron-down"}
          size={24}
          color="#18302a"
        />
      </Pressable>

      {groups.map((group) => (
        <View key={group} style={styles.group}>
          <Text style={styles.groupLabel}>{GROUP_LABELS[group] ?? group}</Text>
          {assessed
            .filter((score) => score.group === group)
            .map((score) => (
              <ScoreRow key={score.key} score={score} />
            ))}
        </View>
      ))}

      {expanded ? (
        <View style={styles.explainer}>
          <Text style={styles.explainerText}>
            Every metric is a 0–100° scale fixed by two reference substances. 100° sweetness is a
            saturated sucrose solution; 100° gaminess is kangaroo meat.
          </Text>
          <View style={styles.legendRow}>
            <View style={[styles.swatch, { backgroundColor: ASSESSMENT_COLOUR.computed }]} />
            <Text style={styles.legendText}>Computed from this food&apos;s composition</Text>
          </View>
          <View style={styles.legendRow}>
            <View style={[styles.swatch, { backgroundColor: ASSESSMENT_COLOUR.seed }]} />
            <Text style={styles.legendText}>Reference score awaiting sensory panel data</Text>
          </View>
          {unassessed > 0 ? (
            <Text style={styles.explainerText}>
              {unassessed} metrics are not shown: they have no value for this food yet, and an
              unmeasured metric is left unknown rather than recorded as zero.
            </Text>
          ) : null}
          {onExplain ? (
            <Pressable style={styles.explainLink} onPress={onExplain}>
              <MaterialCommunityIcons name="book-open-variant" size={16} color="#176b55" />
              <Text style={styles.explainText}>See all 21 metrics and their anchors</Text>
            </Pressable>
          ) : null}
          <Text style={styles.version}>{profile.standard_version}</Text>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    backgroundColor: "#f1efe4",
    borderRadius: 0,
    padding: 16,
    marginTop: 18,
    gap: 4,
  },
  loading: { marginTop: 18 },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  headerCopy: { flex: 1 },
  title: { fontSize: 17, fontWeight: "700", color: "#18302a" },
  subtitle: { fontSize: 13, color: "#61716c", marginTop: 2 },
  group: { marginTop: 12 },
  groupLabel: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.8,
    textTransform: "uppercase",
    color: "#8a978f",
    marginBottom: 6,
  },
  row: { flexDirection: "row", alignItems: "center", gap: 10, marginBottom: 7 },
  labelColumn: { width: 104 },
  metricName: { fontSize: 13, color: "#18302a", fontWeight: "600" },
  metricZh: { fontSize: 11, color: "#8a978f" },
  track: { flex: 1, height: 8, borderRadius: 2, backgroundColor: "#ddd9c8", overflow: "hidden" },
  fill: { height: 8, borderRadius: 2 },
  degrees: { width: 34, textAlign: "right", fontSize: 12, color: "#61716c", fontVariant: ["tabular-nums"] },
  explainer: { marginTop: 14, gap: 8, borderTopWidth: 1, borderTopColor: "#c9cec7", paddingTop: 12 },
  explainerText: { fontSize: 12, color: "#61716c", lineHeight: 17 },
  legendRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  swatch: { width: 12, height: 12, borderRadius: 0 },
  legendText: { fontSize: 12, color: "#61716c" },
  explainLink: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: 4 },
  explainText: { fontSize: 12, color: "#176b55", fontWeight: "600" },
  version: { fontSize: 11, color: "#a9b3ad", marginTop: 2 },
});
