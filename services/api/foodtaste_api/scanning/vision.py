from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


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
    def recognize(self, object_key: str) -> VisionFoodResult: ...


class FixtureFoodRecognitionProvider:
    def recognize(self, object_key: str) -> VisionFoodResult:
        return VisionFoodResult(
            food_candidates=(VisionCandidate("unknown prepared food", Decimal("0.25")),),
            portion_g=None,
            portion_method="user_required",
            confidence=Decimal("0.25"),
            model_version="fixture-no-model-v1",
            warnings=("Fixture recognition only; select the food and enter the consumed amount.",),
        )
