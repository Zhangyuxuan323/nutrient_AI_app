"""Generate data/au_foods/au_food_reference.json from the curated table below.

The table is the editable source; the JSON is the artifact the API loads. Run
`python3 scripts/build_au_food_reference.py` after editing and commit both.

Columns, per 100 g edible portion, raw unless the name says otherwise:

    name, category, kJ, protein g, fat g, saturated fat g, carbohydrate g,
    sugars g, fibre g, sodium mg, potassium mg, vitamin C mg,
    serving label, serving g

Energy is stored in kilojoules because that is what Australian labels carry;
kcal is derived. `serving g` is the typical single retail unit or serve, used to
offer a portion without weighing.
"""

import json
from pathlib import Path

REFERENCE_VERSION = "au-reference-v1"

# fmt: off
FRUIT = (
    # name, kJ, prot, fat, sat, carb, sugar, fibre, Na, K, vitC, serve label, serve g
    ("Apple",            218,  0.3, 0.2, 0.0, 12.1, 11.6, 2.4,  2, 120,  4.0, "1 medium apple", 150),
    ("Pear",             233,  0.4, 0.2, 0.0, 12.6, 10.5, 3.1,  2, 130,  4.0, "1 medium pear", 165),
    ("Nashi",            180,  0.5, 0.2, 0.0,  9.9,  9.0, 3.6,  0, 121,  3.8, "1 nashi", 160),
    ("Quince",           238,  0.4, 0.1, 0.0, 12.5,  9.0, 1.9,  4, 197, 15.0, "1 quince", 120),
    ("Banana",           382,  1.1, 0.3, 0.1, 20.3, 15.6, 2.6,  1, 358,  8.7, "1 medium banana", 118),
    ("Orange",           197,  0.9, 0.1, 0.0, 10.1,  9.0, 2.4,  0, 181, 53.2, "1 medium orange", 140),
    ("Mandarin",         223,  0.8, 0.3, 0.0, 11.5,  9.1, 1.8,  2, 166, 26.7, "1 mandarin", 88),
    ("Lemon",            121,  1.1, 0.3, 0.0,  5.4,  2.5, 2.8,  2, 138, 53.0, "1 lemon", 84),
    ("Lime",             126,  0.7, 0.2, 0.0,  7.1,  1.7, 2.8,  2, 102, 29.1, "1 lime", 67),
    ("Grapefruit",       176,  0.8, 0.1, 0.0,  8.4,  7.3, 1.6,  0, 135, 31.2, "1/2 grapefruit", 123),
    ("Tangelo",          188,  0.8, 0.2, 0.0,  9.6,  8.0, 1.9,  1, 160, 40.0, "1 tangelo", 110),
    ("Grape",            288,  0.7, 0.2, 0.1, 16.3, 15.5, 0.9,  2, 191,  3.2, "1 cup grapes", 150),
    ("Strawberry",       136,  0.7, 0.3, 0.0,  5.7,  4.9, 2.0,  1, 153, 58.8, "6 strawberries", 90),
    ("Blueberry",        240,  0.7, 0.3, 0.0, 12.1,  9.9, 2.4,  1,  77,  9.7, "1 punnet", 125),
    ("Raspberry",        220,  1.2, 0.7, 0.0,  5.4,  4.4, 6.5,  1, 151, 26.2, "1 punnet", 125),
    ("Blackberry",       180,  1.4, 0.5, 0.0,  4.9,  4.9, 5.3,  1, 162, 21.0, "1 punnet", 125),
    ("Currant",          234,  1.4, 0.2, 0.0, 13.8,  7.4, 4.3,  1, 275, 41.0, "1/2 cup", 56),
    ("Cherry",           263,  1.1, 0.2, 0.0, 13.9, 12.8, 2.1,  0, 222,  7.0, "10 cherries", 80),
    ("Peach",            165,  0.9, 0.3, 0.0,  8.0,  8.4, 1.5,  0, 190,  6.6, "1 peach", 150),
    ("Nectarine",        180,  1.1, 0.3, 0.0,  8.9,  7.9, 1.7,  0, 201,  5.4, "1 nectarine", 140),
    ("Apricot",          201,  1.4, 0.4, 0.0,  9.1,  9.2, 2.0,  1, 259, 10.0, "2 apricots", 70),
    ("Plum",             192,  0.7, 0.3, 0.0, 10.0,  9.9, 1.4,  0, 157,  9.5, "1 plum", 66),
    ("Mango",            250,  0.8, 0.4, 0.1, 13.4, 13.7, 1.6,  1, 168, 36.4, "1/2 mango", 100),
    ("Pineapple",        209,  0.5, 0.1, 0.0, 11.8,  9.9, 1.4,  1, 109, 47.8, "1 slice", 84),
    ("Kiwifruit",        255,  1.1, 0.5, 0.0, 10.5,  9.0, 3.0,  3, 312, 92.7, "1 kiwifruit", 75),
    ("Papaya",           180,  0.5, 0.3, 0.0,  8.3,  7.8, 1.7,  8, 182, 60.9, "1 cup diced", 145),
    ("Passionfruit",     406,  2.2, 0.7, 0.1,  8.0,  6.7,10.4, 28, 348, 30.0, "1 passionfruit", 18),
    ("Rockmelon",        142,  0.8, 0.2, 0.0,  7.0,  7.9, 0.9, 16, 267, 36.7, "1 wedge", 160),
    ("Honeydew melon",   151,  0.5, 0.1, 0.0,  8.4,  8.1, 0.8, 18, 228, 18.0, "1 wedge", 160),
    ("Watermelon",       127,  0.6, 0.2, 0.0,  6.8,  6.2, 0.4,  1, 112,  8.1, "1 wedge", 280),
    ("Pomegranate",      346,  1.7, 1.2, 0.1, 14.7, 13.7, 4.0,  3, 236, 10.2, "1/2 pomegranate", 87),
    ("Fig",              310,  0.8, 0.3, 0.1, 16.3, 16.3, 2.9,  1, 232,  2.0, "2 figs", 100),
    ("Date",           1178,  2.5, 0.4, 0.0, 66.5, 63.4, 6.7,  2, 696,  0.4, "3 dates", 72),
    ("Lychee",          276,  0.8, 0.4, 0.1, 15.2, 15.2, 1.3,  1, 171, 71.5, "8 lychees", 80),
    ("Persimmon",       293,  0.6, 0.2, 0.0, 16.8, 12.5, 3.6,  1, 161,  7.5, "1 persimmon", 168),
    ("Dragon fruit",    226,  1.1, 0.4, 0.0, 11.0,  8.0, 3.0,  0, 272,  3.0, "1/2 fruit", 100),
    ("Guava",           285,  2.6, 1.0, 0.3,  8.9,  9.0, 5.4,  2, 417,228.3, "1 guava", 55),
    ("Tamarillo",       133,  2.0, 0.6, 0.1,  4.3,  4.0, 3.3,  3, 321, 25.0, "1 tamarillo", 60),
    ("Feijoa",          231,  0.7, 0.4, 0.1, 10.6,  8.2, 6.4,  3, 172, 32.9, "2 feijoas", 100),
    ("Starfruit",       128,  1.0, 0.3, 0.0,  4.0,  3.9, 2.8,  2, 133, 34.4, "1 starfruit", 91),
    ("Avocado",         669,  2.0,14.7, 2.1,  1.2,  0.7, 6.7,  7, 485, 10.0, "1/2 avocado", 100),
    ("Custard apple",   409,  2.1, 0.6, 0.2, 20.0, 16.0, 4.4,  4, 382, 19.2, "1/2 fruit", 120),
    ("Coconut",        1480,  3.3,33.5,29.7,  6.2,  6.2, 9.0, 20, 356,  3.3, "1/4 cup shredded", 20),
    ("Rhubarb",          88,  0.9, 0.2, 0.1,  2.7,  1.1, 1.8,  4, 288,  8.0, "1 cup diced", 122),
    ("Jackfruit",       397,  1.7, 0.6, 0.2, 21.0, 19.1, 1.5,  2, 448, 13.7, "1 cup pieces", 165),
)

