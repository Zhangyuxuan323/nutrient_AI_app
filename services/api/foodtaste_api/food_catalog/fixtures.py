from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from foodtaste_api.models import DataSource, Food, FoodNutrient

CATALOG_VERSION = "development-foods-v4"

FOODS = (
    (
        "Apple",
        "fresh",
        (),
        ("vegan", "vegetarian", "gluten_free", "dairy_free"),
        ("sweet", "tart"),
        ("crisp", "juicy"),
        (("energy_kcal", "52", "kcal"), ("fiber", "2.4", "g"), ("protein", "0.3", "g")),
    ),
    (
        "Banana",
        "fresh",
        (),
        ("vegan", "vegetarian", "gluten_free", "dairy_free"),
        ("sweet",),
        ("soft", "creamy"),
        (("energy_kcal", "89", "kcal"), ("fiber", "2.6", "g"), ("protein", "1.1", "g")),
    ),
    *(
        (
            name,
            "fresh",
            (),
            ("vegan", "vegetarian", "gluten_free", "dairy_free"),
            tastes,
            textures,
            (
                ("energy_kcal", energy, "kcal"),
                ("fiber", fiber, "g"),
                ("protein", protein, "g"),
            ),
        )
        for name, energy, fiber, protein, tastes, textures in (
            ("Apricot", "48", "2.0", "1.4", ("sweet", "tart"), ("soft", "juicy")),
            ("Avocado", "160", "6.7", "2.0", ("mild", "nutty"), ("creamy",)),
            ("Blackberry", "43", "5.3", "1.4", ("sweet", "tart"), ("juicy",)),
            ("Blueberry", "57", "2.4", "0.7", ("sweet", "tart"), ("juicy",)),
            ("Cantaloupe", "34", "0.9", "0.8", ("sweet",), ("soft", "juicy")),
            ("Cherry", "63", "2.1", "1.1", ("sweet", "tart"), ("juicy",)),
            ("Coconut", "354", "9.0", "3.3", ("sweet", "nutty"), ("firm",)),
            ("Fig", "74", "2.9", "0.8", ("sweet",), ("soft", "seedy")),
            ("Grape", "69", "0.9", "0.7", ("sweet",), ("juicy",)),
            ("Grapefruit", "42", "1.6", "0.8", ("tart", "bitter"), ("juicy",)),
            ("Jackfruit", "95", "1.5", "1.7", ("sweet",), ("fibrous",)),
            ("Kiwi", "61", "3.0", "1.1", ("sweet", "tart"), ("soft", "seedy")),
            ("Lemon", "29", "2.8", "1.1", ("sour",), ("juicy",)),
            ("Lime", "30", "2.8", "0.7", ("sour",), ("juicy",)),
            ("Mango", "60", "1.6", "0.8", ("sweet",), ("soft", "juicy")),
            ("Orange", "47", "2.4", "0.9", ("sweet", "citrus"), ("juicy",)),
            ("Papaya", "43", "1.7", "0.5", ("sweet",), ("soft", "juicy")),
            ("Peach", "39", "1.5", "0.9", ("sweet",), ("soft", "juicy")),
            ("Pear", "57", "3.1", "0.4", ("sweet",), ("crisp", "juicy")),
            ("Pineapple", "50", "1.4", "0.5", ("sweet", "tart"), ("juicy",)),
            ("Plum", "46", "1.4", "0.7", ("sweet", "tart"), ("soft", "juicy")),
            ("Pomegranate", "83", "4.0", "1.7", ("sweet", "tart"), ("seedy", "juicy")),
            ("Raspberry", "52", "6.5", "1.2", ("sweet", "tart"), ("soft", "seedy")),
            ("Strawberry", "32", "2.0", "0.7", ("sweet", "tart"), ("soft", "juicy")),
            ("Watermelon", "30", "0.4", "0.6", ("sweet",), ("crisp", "juicy")),
        )
    ),
    (
        "Carrot",
        "fresh",
        (),
        ("vegan", "vegetarian", "gluten_free", "dairy_free"),
        ("sweet", "earthy"),
        ("crunchy",),
        (("energy_kcal", "41", "kcal"), ("fiber", "2.8", "g"), ("protein", "0.9", "g")),
    ),
    *(
        (
            name,
            "fresh",
            (),
            ("vegan", "vegetarian", "gluten_free", "dairy_free"),
            tastes,
            textures,
            (
                ("energy_kcal", energy, "kcal"),
                ("fiber", fiber, "g"),
                ("protein", protein, "g"),
            ),
        )
        for name, energy, fiber, protein, tastes, textures in (
            ("Artichoke", "47", "5.4", "3.3", ("earthy",), ("firm",)),
            ("Bell pepper", "31", "2.1", "1.0", ("sweet", "mild"), ("crisp", "juicy")),
            ("Broccoli", "34", "2.6", "2.8", ("earthy", "bitter"), ("crunchy",)),
            ("Butternut squash", "45", "2.0", "1.0", ("sweet", "earthy"), ("firm",)),
            ("Cabbage", "25", "2.5", "1.3", ("mild", "earthy"), ("crunchy",)),
            ("Cardoon", "17", "1.6", "0.7", ("bitter", "earthy"), ("fibrous",)),
            ("Cauliflower", "25", "2.0", "1.9", ("mild", "earthy"), ("firm", "crunchy")),
            ("Cucumber", "15", "0.5", "0.7", ("mild", "fresh"), ("crisp", "juicy")),
            ("Custard apple", "94", "4.4", "2.1", ("sweet",), ("soft", "creamy")),
            ("Mushroom", "22", "1.0", "3.1", ("earthy", "savory"), ("firm",)),
            ("Spaghetti squash", "31", "1.5", "0.6", ("mild",), ("fibrous",)),
            ("Acorn squash", "40", "1.5", "0.8", ("sweet", "earthy"), ("firm",)),
            ("Zucchini", "17", "1.0", "1.2", ("mild",), ("soft", "crisp")),
            ("Beetroot", "43", "2.8", "1.6", ("earthy", "sweet"), ("firm", "crunchy")),
            ("Chili pepper", "40", "1.5", "1.9", ("spicy", "hot"), ("crisp",)),
            ("Corn", "86", "2.7", "3.3", ("sweet", "starchy"), ("crunchy", "juicy")),
            ("Eggplant", "25", "3.0", "1.0", ("mild", "earthy"), ("soft", "spongy")),
            ("Garlic", "149", "2.1", "6.4", ("pungent", "savory"), ("firm",)),
            ("Ginger", "80", "2.0", "1.8", ("spicy", "pungent"), ("fibrous",)),
            ("Jalapeno", "29", "2.8", "0.9", ("spicy", "hot"), ("crisp",)),
            ("Lettuce", "15", "1.3", "1.4", ("mild",), ("crisp",)),
            ("Onion", "40", "1.7", "1.1", ("pungent", "savory"), ("crunchy",)),
            ("Paprika pepper", "31", "2.1", "1.0", ("sweet", "mild"), ("crisp",)),
            ("Peas", "81", "5.7", "5.4", ("sweet",), ("firm",)),
            ("Potato", "77", "2.2", "2.0", ("earthy", "mild"), ("starchy",)),
            ("Radish", "16", "1.6", "0.7", ("peppery", "sharp"), ("crisp", "crunchy")),
            ("Spinach", "23", "2.2", "2.9", ("earthy", "mild"), ("tender", "leafy")),
            ("Sweet potato", "86", "3.0", "1.6", ("sweet", "earthy"), ("starchy", "soft")),
            ("Tomato", "18", "1.2", "0.9", ("sweet", "tart"), ("juicy", "soft")),
            ("Turnip", "28", "1.8", "0.9", ("earthy", "peppery"), ("firm", "crunchy")),
        )
    ),
    (
        "Soybeans",
        "fresh",
        ("soy",),
        ("vegan", "vegetarian", "gluten_free", "dairy_free"),
        ("mild", "nutty"),
        ("firm",),
        (("energy_kcal", "173", "kcal"), ("fiber", "6.0", "g"), ("protein", "16.6", "g")),
    ),
    (
        "Peanut butter",
        "prepared",
        ("peanut",),
        ("vegan", "vegetarian", "gluten_free", "dairy_free"),
        ("savory", "nutty"),
        ("creamy",),
        (("energy_kcal", "588", "kcal"), ("fiber", "6", "g"), ("protein", "25", "g")),
    ),
)


