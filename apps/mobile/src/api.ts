export type IdentifierScheme =
  | "ean_13"
  | "ean_8"
  | "upc_a"
  | "upc_e"
  | "qr"
  | "data_matrix"
  | "gs1";

export interface ProductIdentifier {
  scheme: IdentifierScheme;
  value: string;
  raw_value: string;
}

export interface NutrientValue {
  code: string;
  amount: string | null;
  unit: string;
  basis: string;
}

export interface Food {
  id: string;
  name: string;
  brand: string | null;
  allergens: string[];
  diet_tags: string[];
  taste_attributes: string[];
  texture_attributes: string[];
  source: string;
  source_version: string;
  source_record_id: string;
  nutrients: NutrientValue[];
}

export interface ProductBatchTrace {
  batch_id: string;
  lot_code: string;
  best_before: string | null;
  source: string;
  events: Array<{
    event_type: string;
    event_time: string;
    location: string | null;
    source: string;
  }>;
}

export interface DailySummary {
  user_id: string;
  consumed_on: string;
  totals: Array<{ code: string; amount: string | null; unit: string }>;
  calculation_version: string;
}

export interface MealItemDetail {
  id: string;
  meal_id: string;
  food_id: string;
  food_name: string;
  consumed_mass_g: string;
  consumed_on: string;
  calculation_version: string;
}

export interface WeeklySummary {
  user_id: string;
  week_start: string;
  days: Array<{
    consumed_on: string;
    totals: Array<{ code: string; amount: string | null; unit: string }>;
  }>;
  totals: Array<{ code: string; amount: string | null; unit: string }>;
  calculation_version: string;
}

export interface Recommendation {
  id: string;
  items: Array<{
    food_id: string;
    name: string;
    score: string;
    reasons: Array<{ code: string; message: string }>;
  }>;
  guideline_version: string;
  calculation_version: string;
}

export interface NutritionState {
  user_id: string;
  consumed_on: string;
  guideline_version: string | null;
  gaps: Array<{
    nutrient_code: string;
    target: string | null;
    consumed: string | null;
    gap: string | null;
    unit: string;
    state: "deficit" | "within_target" | "excess" | "unknown";
    calculation_version: string;
  }>;
}

export interface Profile {
  user_id: string;
  allergies: string[];
  dietary_restrictions: string[];
  taste_preferences: string[];
  consent_version: string;
}

export interface AuthSession {
  access_token: string;
  token_type: "bearer";
  user_id: string;
  expires_in_seconds: number;
}

export interface VisionCandidate {
  label: string;
  confidence: string;
  food_id: string | null;
}

export interface ImageScanJob {
  id: string;
  status: string;
  food_candidates: VisionCandidate[];
  recognition_provider: string;
  model_version: string;
  warnings: string[];
  requires_confirmation: boolean;
}

export interface NutritionPreview {
  food_id: string;
  consumed_mass_g: string;
  nutrients: Array<{ code: string; amount: string | null; unit: string }>;
  calculation_version: string;
}

export type ApiErrorCategory =
  | "authentication"
  | "configuration"
  | "connection-refused"
  | "connection"
  | "dns"
  | "timeout"
  | "http"
  | "unexpected-response";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly category: ApiErrorCategory,
    readonly status?: number,
  ) {
    super(message);
  }
}

export const API_URL = process.env.EXPO_PUBLIC_API_URL?.replace(/\/$/, "") ?? "";
let authSession: AuthSession | null = null;
let onSessionRejected: (() => void) | null = null;

export function configureAuth(session: AuthSession | null): void {
  authSession = session;
}

// Lets the app react to a server-rejected token (expired/invalid) by signing the user out,
// instead of every screen silently failing with a raw "Invalid or expired access token" error.
export function onSessionRejectedByServer(handler: (() => void) | null): void {
  onSessionRejected = handler;
}

function requireUserId(): string {
  if (!authSession) {
    throw new ApiError("Sign in to access FoodTaste data.", "authentication", 401);
  }
  return authSession.user_id;
}