VEGETABLE = (
    ("Potato",           322,  2.0, 0.1, 0.0, 15.4,  0.8, 2.2,  6, 421,  9.1, "1 medium potato", 170),
    ("Sweet potato",     359,  1.6, 0.1, 0.0, 17.6,  4.2, 3.0, 55, 337,  2.4, "1 medium", 130),
    ("Carrot",           172,  0.9, 0.2, 0.0,  7.0,  4.7, 2.8, 69, 320,  5.9, "1 medium carrot", 61),
    ("Onion",            167,  1.1, 0.1, 0.0,  8.1,  4.2, 1.7,  4, 146,  7.4, "1 medium onion", 110),
    ("Spring onion",     134,  1.8, 0.2, 0.0,  4.5,  2.3, 2.6, 16, 276, 18.8, "2 stalks", 30),
    ("Leek",            255,  1.5, 0.3, 0.0, 12.4,  3.9, 1.8, 20, 180, 12.0, "1 leek", 89),
    ("Garlic",          623,  6.4, 0.5, 0.1, 27.5,  1.0, 2.1, 17, 401, 31.2, "2 cloves", 6),
    ("Ginger",          335,  1.8, 0.8, 0.2, 15.8,  1.7, 2.0, 13, 415,  5.0, "1 tsp grated", 2),
    ("Tomato",           75,  0.9, 0.2, 0.0,  2.7,  2.6, 1.2,  5, 237, 13.7, "1 medium tomato", 123),
    ("Capsicum",        108,  1.0, 0.3, 0.0,  4.6,  4.2, 2.1,  4, 211,127.7, "1/2 capsicum", 75),
    ("Chilli",          167,  1.9, 0.4, 0.0,  5.3,  5.3, 1.5,  9, 322,143.7, "1 chilli", 15),
    ("Cucumber",         65,  0.7, 0.1, 0.0,  1.9,  1.7, 0.5,  2, 147,  2.8, "1/3 cucumber", 100),
    ("Zucchini",         71,  1.2, 0.3, 0.1,  2.1,  2.5, 1.0,  8, 261, 17.9, "1 zucchini", 196),
    ("Eggplant",        104,  1.0, 0.2, 0.0,  4.9,  3.5, 3.0,  2, 229,  2.2, "1/2 eggplant", 200),
    ("Pumpkin",         109,  1.0, 0.1, 0.1,  5.5,  2.8, 0.5,  1, 340,  9.0, "1 cup diced", 116),
    ("Butternut pumpkin",188, 1.0, 0.1, 0.0, 10.5,  2.2, 2.0,  4, 352, 21.0, "1 cup diced", 140),
    ("Broccoli",        141,  2.8, 0.4, 0.1,  4.0,  1.7, 2.6, 33, 316, 89.2, "1 cup florets", 91),
    ("Cauliflower",     104,  1.9, 0.3, 0.1,  3.0,  1.9, 2.0, 30, 299, 48.2, "1 cup florets", 107),
    ("Cabbage",         105,  1.3, 0.1, 0.0,  4.0,  3.2, 2.5, 18, 170, 36.6, "1 cup shredded", 89),
    ("Brussels sprout", 180,  3.4, 0.3, 0.1,  5.2,  2.2, 3.8, 25, 389, 85.0, "5 sprouts", 100),
    ("Kale",            209,  4.3, 0.9, 0.1,  4.4,  0.8, 4.1, 53, 348,120.0, "1 cup chopped", 67),
    ("Spinach",          97,  2.9, 0.4, 0.1,  1.4,  0.4, 2.2, 79, 558, 28.1, "2 cups raw", 60),
    ("Silverbeet",       79,  1.8, 0.2, 0.0,  2.1,  1.1, 1.6,213, 379, 30.0, "1 cup chopped", 36),
    ("Lettuce",          62,  1.4, 0.2, 0.0,  1.4,  0.8, 1.3, 28, 194,  9.2, "2 cups leaves", 72),
    ("Witlof",           71,  0.9, 0.1, 0.0,  4.0,  0.5, 3.1,  2, 211,  2.8, "1 head", 53),
    ("Bok choy",         54,  1.5, 0.2, 0.0,  1.2,  1.2, 1.0, 65, 252, 45.0, "1 cup chopped", 70),
    ("Celery",           59,  0.7, 0.2, 0.0,  1.4,  1.3, 1.6, 80, 260,  3.1, "2 sticks", 80),
    ("Asparagus",        85,  2.2, 0.1, 0.0,  1.8,  1.9, 2.1,  2, 202,  5.6, "6 spears", 90),
    ("Green bean",      131,  1.8, 0.2, 0.0,  4.9,  3.3, 2.7,  6, 211, 12.2, "1 cup", 100),
    ("Pea",             339,  5.4, 0.4, 0.1, 10.0,  5.7, 5.7,  5, 244, 40.0, "1/2 cup", 80),
    ("Snow pea",        176,  2.8, 0.2, 0.0,  5.1,  4.0, 2.6,  4, 200, 60.0, "1 cup", 63),
    ("Bean sprout",     130,  3.0, 0.2, 0.0,  4.1,  4.1, 1.8,  6, 149, 13.2, "1 cup", 104),
    ("Corn",            362,  3.3, 1.4, 0.2, 16.4,  6.3, 2.7, 15, 270,  6.8, "1 cob", 90),
    ("Beetroot",        180,  1.6, 0.2, 0.0,  9.6,  6.8, 2.8, 78, 325,  4.9, "1 beetroot", 82),
    ("Radish",           67,  0.7, 0.1, 0.0,  1.8,  1.9, 1.6, 39, 233, 14.8, "5 radishes", 45),
    ("Turnip",          117,  0.9, 0.1, 0.0,  4.6,  3.8, 1.8, 67, 191, 21.0, "1 turnip", 122),
    ("Swede",           155,  1.1, 0.2, 0.0,  6.3,  4.5, 2.3, 12, 305, 25.0, "1 cup diced", 140),
    ("Parsnip",         314,  1.2, 0.3, 0.1, 13.1,  4.8, 4.9, 10, 375, 17.0, "1 parsnip", 133),
    ("Kohlrabi",        113,  1.7, 0.1, 0.0,  4.0,  2.6, 3.6, 20, 350, 62.0, "1 cup", 135),
    ("Mushroom",         92,  3.1, 0.3, 0.1,  1.1,  1.2, 1.0,  5, 318,  2.1, "4 mushrooms", 84),
    ("Artichoke",       197,  3.3, 0.2, 0.0,  5.1,  1.0, 5.4, 94, 370, 11.7, "1 artichoke", 128),
    ("Okra",            138,  1.9, 0.2, 0.0,  4.3,  1.5, 3.2,  7, 299, 23.0, "1 cup", 100),
    ("Fennel",          130,  1.2, 0.2, 0.0,  5.0,  3.9, 3.1, 52, 414, 12.0, "1/2 bulb", 116),
    ("Soybeans",        724, 16.6, 9.0, 1.3,  9.6,  3.0, 6.0, 15, 620, 29.0, "1/2 cup", 75),
    ("Cardoon",          71,  0.7, 0.1, 0.0,  1.2,  1.0, 1.6,170, 400,  2.0, "1 cup", 100),
)

