from __future__ import annotations

import re
import unicodedata
from typing import Optional

ENTREES = "Entrees"
SANDWICHES = "Sandwiches and Wraps"
SALADS = "Salads and Bowls"
SOUPS = "Soups"
SIDES = "Sides"
BREAKFAST = "Breakfast"
PASTRIES = "Pastries and Bakery"
DESSERTS = "Desserts"
SNACKS = "Snacks"
DRINKS = "Drinks"
SAUCES = "Sauces and Toppings"
OTHER = "Other"

FOOD_TYPES = [ENTREES, SANDWICHES, SALADS, SOUPS, SIDES, BREAKFAST, PASTRIES,
              DESSERTS, SNACKS, DRINKS, SAUCES, OTHER]

_HEADER_TERMS: list[tuple[str, list[str]]] = [
    (ENTREES, ["entree", "main", "dish", "special", "deal", "combo", "pizza",
               "pasta", "sushi", "sashimi", "nigiri", "dosai", "dosa",
               "seafood"]),
    (SANDWICHES, ["sandwich", "wrap", "burger", "panini"]),
    (SALADS, ["salad", "bowl"]),
    (SOUPS, ["soup"]),
    (SIDES, ["side"]),
    (BREAKFAST, ["breakfast", "cereal"]),
    (PASTRIES, ["pastry", "pastries", "bakery", "bread", "croissant", "muffin",
                "bagel"]),
    (DESSERTS, ["dessert", "gelato", "ice cream", "soft serve", "sweet"]),
    (SNACKS, ["snack"]),
    (DRINKS, ["drink", "beverage", "coffee", "tea", "latte", "cappuccino",
              "frappe", "smoothie", "juice", "espresso"]),
    (SAUCES, ["sauce", "topping", "dressing", "condiment", "add on", "addon",
              "syrup", "butter"]),
]

_NAME_TERMS: list[tuple[str, list[str]]] = [
    (SAUCES, ["sauce$", "dressing$", "vinaigrette$", "syrup$", "salsa$",
              "aioli$", "au jus$", "ketchup$", "mustard$", "mayonnaise$",
              "mayo$", "whipped cream$", "cream cheese$", "butter$", "jam$",
              "jelly$", "crouton$", "chutney$", "raita$", "guacamole$",
              "pico de gallo$", "sour cream$", "glaze$", "relish$",
              "chocolate chip$", "^sauce", "^dressing", "^syrup", "^salsa",
              "^gravy"]),
    (BREAKFAST, ["biscuits and gravy", "chicken and waffle", "french toast",
                 "egg bite"]),
    (SAUCES, ["gravy$"]),
    (SNACKS, ["snack bar", "granola bar", "protein bar", "pita crisp",
              "pita chip"]),
    (PASTRIES, ["hamburger bun", "hot dog bun", "brioche bun"]),
    (SANDWICHES, ["sandwich", "wrap", "panini", "burger", "cheeseburger",
                  "steakburger", "hamburger", "sub$", "blt", "quesadilla",
                  "pita", "flatbread", "shawarma", "gyro", "hoagie", "melt$",
                  "burrito", "taco", "hot dog", "slider", "reuben", "banh mi",
                  "po boy", "grilled cheese", "salad croissant"]),
    (ENTREES, ["pizza", "pasta", "lasagna", "spaghetti", "alfredo", "dumpling",
               "shumai", "pork bun", "sushi", "nigiri", "sashimi", "ramen",
               "pad thai", "paella", "curry", "biryani", "dosa", "dosai",
               "masala"]),
    (SIDES, ["spring roll", "egg roll", "dinner roll"]),
    (SOUPS, ["soup", "chowder", "bisque", "chili$", "stew", "gumbo", "pho",
             "rasam", "sambar", "dal", "daal", "broth"]),
    (BREAKFAST, ["cereal"]),
    (SALADS, ["salad", "bowl", "poke", "bento"]),
    (DESSERTS, ["gelato", "sorbet", "ice cream", "soft serve", "pie",
                "pudding", "tiramisu", "cheesecake", "cupcake", "cake",
                "brownie", "cookie", "cobbler", "mousse", "sundae", "kheer",
                "gulab jamun", "halwa", "churro", "macaron"]),
    (PASTRIES, ["croissant", "muffin", "scone", "danish", "bagel", "donut",
                "doughnut", "pastry", "biscuit", "bread", "toast", "bun",
                "loaf", "naan", "roti", "paratha", "poori", "kulcha",
                "focaccia", "turnover", "strudel", "cinnamon roll",
                "twirl roll", "sweet roll", "yeast roll"]),
    (BREAKFAST, ["egg", "omelet", "omelette", "quiche", "scrambler",
                 "oatmeal", "pancake", "waffle", "breakfast", "parfait",
                 "granola", "grits", "hash brown", "hashbrown", "bacon",
                 "sausage", "yogurt"]),
    (DRINKS, ["coffee", "latte", "espresso", "cappuccino", "mocha", "tea",
              "juice", "soda", "smoothie", "lemonade", "water", "drink",
              "cold brew", "matcha", "chai", "refresher", "americano",
              "macchiato", "frappe", "frappuccino", "milk", "steamer",
              "hot chocolate", "cider", "kombucha", "lassi", "coke", "sprite",
              "shake", "milkshake", "cortado", "flat white"]),
    (SNACKS, ["chip", "crisp", "pretzel", "popcorn", "trail mix", "nut",
              "cracker", "jerky", "fruit cup", "crudite", "hummus", "banana$",
              "apple$", "orange$", "grape$", "candy", "bar$"]),
    (SIDES, ["fries", "side", "rice", "potato", "vegetable", "veggie",
             "broccoli", "carrot", "green bean", "corn", "slaw", "coleslaw",
             "mac and cheese", "macaroni and cheese", "plantain", "bean",
             "asparagus", "spinach", "cauliflower", "brussels sprout",
             "collard", "tot", "onion ring", "zucchini", "squash", "kale",
             "mushroom", "pea", "pilaf", "quinoa", "couscous", "eggplant",
             "okra", "cabbage", "greens", "papadum", "samosa", "pakora",
             "edamame"]),
    (ENTREES, ["chicken", "beef", "pork", "salmon", "shrimp", "steak", "fish",
               "turkey", "lamb", "tofu", "meatball", "brisket", "rib",
               "london broil", "sirloin", "ribeye", "tilapia", "cod", "tuna",
               "yellowtail", "stir fry", "noodle", "scampi", "tikka", "paneer",
               "tteokbokki", "meatloaf", "wing", "tender", "nugget", "kebab",
               "kabob", "skewer", "enchilada", "arepa", "falafel", "burrata",
               "tempeh", "vindaloo", "korma", "saag", "chana", "malabar",
               "chop", "fillet", "filet", "catfish", "mahi", "crab", "lobster",
               "scallop", "duck", "ham", "roast", "parmesan", "parmigiana",
               "ravioli", "gnocchi", "penne", "rigatoni", "fettuccine",
               "uthappam", "idli", "vada", "eel", "roll", "chorizo",
               "carnitas", "barbacoa", "carne asada", "pollo", "picadillo",
               "manchurian", "bharta", "thoran"]),
    (SAUCES, ["salsa", "ketchup", "sriracha", "cheese", "onion", "olive",
              "seed", "cilantro", "lettuce", "jalapeno", "pepper", "tomato",
              "cucumber", "avocado", "radish", "salt", "sugar", "honey", "oil",
              "vinegar", "cranberry", "raisin", "craisin", "berry", "basil",
              "ricotta", "pepperoni"]),
]

