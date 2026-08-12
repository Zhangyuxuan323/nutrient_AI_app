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
    name: str

    def recognize(self, object_key: str) -> VisionFoodResult: ...


class FixtureFoodRecognitionProvider:
    name = "foodtaste_development_fixture"

    def recognize(self, object_key: str) -> VisionFoodResult:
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
