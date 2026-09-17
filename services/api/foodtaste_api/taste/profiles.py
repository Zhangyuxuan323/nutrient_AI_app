"""Assemble a food's taste profile from computed and panel-assessed scores."""

from dataclasses import dataclass
from decimal import Decimal

from foodtaste_api.models import Food
from foodtaste_api.taste.derivation import derive_all
from foodtaste_api.taste.panel import PANEL_VERSION, SEED_SCORES
from foodtaste_api.taste.standard import METRICS, STANDARD_VERSION, TasteMetric


@dataclass(frozen=True)
class MetricScore:
    metric: TasteMetric
    score: float | None
    assessment: str
    """One of "computed", "seed", or "unassessed"."""

    basis: str | None = None


@dataclass(frozen=True)
class TasteProfile:
    food_id: str
    food_name: str
    standard_version: str
    panel_version: str
    scores: tuple[MetricScore, ...]

    @property
    def assessed(self) -> tuple[MetricScore, ...]:
        return tuple(score for score in self.scores if score.score is not None)

    @property
    def coverage(self) -> float:
        """Share of the standard's metrics that carry a score, 0-1."""
        return len(self.assessed) / len(self.scores) if self.scores else 0.0

    def by_key(self) -> dict[str, MetricScore]:
        return {score.metric.key: score for score in self.scores}


def nutrient_map(food: Food) -> dict[str, Decimal | None]:
    return {nutrient.nutrient_code: nutrient.amount_per_100g for nutrient in food.nutrients}


def category_of(food: Food) -> str:
    payload = food.raw_payload or {}
    category = payload.get("category")
    return category if isinstance(category, str) else "unknown"


def build_profile(food: Food) -> TasteProfile:
    """Score `food` on all 21 metrics, marking each score's provenance.

    Computed scores win over seed scores: where composition data exists, the
    standard's comparison is arithmetic and does not need a panel.
    """
    computed = derive_all(nutrient_map(food), category_of(food))
    seeded = SEED_SCORES.get(food.name, {})

    scores: list[MetricScore] = []
    for metric in METRICS:
        derived = computed.get(metric.key)
        if derived is not None:
            scores.append(
                MetricScore(
                    metric=metric,
                    score=round(derived.score, 1),
                    assessment="computed",
                    basis=derived.basis,
                )
            )
            continue
        panel_score = seeded.get(metric.key)
        if panel_score is not None:
            scores.append(
                MetricScore(
                    metric=metric,
                    score=float(panel_score),
                    assessment="seed",
                    basis=f"Seed reference score against the {metric.anchor_hundred} anchor",
                )
            )
            continue
        scores.append(MetricScore(metric=metric, score=None, assessment="unassessed"))

    return TasteProfile(
        food_id=food.id,
        food_name=food.name,
        standard_version=STANDARD_VERSION,
        panel_version=PANEL_VERSION,
        scores=tuple(scores),
    )