def ensure_development_food_catalog(session: Session) -> list[Food]:
    source = session.scalar(select(DataSource).where(DataSource.name == "foodtaste_dev_foods"))
    if source is None:
        source = DataSource(name="foodtaste_dev_foods", version=CATALOG_VERSION)
        session.add(source)
        session.flush()
    else:
        source.version = CATALOG_VERSION

    foods: list[Food] = []
    for (
        name,
        food_type,
        allergens,
        diet_tags,
        taste_attributes,
        texture_attributes,
        nutrients,
    ) in FOODS:
        record_id = f"dev-{name.lower().replace(' ', '-')}-001"
        food = session.scalar(
            select(Food).where(Food.source_id == source.id, Food.source_record_id == record_id)
        )
        if food is None:
            food = Food(
                name=name,
                brand=None,
                food_type=food_type,
                allergens=list(allergens),
                diet_tags=list(diet_tags),
                taste_attributes=list(taste_attributes),
                texture_attributes=list(texture_attributes),
                source=source,
                source_record_id=record_id,
                raw_payload={"fixture": True, "basis": "per_100g"},
            )
            food.nutrients.extend(
                FoodNutrient(
                    nutrient_code=code,
                    amount_per_100g=Decimal(amount),
                    unit=unit,
                    confidence=Decimal("1"),
                )
                for code, amount, unit in nutrients
            )
            session.add(food)
        else:
            food.diet_tags = list(diet_tags)
            food.taste_attributes = list(taste_attributes)
            food.texture_attributes = list(texture_attributes)
        foods.append(food)
    session.commit()
    return foods
