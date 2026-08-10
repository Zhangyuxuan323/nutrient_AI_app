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

const API_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return (await response.json()) as T;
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

export function fetchRecommendations(date: string): Promise<Recommendation> {
  const query = new URLSearchParams({ user_id: "local-demo-user", date });
  return request(`/api/v1/recommendations?${query}`);
}
