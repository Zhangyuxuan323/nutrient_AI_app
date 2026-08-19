from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class CandidateFood:
    food_id: str
    name: str
    allergens: frozenset[str]
    nutrients_per_100g: dict[str, Decimal | None]
    diet_tags: frozenset[str] = frozenset()
    taste_attributes: frozenset[str] = frozenset()
    texture_attributes: frozenset[str] = frozenset()


@dataclass(frozen=True)
class NutrientNeed:
    nutrient_code: str
    deficit: Decimal | None


@dataclass(frozen=True)
class RecommendationReason:
    code: str
    message: str
    nutrient_code: str | None = None
    contribution_per_100g: Decimal | None = None


@dataclass(frozen=True)
class RankedFood:
    food_id: str
    name: str
    score: Decimal
    reasons: tuple[RecommendationReason, ...]


def rank_candidates(
    candidates: list[CandidateFood],
    needs: list[NutrientNeed],
    excluded_allergens: frozenset[str],
    required_diet_tags: frozenset[str] = frozenset(),
    preferred_tastes: frozenset[str] = frozenset(),
) -> list[RankedFood]:
    ranked: list[RankedFood] = []
    active_needs = [need for need in needs if need.deficit is not None and need.deficit > 0]
    normalized_required_tags = frozenset(
        tag.strip().lower().replace("-", "_").replace(" ", "_")
        for tag in required_diet_tags
    )

    for candidate in candidates:
        if candidate.allergens & excluded_allergens:
            continue
        if not normalized_required_tags.issubset(candidate.diet_tags):
            continue
        score = Decimal(0)
        reasons: list[RecommendationReason] = []
        for need in active_needs:
            contribution = candidate.nutrients_per_100g.get(need.nutrient_code)
            if contribution is None or contribution <= 0 or need.deficit is None:
                continue
            fit = min(contribution / need.deficit, Decimal(1))
            score += fit * Decimal(10)
            reasons.append(
                RecommendationReason(
                    code="nutrient_deficit_fit",
                    message=f"Contributes to the current {need.nutrient_code} deficit",
                    nutrient_code=need.nutrient_code,
                    contribution_per_100g=contribution,
                )
            )
        taste_matches = (
            candidate.taste_attributes | candidate.texture_attributes
        ) & preferred_tastes
        if taste_matches:
            score += Decimal(len(taste_matches))
            reasons.append(
                RecommendationReason(
                    code="taste_preference_match",
                    message=f"Matches taste preference: {sorted(taste_matches)[0]}",
                )
            )
        if reasons:
            ranked.append(RankedFood(candidate.food_id, candidate.name, score, tuple(reasons)))

    return sorted(ranked, key=lambda item: (-item.score, item.name))
