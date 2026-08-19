import { MaterialCommunityIcons } from "@expo/vector-icons";
import { useState } from "react";
import { Alert, Pressable, StyleSheet, Text, TextInput, View } from "react-native";

import { MealItemDetail } from "./api";

interface MealItemEditorProps {
  items: MealItemDetail[];
  onUpdate: (id: string, massG: number) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
}

export function MealItemEditor({ items, onUpdate, onDelete }: MealItemEditorProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [mass, setMass] = useState("");
  const [busy, setBusy] = useState(false);

  function beginEdit(item: MealItemDetail) {
    setEditingId(item.id);
    setMass(item.consumed_mass_g);
  }

  async function save() {
    const parsed = Number(mass);
    if (!editingId || !Number.isFinite(parsed) || parsed <= 0) return;
    setBusy(true);
    try {
      await onUpdate(editingId, parsed);
      setEditingId(null);
    } finally {
      setBusy(false);
    }
  }

  function confirmDelete(item: MealItemDetail) {
    Alert.alert("Remove meal item?", `${item.food_name} will no longer count toward your totals.`, [
      { text: "Keep", style: "cancel" },
      { text: "Remove", style: "destructive", onPress: () => void onDelete(item.id) },
    ]);
  }

  return (
    <View style={styles.list}>
      {items.length ? items.map((item) => (
        <View style={styles.row} key={item.id}>
          <View style={styles.copy}>
            <Text style={styles.name}>{item.food_name}</Text>
            {editingId === item.id ? (
              <View style={styles.editRow}>
                <TextInput style={styles.input} value={mass} onChangeText={setMass} keyboardType="decimal-pad" />
                <Text style={styles.unit}>g</Text>
                <Pressable style={styles.iconButton} onPress={save} disabled={busy} accessibilityLabel="Save amount">
                  <MaterialCommunityIcons name="check" size={21} color="#176b55" />
                </Pressable>
              </View>
            ) : <Text style={styles.mass}>{item.consumed_mass_g} g</Text>}
          </View>
          {editingId !== item.id ? (
            <View style={styles.actions}>
              <Pressable style={styles.iconButton} onPress={() => beginEdit(item)} accessibilityLabel="Edit amount">
                <MaterialCommunityIcons name="pencil-outline" size={20} color="#176b55" />
              </Pressable>
              <Pressable style={styles.iconButton} onPress={() => confirmDelete(item)} accessibilityLabel="Remove item">
                <MaterialCommunityIcons name="delete-outline" size={20} color="#8a391f" />
              </Pressable>
            </View>
          ) : null}
        </View>
      )) : <Text style={styles.empty}>No meal items recorded today.</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { borderTopWidth: 1, borderTopColor: "#c9cec7" },
  row: { minHeight: 64, flexDirection: "row", alignItems: "center", borderBottomWidth: 1, borderBottomColor: "#daddd7", paddingVertical: 8 },
  copy: { flex: 1 },
  name: { color: "#18302a", fontWeight: "800", marginBottom: 4 },
  mass: { color: "#61716c" },
  actions: { flexDirection: "row", gap: 4 },
  iconButton: { width: 40, height: 40, alignItems: "center", justifyContent: "center" },
  editRow: { flexDirection: "row", alignItems: "center" },
  input: { width: 92, height: 40, borderWidth: 1, borderColor: "#9ea9a3", backgroundColor: "#fff", paddingHorizontal: 10, color: "#18302a" },
  unit: { color: "#61716c", marginLeft: 6 },
  empty: { color: "#61716c", paddingVertical: 20 },
});