import base64
import json
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

import httpx

# `google/vit-base-patch16-224` is an ImageNet-1k classifier: its 1000 classes include
# only the fruit/vegetable labels below (indices ~935-957). Anything else (mango, kiwi,
# grape, cherry, peach, pear, plum, avocado, coconut, papaya, apricot, watermelon,
# cantaloupe, raspberry, blackberry, blueberry, grapefruit, lime, carrot, tomato, potato,
# onion, garlic, spinach, lettuce, etc.) has no matching class and can never be recognized
# by this model regardless of this mapping; those items only work through manual catalog
# search. Keys are matched as case-insensitive substrings of the raw model label.
SUPPORTED_PRODUCE_LABELS = {
    "apple": "Apple",
    "apricot": "Apricot",
    "avocado": "Avocado",
    "artichoke": "Artichoke",
    "banana": "Banana",
    "bell pepper": "Bell pepper",
    "blackberry": "Blackberry",
    "blueberry": "Blueberry",
    "broccoli": "Broccoli",
    "butternut squash": "Butternut squash",
    "cabbage": "Cabbage",
    "cantaloupe": "Cantaloupe",
    "cardoon": "Cardoon",
    "cauliflower": "Cauliflower",
    "cherry": "Cherry",
    "coconut": "Coconut",
    "cucumber": "Cucumber",
    "custard apple": "Custard apple",
    "fig": "Fig",
    "grape": "Grape",
    "grapefruit": "Grapefruit",
    "granny smith": "Apple",
    "jackfruit": "Jackfruit",
    "kiwi": "Kiwi",
    "lemon": "Lemon",
    "lime": "Lime",
    "mango": "Mango",
    "mushroom": "Mushroom",
    "orange": "Orange",
    "papaya": "Papaya",
    "peach": "Peach",
    "pear": "Pear",
    "pineapple": "Pineapple",
    "plum": "Plum",
    "pomegranate": "Pomegranate",
    "raspberry": "Raspberry",
    "spaghetti squash": "Spaghetti squash",
    "acorn squash": "Acorn squash",
    "strawberry": "Strawberry",
    "watermelon": "Watermelon",
    "zucchini": "Zucchini",
}


@dataclass(frozen=True)
class VisionCandidate:
    label: str
    confidence: Decimal
    food_id: str | None = None


@dataclass(frozen=True)
class VisionFoodResult:
    food_candidates: tuple[VisionCandidate, ...]
    portion_g: Decimal | None
    portion_method: str
    confidence: Decimal
    model_version: str
    warnings: tuple[str, ...]
    requires_confirmation: bool = True


class FoodRecognitionProvider(Protocol):
    name: str

    def recognize(self, image_content: bytes) -> VisionFoodResult: ...


class FixtureFoodRecognitionProvider:
    name = "foodtaste_development_fixture"

    def recognize(self, image_content: bytes) -> VisionFoodResult:
        return VisionFoodResult(
            food_candidates=(
                VisionCandidate("Apple", Decimal("0.82")),
                VisionCandidate("Banana", Decimal("0.64")),
                VisionCandidate("Carrot", Decimal("0.41")),
            ),
            portion_g=None,
            portion_method="user_required",
            confidence=Decimal("0.82"),
            model_version="fixture-candidates-v2",
            warnings=("Development recognition fixture; confirm the food and enter grams.",),
        )


