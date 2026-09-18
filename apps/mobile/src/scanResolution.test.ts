import { afterEach, describe, expect, it, vi } from "vitest";

async function loadApi(apiUrl = "http://10.0.0.2:8002") {
  vi.resetModules();
  vi.stubEnv("EXPO_PUBLIC_API_URL", apiUrl);
  return import("./api");
}

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const SIGNED_IN = {
  access_token: "token",
  token_type: "bearer" as const,
  user_id: "user-1",
  expires_in_seconds: 3600,
};

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe("scan resolution", () => {
  it("returns the measured portion a GS1 label supplied", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse({
          food: { id: "food-1", name: "Beef rump steak", nutrients: [] },
          context: { identifier_kind: "gs1_element_string", net_weight_g: "850.000", weight_confirmed: true, notes: [] },
          suggested_portion_g: "850.000",
          suggested_portion_label: "Net weight from the label",
        }),
      ),
    );
    const { configureAuth, resolveScannedIdentifier } = await loadApi();
    configureAuth(SIGNED_IN);

    const resolved = await resolveScannedIdentifier({
      scheme: "data_matrix",
      value: "01931234567890123103000850",
      raw_value: "01931234567890123103000850",
    });
    expect(resolved.suggested_portion_g).toBe("850.000");
    expect(resolved.context.weight_confirmed).toBe(true);
  });

  it("surfaces a structured 404 as ScanUnresolvedError with its context intact", async () => {
    // An in-store weighed label cannot be looked up, but it still carried a
    // measure worth offering. Losing that to a generic error message would
    // throw away the most useful thing the scan produced.
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse(
          {
            detail: {
              detail: "This is a store-printed variable-weight label.",
              hint: "Search the catalog by name, then confirm the weight.",
              context: {
                identifier_kind: "in_store_variable_weight",
                net_weight_g: "1850",
                weight_confirmed: false,
                in_store_item_code: "12345",
                notes: [],
              },
            },
          },
          404,
        ),
      ),
    );
    const { configureAuth, resolveScannedIdentifier, ScanUnresolvedError } = await loadApi();
    configureAuth(SIGNED_IN);

    const failure = await resolveScannedIdentifier({
      scheme: "ean_13",
      value: "0212345018500",
      raw_value: "0212345018500",
    }).catch((error: unknown) => error);

    expect(failure).toBeInstanceOf(ScanUnresolvedError);
    const unresolved = (failure as InstanceType<typeof ScanUnresolvedError>).unresolved;
    expect(unresolved.hint).toContain("Search the catalog");
    expect(unresolved.context?.net_weight_g).toBe("1850");
    expect(unresolved.context?.weight_confirmed).toBe(false);
  });

  it("leaves an ordinary error alone", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ detail: "Nope" }, 500)));
    const { configureAuth, resolveScannedIdentifier, ScanUnresolvedError } = await loadApi();
    configureAuth(SIGNED_IN);

    const failure = await resolveScannedIdentifier({
      scheme: "ean_13",
      value: "9300601001019",
      raw_value: "9300601001019",
    }).catch((error: unknown) => error);

    expect(failure).not.toBeInstanceOf(ScanUnresolvedError);
    expect(failure).toMatchObject({ category: "http", status: 500 });
  });

  it("sends a typed produce code with the plu scheme", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        food: { id: "food-2", name: "Banana", nutrients: [] },
        context: { identifier_kind: "plu", organic: true, notes: [], weight_confirmed: false },
        suggested_portion_g: "118",
        suggested_portion_label: "1 medium banana",
      }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const { configureAuth, resolveScannedIdentifier } = await loadApi();
    configureAuth(SIGNED_IN);

    const resolved = await resolveScannedIdentifier({
      scheme: "plu",
      value: "94011",
      raw_value: "94011",
    });

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain("/api/v1/scans/identifier");
    expect(JSON.parse(String(init.body))).toMatchObject({ scheme: "plu", value: "94011" });
    expect(resolved.context.organic).toBe(true);
    expect(resolved.suggested_portion_label).toBe("1 medium banana");
  });
});

describe("server error messages", () => {
  it("names the field a FastAPI validation error rejected", async () => {
    const { describeErrorDetail } = await loadApi();
    const message = describeErrorDetail(
      [{ type: "string_too_short", loc: ["body", "password"], msg: "String should have at least 12 characters" }],
      "/api/v1/auth/register",
      422,
    );
    expect(message).toContain("password");
    expect(message).toContain("at least 12 characters");
    expect(message).not.toContain("returned an error");
  });

  it("keeps a plain string detail as-is", async () => {
    const { describeErrorDetail } = await loadApi();
    expect(describeErrorDetail("Email or password is incorrect", "/api/v1/auth/login", 401)).toBe(
      "Email or password is incorrect",
    );
  });

  it("joins a structured detail with its hint", async () => {
    const { describeErrorDetail } = await loadApi();
    const message = describeErrorDetail(
      { detail: "This is a store-printed label.", hint: "Search by name instead." },
      "/api/v1/scans/identifier",
      404,
    );
    expect(message).toBe("This is a store-printed label. Search by name instead.");
  });

  it("falls back to the path and status rather than a bare apology", async () => {
    const { describeErrorDetail } = await loadApi();
    expect(describeErrorDetail(null, "/api/v1/nutrition/state", 500)).toBe(
      "/api/v1/nutrition/state returned HTTP 500.",
    );
  });
});