HERB = (
    ("Basil",            94,  3.2, 0.6, 0.0,  1.1,  0.3, 1.6,  4, 295, 18.0, "1/4 cup leaves", 6),
    ("Parsley",         150,  3.0, 0.8, 0.1,  3.0,  0.9, 3.3, 56, 554,133.0, "1/4 cup chopped", 15),
    ("Coriander",        95,  2.1, 0.5, 0.0,  0.9,  0.9, 2.8, 46, 521, 27.0, "1/4 cup chopped", 4),
    ("Mint",            187,  3.8, 0.9, 0.2,  6.9,  0.0, 8.0, 31, 569, 31.8, "2 tbsp leaves", 6),
    ("Dill",            183,  3.5, 1.1, 0.1,  2.1,  0.0, 2.1, 61, 738, 85.0, "1 tbsp", 1),
)

NUT = (
    ("Almond",         2423, 21.2,49.9, 3.8,  9.0,  4.4,12.5,  1, 733,  0.0, "20 almonds", 25),
    ("Macadamia",      3004,  7.9,75.8,12.1,  5.2,  4.6, 8.6,  5, 368,  1.2, "10 nuts", 20),
    ("Walnut",         2738, 15.2,65.2, 6.1,  7.0,  2.6, 6.7,  2, 441,  1.3, "7 halves", 25),
    ("Cashew",         2314, 18.2,43.9, 7.8, 30.2,  5.9, 3.3, 12, 660,  0.5, "15 cashews", 25),
    ("Pistachio",      2351, 20.2,45.3, 5.6, 27.2,  7.7,10.6,  1,1025,  5.6, "30 nuts", 25),
    ("Hazelnut",       2629, 15.0,60.8, 4.5, 16.7,  4.3, 9.7,  0, 680,  6.3, "20 nuts", 25),
    ("Peanut",         2374, 25.8,49.2, 6.3, 16.1,  4.7, 8.5, 18, 705,  0.0, "30 peanuts", 30),
    ("Peanut butter",  2462, 25.1,50.4,10.3, 20.0,  9.2, 6.0,431, 649,  0.0, "1 tbsp", 20),
)