function networkErrorCategory(error: unknown): ApiErrorCategory {
  const message = error instanceof Error ? error.message.toLowerCase() : "";
  if (/dns|enotfound|name resolution|host.*not found|could not resolve/.test(message)) return "dns";
  if (/refused|failed to connect/.test(message)) return "connection-refused";
  return "connection";
}

async function fetchWithTimeout(path: string, init: RequestInit | undefined, timeoutMs: number): Promise<Response> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const headers = new Headers(init?.headers);
    if (!(init?.body instanceof FormData)) headers.set("Content-Type", "application/json");
    if (authSession) headers.set("Authorization", `Bearer ${authSession.access_token}`);
    return await fetch(`${API_URL}${path}`, {
      ...init,
      headers,
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timeout);
  }
}

async function request<T>(
  path: string,
  init?: RequestInit,
  timeoutMs = 8000,
  authenticationRequired = true,
): Promise<T> {
  if (!API_URL) {
    throw new ApiError("EXPO_PUBLIC_API_URL was not configured for this bundle.", "configuration");
  }
  if (authenticationRequired && !authSession) {
    throw new ApiError("Sign in to access FoodTaste data.", "authentication", 401);
  }
  let response: Response;
  const attempts = !init?.method || init.method === "GET" ? 2 : 1;
  for (let attempt = 1; ; attempt += 1) {
    try {
      response = await fetchWithTimeout(path, init, timeoutMs);
      break;
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        if (attempt < attempts) continue;
        throw new ApiError(
          `The FoodTaste service timed out at ${path}. Open ${API_URL}/health on this device to verify the connection.`,
          "timeout",
        );
      }
      throw new ApiError("The FoodTaste service is not reachable.", networkErrorCategory(error));
    }
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: unknown } | null;
    const detail = typeof body?.detail === "string" ? body.detail : "The FoodTaste service returned an error.";
    if (response.status === 401 && authSession) {
      authSession = null;
      onSessionRejected?.();
    }
    throw new ApiError(detail, "http", response.status);
  }
  if (response.status === 204) return undefined as T;
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError("The FoodTaste service returned an unexpected response.", "unexpected-response");
  }
}

export async function checkApiHealth(): Promise<{ state: "reachable"; status: 200 }> {
  const result = await request<{ status: string }>("/health", undefined, 8000, false);
  if (result.status !== "ok") {
    throw new ApiError("Health response was not valid.", "unexpected-response", 200);
  }
  return { state: "reachable", status: 200 };
}

function authenticate(path: string, email: string, password: string): Promise<AuthSession> {
  return request<AuthSession>(
    path,
    { method: "POST", body: JSON.stringify({ email, password }) },
    8000,
    false,
  );
}

export function registerAccount(email: string, password: string): Promise<AuthSession> {
  return authenticate("/api/v1/auth/register", email, password);
}

export function login(email: string, password: string): Promise<AuthSession> {
  return authenticate("/api/v1/auth/login", email, password);
}

export function exportAccountData(): Promise<Record<string, unknown>> {
  return request("/api/v1/account/export");
}

export async function deleteAccount(): Promise<void> {
  await request("/api/v1/account", { method: "DELETE" });
}

export function resolveFood(identifier: ProductIdentifier): Promise<Food> {
  return request("/api/v1/foods/resolve", { method: "POST", body: JSON.stringify(identifier) });
}

export async function confirmMealItem(foodId: string, massG: number, date: string): Promise<void> {
  const userId = requireUserId();
  await request("/api/v1/meal-items", {
    method: "POST",
    body: JSON.stringify({
      user_id: userId,
      food_id: foodId,
      consumed_mass_g: massG,
      consumed_on: date,
      idempotency_key: `mobile-${foodId}-${date}-${Date.now()}`,
    }),
  });
}

export function fetchDailySummary(date: string): Promise<DailySummary> {
  const query = new URLSearchParams({ user_id: requireUserId(), date });
  return request(`/api/v1/nutrition/summary?${query}`);
}

