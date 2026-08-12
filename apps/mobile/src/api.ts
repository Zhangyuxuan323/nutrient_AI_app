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
  source: string;
  source_version: string;
  source_record_id: string;
  nutrients: NutrientValue[];
}

export interface DailySummary {
  user_id: string;
  consumed_on: string;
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

export interface Profile {
  user_id: string;
  allergies: string[];
  consent_version: string;
}

export type ApiErrorCategory = "unreachable" | "timeout" | "http" | "malformed";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly category: ApiErrorCategory,
    readonly status?: number,
  ) {
    super(message);
  }
}

export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 8000);
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
      signal: controller.signal,
    });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      throw new ApiError("The FoodTaste service took too long to respond.", "timeout");
    }
    throw new ApiError("The FoodTaste service is not reachable.", "unreachable");
  } finally {
    clearTimeout(timeout);
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new ApiError(body?.detail ?? "The FoodTaste service returned an error.", "http", response.status);
  }
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError("The FoodTaste service returned an unexpected response.", "malformed");
  }
}

export async function checkApiHealth(): Promise<"reachable"> {
  const result = await request<{ status: string }>("/health");
  if (result.status !== "ok") throw new ApiError("Health response was not valid.", "malformed");
  return "reachable";
}

export function resolveFood(identifier: ProductIdentifier): Promise<Food> {
  return request("/api/v1/foods/resolve", { method: "POST", body: JSON.stringify(identifier) });
}

export async function confirmMealItem(foodId: string, massG: number, date: string): Promise<void> {
  await request("/api/v1/meal-items", {
    method: "POST",
    body: JSON.stringify({
      user_id: "local-demo-user",
      food_id: foodId,
      consumed_mass_g: massG,
      consumed_on: date,
      idempotency_key: `mobile-${foodId}-${date}-${Date.now()}`,
    }),
  });
}

export function fetchDailySummary(date: string): Promise<DailySummary> {
  const query = new URLSearchParams({ user_id: "local-demo-user", date });
  return request(`/api/v1/nutrition/summary?${query}`);
}

export async function saveProfile(allergies: string[]): Promise<void> {
  await request("/api/v1/profiles/local-demo-user", {
    method: "PUT",
    body: JSON.stringify({
      birth_year: 1990,
      jurisdiction: "DEV",
      allergies,
      dietary_restrictions: [],
      taste_preferences: [],
      goals: ["balanced_nutrition"],
      consent_version: "dev-1",
    }),
  });
}

export function fetchProfile(): Promise<Profile> {
  return request("/api/v1/profiles/local-demo-user");
}

export function fetchRecommendations(date: string): Promise<Recommendation> {
  const query = new URLSearchParams({ user_id: "local-demo-user", date });
  return request(`/api/v1/recommendations?${query}`);
}