# Meat, poultry and seafood, raw, trimmed as sold. Vitamin C is 0 throughout.
MEAT = (
    ("Beef mince (regular)",   1016, 18.6,18.0, 7.5, 0.0, 0.0, 0.0, 66, 270, 0.0, "1 serve", 150),
    ("Beef mince (lean)",       598, 21.4, 6.2, 2.7, 0.0, 0.0, 0.0, 68, 318, 0.0, "1 serve", 150),
    ("Beef rump steak",         571, 22.4, 5.0, 2.1, 0.0, 0.0, 0.0, 52, 350, 0.0, "1 steak", 200),
    ("Beef scotch fillet",      874, 20.6,13.9, 5.9, 0.0, 0.0, 0.0, 55, 325, 0.0, "1 steak", 250),
    ("Beef eye fillet",         504, 22.9, 3.6, 1.4, 0.0, 0.0, 0.0, 50, 360, 0.0, "1 steak", 180),
    ("Beef brisket",           1004, 19.5,17.9, 7.1, 0.0, 0.0, 0.0, 61, 290, 0.0, "1 serve", 150),
    ("Lamb loin chop",          835, 20.1,12.9, 6.0, 0.0, 0.0, 0.0, 66, 300, 0.0, "2 chops", 160),
    ("Lamb leg",                584, 21.7, 5.4, 2.4, 0.0, 0.0, 0.0, 61, 340, 0.0, "1 serve", 150),
    ("Lamb shoulder",           941, 19.0,15.9, 7.3, 0.0, 0.0, 0.0, 70, 285, 0.0, "1 serve", 150),
    ("Chicken breast",          481, 23.2, 2.6, 0.8, 0.0, 0.0, 0.0, 55, 370, 0.0, "1 breast fillet", 180),
    ("Chicken thigh",           758, 19.4,11.5, 3.3, 0.0, 0.0, 0.0, 78, 290, 0.0, "2 thigh fillets", 150),
    ("Chicken drumstick",       630, 19.0, 8.1, 2.2, 0.0, 0.0, 0.0, 85, 270, 0.0, "2 drumsticks", 160),
    ("Chicken wing",            842, 18.3,13.8, 3.9, 0.0, 0.0, 0.0, 82, 205, 0.0, "3 wings", 150),
    ("Pork loin chop",          602, 21.8, 5.6, 2.0, 0.0, 0.0, 0.0, 53, 360, 0.0, "1 chop", 170),
    ("Pork belly",             2154, 14.2,50.4,18.3, 0.0, 0.0, 0.0, 41, 210, 0.0, "1 serve", 120),
    ("Pork mince",              894, 19.8,14.5, 5.2, 0.0, 0.0, 0.0, 62, 310, 0.0, "1 serve", 150),
    ("Kangaroo fillet",         411, 22.0, 1.0, 0.4, 0.0, 0.0, 0.0, 48, 380, 0.0, "1 fillet", 180),
    ("Bacon (middle rasher)",  1084, 21.0,17.0, 6.3, 0.9, 0.5, 0.0,1420, 290, 0.0, "2 rashers", 60),
    ("Salmon fillet (Atlantic)",877, 20.5,13.4, 3.1, 0.0, 0.0, 0.0, 48, 380, 0.0, "1 fillet", 150),
    ("Barramundi fillet",       438, 20.0, 2.6, 0.9, 0.0, 0.0, 0.0, 75, 340, 0.0, "1 fillet", 150),
    ("Prawn (green)",           383, 20.3, 0.9, 0.3, 0.0, 0.0, 0.0,170, 240, 0.0, "8 prawns", 120),
    ("Egg (chicken)",           620, 12.6,10.3, 3.1, 0.7, 0.4, 0.0,142, 138, 0.0, "2 eggs", 100),
)
# fmt: on

