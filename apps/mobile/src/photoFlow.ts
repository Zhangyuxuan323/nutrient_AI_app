import type { Food, ImageScanJob, NutritionPreview } from "./api";

export type PhotoPhase = "camera" | "captured" | "uploading" | "candidates" | "selected" | "preview" | "saving" | "error";

export interface PhotoFlowState {
  phase: PhotoPhase;
  photoUri: string | null;
  scan: ImageScanJob | null;
  selectedFood: Food | null;
  preview: NutritionPreview | null;
  error: string | null;
}

export type PhotoFlowAction =
  | { type: "CAPTURED"; uri: string }
  | { type: "UPLOAD" }
  | { type: "CANDIDATES"; scan: ImageScanJob }
  | { type: "SELECT"; food: Food }
  | { type: "PREVIEW"; preview: NutritionPreview }
  | { type: "SAVING" }
  | { type: "FAIL"; message: string }
  | { type: "RETRY" }
  | { type: "RETAKE" }
  | { type: "RESET" };

export const initialPhotoFlowState: PhotoFlowState = {
  phase: "camera",
  photoUri: null,
  scan: null,
  selectedFood: null,
  preview: null,
  error: null,
};

export function photoFlowReducer(state: PhotoFlowState, action: PhotoFlowAction): PhotoFlowState {
  switch (action.type) {
    case "CAPTURED": return { ...initialPhotoFlowState, phase: "captured", photoUri: action.uri };
    case "UPLOAD": return { ...state, phase: "uploading", error: null };
    case "CANDIDATES": return { ...state, phase: "candidates", scan: action.scan, error: null };
    case "SELECT": return { ...state, phase: "selected", selectedFood: action.food, preview: null, error: null };
    case "PREVIEW": return { ...state, phase: "preview", preview: action.preview, error: null };
    case "SAVING": return { ...state, phase: "saving", error: null };
    case "FAIL": return { ...state, phase: "error", error: action.message };
    case "RETRY": return { ...state, phase: state.scan ? "candidates" : state.photoUri ? "captured" : "camera", error: null };
    case "RETAKE":
    case "RESET": return initialPhotoFlowState;
  }
}