_PAREN_RE = re.compile(r"\([^)]*\)")
_CONJUNCTION_RE = re.compile(r",|&|\bor\b", re.I)


def _words(text: str) -> list[str]:
    text = "".join(c for c in unicodedata.normalize("NFKD", text or "")
                   if not unicodedata.combining(c))
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    text = text.lower().replace("-n-", " and ").replace("add-on", "add on")
    return re.sub(r"[^a-z0-9\s]", " ", text).split()


def _word_matches(word: str, term: str) -> bool:
    if word == term:
        return True
    if word == term + "s" or word == term + "es":
        return True
    return term.endswith("y") and word == term[:-1] + "ies"


def _find(words: list[str], term: str) -> Optional[int]:
    at_start = term.startswith("^")
    at_end = term.endswith("$")
    parts = term.strip("^$").split()
    last = len(parts) - 1
    for start in range(len(words) - last):
        window = words[start:start + len(parts)]
        if not all(window[i] == parts[i] for i in range(last)):
            continue
        if not _word_matches(window[last], parts[last]):
            continue
        if at_start and start != 0:
            continue
        if at_end and start + last != len(words) - 1:
            continue
        return start + last
    return None


def food_type_for_header(header: str) -> Optional[str]:
    bare = _PAREN_RE.sub(" ", header or "")
    words = _words(_CONJUNCTION_RE.sub(" and ", bare))
    found: list[tuple[int, str]] = []
    for food_type, terms in _HEADER_TERMS:
        for term in terms:
            pos = _find(words, term)
            if pos is not None:
                found.append((pos, food_type))
    if not found:
        return None
    found.sort()
    for (left, left_type), (right, right_type) in zip(found, found[1:]):
        if left_type != right_type and "and" in words[left:right]:
            return None
    return found[-1][1]


def food_type_for_name(name: str) -> Optional[str]:
    words = _words(name)
    for food_type, terms in _NAME_TERMS:
        if any(_find(words, term) is not None for term in terms):
            return food_type
    return None


def classify(header: str, name: str) -> str:
    return food_type_for_header(header) or food_type_for_name(name) or OTHER


def annotate_category(category: dict) -> dict:
    header = category.get("header", "")
    header_type = food_type_for_header(header)
    items = [{**item,
              "foodType": header_type or food_type_for_name(item.get("name", "")) or OTHER,
              "station": header}
             for item in category.get("items", [])]
    return {**category, "items": items}


def group_by_food_type(categories: list[dict]) -> list[dict]:
    buckets: dict[str, list[dict]] = {food_type: [] for food_type in FOOD_TYPES}
    seen: set[tuple] = set()
    for category in categories:
        for item in category.get("items", []):
            food_type = item.get("foodType")
            if food_type not in buckets:
                food_type = OTHER
            key = (food_type, item.get("detailOid"))
            if key in seen:
                continue
            seen.add(key)
            buckets[food_type].append(item)
    return [{"foodType": food_type, "itemCount": len(items), "items": items}
            for food_type, items in buckets.items() if items]