class HuggingFaceFoodRecognitionProvider:
    name = "huggingface_image_classification"

    def __init__(
        self,
        token: str,
        model: str = "google/vit-base-patch16-224",
        timeout_seconds: float = 10.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.model = model
        self.client = client or httpx.Client(
            timeout=timeout_seconds,
            headers={"Authorization": f"Bearer {token}"},
        )

    def recognize(self, image_content: bytes) -> VisionFoodResult:
        response = self.client.post(
            f"https://router.huggingface.co/hf-inference/models/{self.model}",
            content=image_content,
            headers={"Content-Type": "application/octet-stream"},
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            raise ValueError("Image classifier returned an invalid response")

        candidates: list[VisionCandidate] = []
        for prediction in payload:
            if not isinstance(prediction, dict):
                continue
            raw_label = prediction.get("label")
            raw_score = prediction.get("score")
            if not isinstance(raw_label, str) or not isinstance(raw_score, (int, float)):
                continue
            normalized_label = raw_label.strip().lower()
            canonical_label = next(
                (
                    produce
                    for model_label, produce in SUPPORTED_PRODUCE_LABELS.items()
                    if model_label in normalized_label
                ),
                None,
            )
            if canonical_label is not None and all(
                candidate.label != canonical_label for candidate in candidates
            ):
                candidates.append(VisionCandidate(canonical_label, Decimal(str(raw_score))))

        confidence = max((candidate.confidence for candidate in candidates), default=Decimal(0))
        warning = (
            "Model suggestions require confirmation; enter consumed grams manually."
            if candidates
            else "No supported fruit or vegetable was recognized; search the food catalog manually."
        )
        return VisionFoodResult(
            food_candidates=tuple(candidates[:5]),
            portion_g=None,
            portion_method="user_required",
            confidence=confidence,
            model_version=self.model,
            warnings=(warning,),
        )


# Open-vocabulary vision models (e.g. Gemini) can recognize far more than ImageNet-1k,
# but must still be constrained to names the catalog understands. This is that whitelist.
GEMINI_PRODUCE_VOCABULARY = (
    "Apple", "Apricot", "Artichoke", "Avocado", "Banana", "Beetroot", "Bell pepper",
    "Blackberry", "Blueberry", "Broccoli", "Cabbage", "Cantaloupe", "Carrot",
    "Cauliflower", "Cherry", "Chili pepper", "Coconut", "Corn", "Cucumber", "Eggplant",
    "Fig", "Garlic", "Ginger", "Grape", "Grapefruit", "Jackfruit", "Jalapeno", "Kiwi",
    "Lemon", "Lettuce", "Lime", "Mango", "Mushroom", "Onion", "Orange", "Papaya",
    "Paprika pepper", "Peach", "Pear", "Peas", "Pineapple", "Plum", "Pomegranate",
    "Potato", "Radish", "Raspberry", "Soybeans", "Spinach", "Strawberry",
    "Sweet potato", "Tomato", "Turnip", "Watermelon", "Zucchini",
)


class GeminiFoodRecognitionProvider:
    name = "gemini_image_classification"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.1-flash-lite",
        timeout_seconds: float = 15.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.client = client or httpx.Client(timeout=timeout_seconds)

    def recognize(self, image_content: bytes) -> VisionFoodResult:
        vocabulary = ", ".join(GEMINI_PRODUCE_VOCABULARY)
        prompt = (
            "Identify the fruit or vegetable shown in this photo. Only use names from this "
            f"exact list, copied verbatim: {vocabulary}. Return up to 3 candidates ranked by "
            "confidence from 0 to 1. If nothing in the photo matches a name in the list, "
            "return an empty candidates array. Never invent a name outside the list."
        )
        response = self.client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            params={"key": self.api_key},
            json={
                "contents": [
                    {
                        "parts": [
                            {"text": prompt},
                            {
                                "inline_data": {
                                    "mime_type": "image/jpeg",
                                    "data": base64.b64encode(image_content).decode("ascii"),
                                }
                            },
                        ]
                    }
                ],
                "generationConfig": {
                    "response_mime_type": "application/json",
                    "response_schema": {
                        "type": "object",
                        "properties": {
                            "candidates": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "label": {"type": "string"},
                                        "confidence": {"type": "number"},
                                    },
                                    "required": ["label", "confidence"],
                                },
                            }
                        },
                        "required": ["candidates"],
                    },
                },
            },
        )
        response.raise_for_status()
        payload = response.json()
        try:
            raw_text = payload["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw_text)
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise ValueError("Vision model returned an invalid response") from error

        vocabulary_by_lower = {name.lower(): name for name in GEMINI_PRODUCE_VOCABULARY}
        candidates: list[VisionCandidate] = []
        for prediction in parsed.get("candidates", []):
            if not isinstance(prediction, dict):
                continue
            raw_label = prediction.get("label")
            raw_score = prediction.get("confidence")
            if not isinstance(raw_label, str) or not isinstance(raw_score, (int, float)):
                continue
            canonical_label = vocabulary_by_lower.get(raw_label.strip().lower())
            if canonical_label is not None and all(
                candidate.label != canonical_label for candidate in candidates
            ):
                candidates.append(VisionCandidate(canonical_label, Decimal(str(raw_score))))

        confidence = max((candidate.confidence for candidate in candidates), default=Decimal(0))
        warning = (
            "Model suggestions require confirmation; enter consumed grams manually."
            if candidates
            else "No supported fruit or vegetable was recognized; search the food catalog manually."
        )
        return VisionFoodResult(
            food_candidates=tuple(candidates[:5]),
            portion_g=None,
            portion_method="user_required",
            confidence=confidence,
            model_version=self.model,
            warnings=(warning,),
        )
