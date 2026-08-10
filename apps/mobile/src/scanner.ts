import type { BarcodeType } from "expo-camera";

import type { IdentifierScheme, ProductIdentifier } from "./api";

export const supportedBarcodeTypes: BarcodeType[] = [
  "ean13",
  "ean8",
  "upc_a",
  "upc_e",
  "qr",
  "datamatrix",
];

const schemes: Record<string, IdentifierScheme> = {
  ean13: "ean_13",
  ean8: "ean_8",
  upc_a: "upc_a",
  upc_e: "upc_e",
  qr: "qr",
  datamatrix: "data_matrix",
};

export function normalizeScan(type: string, data: string): ProductIdentifier {
  const value = data.trim();
  const scheme = schemes[type];
  if (!scheme || !value) throw new Error("Unsupported or empty product identifier");
  return { scheme, value, raw_value: data };
}
