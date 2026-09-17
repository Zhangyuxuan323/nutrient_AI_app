"""Derive the catalog's taste and texture tags from taste-standard scores.

`Food.taste_attributes` and `Food.texture_attributes` are free-text tags that
the recommendation engine matches against a profile's stated preferences. They
used to be hand-written per food. They are now derived from the 21-metric
profile, so a food's tags and its scores can never disagree: change a score and
the tag follows.

Each rule is a threshold in degrees on the standard's own scales. The thresholds
are deliberately generous — a tag is a coarse filter, not a measurement.
"""

from sqlalchemy.orm import Session

from foodtaste_api.models import Food
from foodtaste_api.taste.profiles import TasteProfile, build_profile

# tag -> (metric key, minimum degrees)
TASTE_RULES: tuple[tuple[str, str, float], ...] = (
    ("sweet", "sweetness", 8.0),
    ("very_sweet", "sweetness", 30.0),
    ("sour", "sourness", 30.0),
    ("tart", "sourness", 15.0),
    ("bitter", "bitterness", 20.0),
    ("spicy", "pungency", 20.0),
    ("pungent", "pungency", 30.0),
    ("astringent", "astringency", 25.0),
    ("savory", "savouriness", 30.0),
    ("salty", "saltiness", 5.0),
    ("aromatic", "aroma", 50.0),
    ("gamey", "gaminess", 30.0),
    ("fishy", "fishy_odour", 25.0),
)

TEXTURE_RULES: tuple[tuple[str, str, float], ...] = (
    ("crisp", "crispness", 45.0),
    ("crunchy", "crispness", 70.0),
    ("juicy", "moisture", 85.0),
    ("soft", "tenderness", 60.0),
    ("tender", "tenderness", 70.0),
    ("firm", "hardness", 35.0),
    ("hard", "hardness", 55.0),
    ("chewy", "chewiness", 50.0),
    ("sticky", "stickiness", 40.0),
    ("rich", "greasiness", 10.0),
    ("oily", "greasiness", 30.0),
    ("flaky", "flakiness", 25.0),
)


def _tags_for(profile: TasteProfile, rules: tuple[tuple[str, str, float], ...]) -> list[str]:
    scores = profile.by_key()
    tags = []
    for tag, key, threshold in rules:
        score = scores[key].score if key in scores else None
        if score is not None and score >= threshold:
            tags.append(tag)
    return tags


def taste_tags(profile: TasteProfile) -> list[str]:
    tags = _tags_for(profile, TASTE_RULES)
    return tags or ["mild"]


def texture_tags(profile: TasteProfile) -> list[str]:
    return _tags_for(profile, TEXTURE_RULES)


def apply_taste_attributes(session: Session, foods: list[Food]) -> None:
    """Recompute and store the tag lists for every supplied food."""
    changed = False
    for food in foods:
        profile = build_profile(food)
        taste = taste_tags(profile)
        texture = texture_tags(profile)
        if food.taste_attributes != taste or food.texture_attributes != texture:
            food.taste_attributes = taste
            food.texture_attributes = texture
            changed = True
    if changed:
        session.commit()
