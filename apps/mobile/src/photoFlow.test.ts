import { describe, expect, it } from "vitest";

import { initialPhotoFlowState, photoFlowReducer } from "./photoFlow";

describe("photoFlowReducer", () => {
  it("moves from capture through candidate selection", () => {
    const captured = photoFlowReducer(initialPhotoFlowState, { type: "CAPTURED", uri: "file://apple.jpg" });
    const uploading = photoFlowReducer(captured, { type: "UPLOAD" });
    const candidates = photoFlowReducer(uploading, {
      type: "CANDIDATES",
      scan: { id: "scan", status: "awaiting_confirmation", food_candidates: [], recognition_provider: "fixture", model_version: "1", warnings: [], requires_confirmation: true },
    });
    expect(captured.phase).toBe("captured");
    expect(uploading.phase).toBe("uploading");
    expect(candidates.phase).toBe("candidates");
  });

  it("preserves the photo for retry after an upload error", () => {
    const captured = photoFlowReducer(initialPhotoFlowState, { type: "CAPTURED", uri: "file://banana.jpg" });
    const failed = photoFlowReducer(captured, { type: "FAIL", message: "Unavailable" });
    const retried = photoFlowReducer(failed, { type: "RETRY" });
    expect(retried.phase).toBe("captured");
    expect(retried.photoUri).toBe("file://banana.jpg");
  });

  it("retake clears prior recognition state", () => {
    const captured = photoFlowReducer(initialPhotoFlowState, { type: "CAPTURED", uri: "file://food.jpg" });
    expect(photoFlowReducer(captured, { type: "RETAKE" })).toEqual(initialPhotoFlowState);
  });
});