DIET_TAGS_PLANT = ("vegan", "vegetarian", "gluten_free", "dairy_free")
DIET_TAGS_ANIMAL = ("gluten_free", "dairy_free")

# Names this dataset supersedes. The left-hand name is Australian retail usage;
# the aliases are the international names the catalog previously used and the
# labels the image classifier still emits. Aliases are matched case-insensitively
# and are used to rename pre-existing catalog rows rather than duplicate them.
ALIASES = {
    "Capsicum": ("Bell pepper", "Paprika pepper", "Sweet pepper"),
    "Chilli": ("Chili pepper", "Jalapeno", "Chili", "Chile pepper"),
    "Rockmelon": ("Cantaloupe", "Muskmelon"),
    "Kiwifruit": ("Kiwi",),
    "Eggplant": ("Aubergine",),
    "Pumpkin": ("Squash", "Acorn squash", "Spaghetti squash", "Winter squash"),
    "Butternut pumpkin": ("Butternut squash",),
    "Coriander": ("Cilantro",),
    "Witlof": ("Endive", "Chicory", "Belgian endive"),
    "Bean sprout": ("Sprouts", "Mung bean sprouts"),
    "Swede": ("Rutabaga",),
    "Spring onion": ("Scallion", "Green onion", "Shallot"),
    "Green bean": ("String bean", "Runner bean", "French bean"),
    "Silverbeet": ("Swiss chard", "Chard"),
    "Sweet potato": ("Kumara", "Yam"),
    "Pea": ("Peas", "Garden pea"),
    "Snow pea": ("Sugar snap pea", "Mangetout"),
    "Egg (chicken)": ("Egg",),
}

