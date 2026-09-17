import { MaterialCommunityIcons } from "@expo/vector-icons";
import { useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";

import { ProductIdentifier } from "./api";

/**
 * Keypad for the PLU sticker on loose produce.
 *
 * Loose fruit and vegetables in Coles, Woolworths and IGA carry no barcode —
 * they carry a four or five digit IFPS code on a sticker. There is nothing for
 * the camera to scan, so the code is typed. A keypad beats a text field here:
 * the input is always four or five digits, and a numeric pad cannot produce an
 * invalid character in the first place.
 */
const EXAMPLES = [
  { code: "4011", label: "Banana" },
  { code: "4017", label: "Granny Smith apple" },
  { code: "4065", label: "Green capsicum" },
  { code: "94011", label: "Organic banana" },
];

export function ProduceCodeEntry({
  onSubmit,
  onCancel,
  busy,
  error,
}: {
  onSubmit: (identifier: ProductIdentifier) => void;
  onCancel: () => void;
  busy: boolean;
  error: string | null;
}) {
  const [code, setCode] = useState("");

  const complete = code.length === 4 || code.length === 5;

  function press(digit: string) {
    if (code.length >= 5) return;
    setCode((current) => current + digit);
  }

  function submit() {
    if (!complete || busy) return;
    onSubmit({ scheme: "plu", value: code, raw_value: code });
  }

  return (
    <SafeAreaView style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.topBar}>
          <Pressable style={styles.lightIconButton} onPress={onCancel} accessibilityLabel="Back">
            <MaterialCommunityIcons name="arrow-left" size={24} color="#18302a" />
          </Pressable>
          <Text style={styles.topBarTitle}>Produce code</Text>
        </View>

        <Text style={styles.lead}>
          Loose fruit and vegetables have no barcode. Enter the number on the sticker.
        </Text>

        <View style={styles.display}>
          <Text style={styles.displayText}>{code || "––––"}</Text>
          {code.startsWith("9") && code.length === 5 ? (
            <View style={styles.organicBadge}>
              <MaterialCommunityIcons name="leaf" size={14} color="#176b55" />
              <Text style={styles.organicText}>Organic</Text>
            </View>
          ) : null}
        </View>

        {error ? <Text style={styles.errorText}>{error}</Text> : null}

        <View style={styles.keypad}>
          {["1", "2", "3", "4", "5", "6", "7", "8", "9"].map((digit) => (
            <Pressable key={digit} style={styles.key} onPress={() => press(digit)}>
              <Text style={styles.keyText}>{digit}</Text>
            </Pressable>
          ))}
          <Pressable
            style={styles.key}
            onPress={() => setCode("")}
            accessibilityLabel="Clear code"
          >
            <MaterialCommunityIcons name="close" size={22} color="#5d726b" />
          </Pressable>
          <Pressable style={styles.key} onPress={() => press("0")}>
            <Text style={styles.keyText}>0</Text>
          </Pressable>
          <Pressable
            style={styles.key}
            onPress={() => setCode((current) => current.slice(0, -1))}
            accessibilityLabel="Delete last digit"
          >
            <MaterialCommunityIcons name="backspace-outline" size={22} color="#5d726b" />
          </Pressable>
        </View>

        <Pressable
          style={[styles.primaryButton, !complete && styles.disabledButton]}
          onPress={submit}
          disabled={!complete || busy}
        >
          {busy ? (
            <ActivityIndicator color="#fff" />
          ) : (
            <Text style={styles.primaryButtonText}>Look up produce</Text>
          )}
        </Pressable>

        <Text style={styles.examplesTitle}>Common codes</Text>
        <View style={styles.examples}>
          {EXAMPLES.map((example) => (
            <Pressable
              key={example.code}
              style={styles.example}
              onPress={() => setCode(example.code)}
            >
              <Text style={styles.exampleCode}>{example.code}</Text>
              <Text style={styles.exampleLabel}>{example.label}</Text>
            </Pressable>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#fff" },
  content: { padding: 22, paddingBottom: 40 },
  topBar: { flexDirection: "row", alignItems: "center", gap: 12, marginBottom: 18 },
  topBarTitle: { fontSize: 18, fontWeight: "700", color: "#18302a" },
  lightIconButton: {
    width: 40,
    height: 40,
    borderRadius: 0,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#f1efe4",
  },
  lead: { fontSize: 14, color: "#61716c", lineHeight: 20, marginBottom: 18 },
  display: {
    alignItems: "center",
    backgroundColor: "#f1efe4",
    borderRadius: 0,
    paddingVertical: 22,
    gap: 8,
  },
  displayText: {
    fontSize: 42,
    fontWeight: "700",
    letterSpacing: 8,
    color: "#18302a",
    fontVariant: ["tabular-nums"],
  },
  organicBadge: { flexDirection: "row", alignItems: "center", gap: 4 },
  organicText: { fontSize: 12, color: "#176b55", fontWeight: "600" },
  errorText: { color: "#8a391f", marginTop: 12, fontSize: 13, lineHeight: 18 },
  keypad: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    marginTop: 20,
    rowGap: 10,
  },
  key: {
    width: "31%",
    height: 58,
    borderRadius: 0,
    backgroundColor: "#f1efe4",
    alignItems: "center",
    justifyContent: "center",
  },
  keyText: { fontSize: 24, fontWeight: "600", color: "#18302a" },
  primaryButton: {
    marginTop: 20,
    backgroundColor: "#176b55",
    borderRadius: 0,
    paddingVertical: 15,
    alignItems: "center",
  },
  disabledButton: { backgroundColor: "#b6c6c0" },
  primaryButtonText: { color: "#fff", fontSize: 16, fontWeight: "700" },
  examplesTitle: {
    marginTop: 26,
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.8,
    textTransform: "uppercase",
    color: "#8a978f",
  },
  examples: { marginTop: 10, gap: 8 },
  example: {
    flexDirection: "row",
    alignItems: "center",
    gap: 14,
    backgroundColor: "#faf8f1",
    borderRadius: 0,
    paddingVertical: 11,
    paddingHorizontal: 14,
  },
  exampleCode: {
    fontSize: 15,
    fontWeight: "700",
    color: "#176b55",
    fontVariant: ["tabular-nums"],
    width: 54,
  },
  exampleLabel: { fontSize: 14, color: "#61716c" },
});
