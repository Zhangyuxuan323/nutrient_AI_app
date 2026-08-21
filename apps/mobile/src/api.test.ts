import { afterEach, describe, expect, it, vi } from "vitest";

async function loadApi(apiUrl?: string) {
  vi.resetModules();
  if (apiUrl) vi.stubEnv("EXPO_PUBLIC_API_URL", apiUrl);
  else vi.stubEnv("EXPO_PUBLIC_API_URL", "");
  return import("./api");
}

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe("mobile API diagnostics", () => {
  it("reports a missing bundle configuration", async () => {
    const { checkApiHealth } = await loadApi();
    await expect(checkApiHealth()).rejects.toMatchObject({ category: "configuration" });
  });

  it.each([
    ["getaddrinfo ENOTFOUND api.invalid", "dns"],
    ["Connection refused", "connection-refused"],
    ["Network request failed", "connection"],
  ])("classifies %s", async (message, category) => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error(message)));
    const { checkApiHealth } = await loadApi("http://10.0.0.2:8002");
    await expect(checkApiHealth()).rejects.toMatchObject({ category });
  });

  it("reports HTTP status", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("{}", { status: 503 })));
    const { checkApiHealth } = await loadApi("http://10.0.0.2:8002");
    await expect(checkApiHealth()).rejects.toMatchObject({ category: "http", status: 503 });
  });

  it("retries a read-only request once before reporting an actionable timeout", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn((_url: string, init: RequestInit) => new Promise((_resolve, reject) => {
      init.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")));
    }));
    vi.stubGlobal("fetch", fetchMock);
    const { checkApiHealth } = await loadApi("http://10.0.0.2:8002");
    const health = expect(checkApiHealth()).rejects.toMatchObject({
      category: "timeout",
      message: expect.stringContaining("http://10.0.0.2:8002/health"),
    });
    await vi.advanceTimersByTimeAsync(16000);
    await health;
    expect(fetchMock).toHaveBeenCalledTimes(2);
    vi.useRealTimers();
  });

  it("does not retry a timed-out mutation", async () => {
    vi.useFakeTimers();
    const fetchMock = vi.fn((_url: string, init: RequestInit) => new Promise((_resolve, reject) => {
      init.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")));
    }));
    vi.stubGlobal("fetch", fetchMock);
    const { configureAuth, saveProfile } = await loadApi("http://10.0.0.2:8002");
    configureAuth({
      access_token: "token",
      token_type: "bearer",
      user_id: "user",
      expires_in_seconds: 60,
    });
    const save = expect(saveProfile([])).rejects.toMatchObject({ category: "timeout" });
    await vi.advanceTimersByTimeAsync(8000);
    await save;
    expect(fetchMock).toHaveBeenCalledTimes(1);
    vi.useRealTimers();
  });

  it("rejects an unexpected health response", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ status: "wrong" })));
    const { checkApiHealth } = await loadApi("http://10.0.0.2:8002");
    await expect(checkApiHealth()).rejects.toMatchObject({ category: "unexpected-response", status: 200 });
  });

  it("clears the session and notifies once when the server rejects a stored token", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(Response.json({ detail: "Invalid or expired access token" }, { status: 401 })),
    );
    const { configureAuth, onSessionRejectedByServer, saveProfile } = await loadApi("http://10.0.0.2:8002");
    configureAuth({ access_token: "stale", token_type: "bearer", user_id: "user", expires_in_seconds: 60 });
    const rejected = vi.fn();
    onSessionRejectedByServer(rejected);
    await expect(saveProfile([])).rejects.toMatchObject({ category: "http", status: 401 });
    expect(rejected).toHaveBeenCalledTimes(1);
    // A subsequent call with no session should report "authentication", not fire the handler again.
    await expect(saveProfile([])).rejects.toMatchObject({ category: "authentication" });
    expect(rejected).toHaveBeenCalledTimes(1);
  });

  it("returns HTTP 200 for normal health JSON", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ status: "ok" })));
    const { checkApiHealth } = await loadApi("http://10.0.0.2:8002/");
    await expect(checkApiHealth()).resolves.toEqual({ state: "reachable", status: 200 });
  });

  it("injects the bearer token and account id into user-scoped requests", async () => {
    const fetchMock = vi.fn().mockResolvedValue(Response.json({
      user_id: "account-1",
      consumed_on: "2026-08-13",
      totals: [],
      calculation_version: "nutrition-v1",
    }));
    vi.stubGlobal("fetch", fetchMock);
    const { configureAuth, fetchDailySummary } = await loadApi("http://10.0.0.2:8002");
    configureAuth({
      access_token: "signed-token",
      token_type: "bearer",
      user_id: "account-1",
      expires_in_seconds: 60,
    });
    await fetchDailySummary("2026-08-13");
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toContain("user_id=account-1");
    expect(new Headers(init.headers).get("Authorization")).toBe("Bearer signed-token");
  });

  it("accepts a successful empty response", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    const { configureAuth, deleteAccount } = await loadApi("http://10.0.0.2:8002");
    configureAuth({
      access_token: "signed-token",
      token_type: "bearer",
      user_id: "account-1",
      expires_in_seconds: 60,
    });
    await expect(deleteAccount()).resolves.toBeUndefined();
  });
});