export function fetchMealItems(date: string): Promise<MealItemDetail[]> {
  return request(`/api/v1/meal-items?${new URLSearchParams({ date })}`);
}

export async function updateMealItem(mealItemId: string, massG: number): Promise<void> {
  await request(`/api/v1/meal-items/${mealItemId}`, {
    method: "PATCH",
    body: JSON.stringify({ consumed_mass_g: massG }),
  });
}

export async function deleteMealItem(mealItemId: string): Promise<void> {
  await request(`/api/v1/meal-items/${mealItemId}`, { method: "DELETE" });
}

export function fetchWeeklySummary(weekOf: string): Promise<WeeklySummary> {
  const query = new URLSearchParams({ user_id: requireUserId(), week_of: weekOf });
  return request(`/api/v1/nutrition/weekly-summary?${query}`);
}

export async function saveProfile(
  allergies: string[],
  dietaryRestrictions: string[] = [],
  tastePreferences: string[] = [],
): Promise<void> {
  await request(`/api/v1/profiles/${requireUserId()}`, {
    method: "PUT",
    body: JSON.stringify({
      birth_year: 1990,
      jurisdiction: "DEV",
      allergies,
      dietary_restrictions: dietaryRestrictions,
      taste_preferences: tastePreferences,
      goals: ["balanced_nutrition"],
      consent_version: "dev-1",
    }),
  });
}

export function fetchProfile(): Promise<Profile> {
  return request(`/api/v1/profiles/${requireUserId()}`);
}

export function fetchRecommendations(date: string): Promise<Recommendation> {
  const query = new URLSearchParams({ user_id: requireUserId(), date });
  return request(`/api/v1/recommendations?${query}`);
}

export function fetchNutritionState(date: string): Promise<NutritionState> {
  const query = new URLSearchParams({ user_id: requireUserId(), date });
  return request(`/api/v1/nutrition/state?${query}`);
}

export async function sendRecommendationFeedback(
  recommendationId: string,
  foodId: string,
  eventType: "liked" | "disliked" | "selected",
): Promise<void> {
  await request("/api/v1/recommendation-feedback", {
    method: "POST",
    body: JSON.stringify({
      user_id: requireUserId(),
      recommendation_id: recommendationId,
      food_id: foodId,
      event_type: eventType,
    }),
  });
}

export function fetchFood(foodId: string): Promise<Food> {
  return request(`/api/v1/foods/${foodId}`);
}

export function fetchFoodTrace(foodId: string): Promise<ProductBatchTrace[]> {
  return request(`/api/v1/foods/${foodId}/trace`);
}

export function searchFoods(query: string): Promise<Food[]> {
  return request(`/api/v1/foods/search?${new URLSearchParams({ query })}`);
}

export function uploadFoodPhoto(uri: string): Promise<ImageScanJob> {
  const body = new FormData();
  body.append("image", { uri, name: "food-photo.jpg", type: "image/jpeg" } as unknown as Blob);
  const query = new URLSearchParams({ user_id: requireUserId() });
  return request(`/api/v1/scans/images?${query}`, { method: "POST", body }, 30000);
}

export async function cancelPhotoScan(scanId: string): Promise<void> {
  await request(`/api/v1/scans/${scanId}/cancel`, { method: "POST" });
}

export function previewFoodNutrition(foodId: string, massG: number): Promise<NutritionPreview> {
  const query = new URLSearchParams({ mass_g: String(massG) });
  return request(`/api/v1/foods/${foodId}/nutrition-preview?${query}`);
}

export async function confirmPhotoScan(
  scanId: string,
  foodId: string,
  massG: number,
  date: string,
): Promise<void> {
  await request(`/api/v1/scans/${scanId}/confirm`, {
    method: "POST",
    body: JSON.stringify({
      food_id: foodId,
      consumed_mass_g: massG,
      consumed_on: date,
      idempotency_key: `photo-${scanId}-${Date.now()}`,
    }),
  });
}