ALLERGENS = {
    "Almond": ("tree_nut",),
    "Macadamia": ("tree_nut",),
    "Walnut": ("tree_nut",),
    "Cashew": ("tree_nut",),
    "Pistachio": ("tree_nut",),
    "Hazelnut": ("tree_nut",),
    "Peanut": ("peanut",),
    "Peanut butter": ("peanut",),
    "Soybeans": ("soy",),
    "Salmon fillet (Atlantic)": ("fish",),
    "Barramundi fillet": ("fish",),
    "Prawn (green)": ("crustacean",),
    "Egg (chicken)": ("egg",),
}

KJ_PER_KCAL = 4.184


def row_to_food(row: tuple[object, ...], category: str) -> dict[str, object]:
    (
        name,
        kj,
        protein,
        fat,
        saturated,
        carbohydrate,
        sugars,
        fibre,
        sodium_mg,
        potassium_mg,
        vitamin_c_mg,
        serving_label,
        serving_g,
    ) = row
    assert isinstance(name, str)
    animal = category in {"meat", "seafood", "egg"}
    return {
        "name": name,
        "aliases": list(ALIASES.get(name, ())),
        "category": category,
        "food_type": "fresh",
        "allergens": list(ALLERGENS.get(name, ())),
        "diet_tags": list(DIET_TAGS_ANIMAL if animal else DIET_TAGS_PLANT),
        "serving": {"label": serving_label, "grams": serving_g},
        "nutrients": {
            "energy_kj": float(kj),  # type: ignore[arg-type]
            "energy_kcal": round(float(kj) / KJ_PER_KCAL, 1),  # type: ignore[arg-type]
            "protein": float(protein),  # type: ignore[arg-type]
            "fat": float(fat),  # type: ignore[arg-type]
            "saturated_fat": float(saturated),  # type: ignore[arg-type]
            "carbohydrate": float(carbohydrate),  # type: ignore[arg-type]
            "sugars": float(sugars),  # type: ignore[arg-type]
            "fiber": float(fibre),  # type: ignore[arg-type]
            "sodium": round(float(sodium_mg) / 1000, 4),  # type: ignore[arg-type]
            "potassium": round(float(potassium_mg) / 1000, 4),  # type: ignore[arg-type]
            "vitamin_c": float(vitamin_c_mg),  # type: ignore[arg-type]
        },
    }


