import { describe, expect, it } from "vitest";

import { normalizeScan } from "./scanner";

describe("scanner normalization", () => {
  it("preserves ordinary package schemes", () => {
    expect(normalizeScan("ean13", " 5012345678900 ")).toEqual({
      scheme: "ean_13",
      value: "5012345678900",
      raw_value: " 5012345678900 ",
    });
  });

  it("recognizes a GS1 Digital Link QR payload", () => {
    const value = "https://id.gs1.org/01/09506000134352/10/LOT123";
    expect(normalizeScan("qr", value)).toEqual({ scheme: "gs1", value, raw_value: value });
  });

  it("keeps a non-GS1 QR payload generic", () => {
    const value = "https://example.com/product/123";
    expect(normalizeScan("qr", value).scheme).toBe("qr");
  });
});