def build() -> dict[str, object]:
    foods: list[dict[str, object]] = []
    for row in FRUIT:
        foods.append(row_to_food(row, "fruit"))
    for row in VEGETABLE:
        foods.append(row_to_food(row, "vegetable"))
    for row in HERB:
        foods.append(row_to_food(row, "herb"))
    for row in NUT:
        foods.append(row_to_food(row, "nut"))
    for row in MEAT:
        name = row[0]
        assert isinstance(name, str)
        if "Egg" in name:
            category = "egg"
        elif any(term in name for term in ("Salmon", "Barramundi", "Prawn")):
            category = "seafood"
        else:
            category = "meat"
        foods.append(row_to_food(row, category))

    names = [str(food["name"]) for food in foods]
    duplicates = {name for name in names if names.count(name) > 1}
    if duplicates:
        raise ValueError(f"Duplicate food names: {sorted(duplicates)}")

    return {
        "version": REFERENCE_VERSION,
        "basis": "per_100g_edible_portion",
        "units": {
            "energy_kj": "kJ",
            "energy_kcal": "kcal",
            "protein": "g",
            "fat": "g",
            "saturated_fat": "g",
            "carbohydrate": "g",
            "sugars": "g",
            "fiber": "g",
            "sodium": "g",
            "potassium": "g",
            "vitamin_c": "mg",
        },
        "provenance": {
            "status": "curated_reference",
            "verified": False,
            "description": (
                "Curated per-100 g reference values for produce, meat and seafood commonly "
                "sold in Coles, Woolworths and IGA, chosen to match published Australian "
                "Food Composition Database (AFCD Release 2) and USDA FoodData Central "
                "figures for the same commodity."
            ),
            "limitation": (
                "These values were transcribed by hand and have NOT been reconciled "
                "row-by-row against an authoritative download. They are fit for a demo "
                "and for relative comparison between foods; they are not a verified "
                "nutrient source and must not be presented as AFCD data. Replacing this "
                "file with a parsed AFCD release is tracked in docs/ROADMAP.md."
            ),
            "generated_by": "scripts/build_au_food_reference.py",
        },
        "foods": foods,
    }


def main() -> None:
    payload = build()
    target = Path(__file__).resolve().parents[1] / "data" / "au_foods" / "au_food_reference.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    foods = payload["foods"]
    assert isinstance(foods, list)
    print(f"Wrote {len(foods)} foods to {target}")


if __name__ == "__main__":
    main()
