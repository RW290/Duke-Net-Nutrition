"""Food-type tests. Every (header, name) pair in REAL_ITEMS was captured from
Duke's live menus by scripts/audit_menus.py on 2026-11-29."""
import pytest

from app.dishes import group_categories
from app.subcategorize import (
    BREAKFAST, DESSERTS, DRINKS, ENTREES, FOOD_TYPES, OTHER, PASTRIES, SALADS,
    SANDWICHES, SAUCES, SIDES, SNACKS, SOUPS, _find, _words, classify,
    food_type_for_header, food_type_for_name, group_by_food_type)

REAL_ITEMS = [
    # Duke's header already says what the food is.
    ("Desserts", "Oreo Cream Pie", DESSERTS),
    ("Desserts", "White Chocolate Raspberry Cheesecake", DESSERTS),
    ("Marine Lab Desserts", "Funnel Cake Fries", DESSERTS),
    ("Sides", "Dinner Roll", SIDES),
    ("Sides", "Steamed Baby Carrots and Sugar Snap Peas", SIDES),
    ("Sides", "Farm Fresh Eggs", SIDES),
    ("Breakfast Side", "Cooked Egg White", SIDES),
    ("Coffee and Tea", "Watermelon Mint", DRINKS),
    ("Coffee and Tea", "Organic Earl Grey Tea", DRINKS),
    ("Trinity Cafe Hot Specialty Drinks", "Steamer Oat Milk", DRINKS),
    ("Trinity Iced Specialty Drinks", "Iced Chai Tea Latte Oat Milk", DRINKS),
    ("Espresso Drinks", "Americano Regular", DRINKS),
    ("Marine Lab Beverages", "Sweetened Iced Tea", DRINKS),
    ("Pastries All Day", "Lemon Bar", PASTRIES),
    ("Pastries All Day", "Cardamom Coffee Cake Muffin", PASTRIES),
    ("Croissants", "Bacon Egg and Cheese Croissant", PASTRIES),
    ("Trinity Café Bakery", "Caramel Twirl Roll", PASTRIES),
    ("Durham Market Entrées", "Chicken Malabar Contains Coconut", ENTREES),
    ("Vegetarian Dishes", "Dal Tadka", ENTREES),
    ("Vegetarian Dishes", "Baingan Bharta", ENTREES),
    ("Dosai", "Vegetable Dosa", ENTREES),
    ("Lunch Special", "Lamb Curry", ENTREES),
    ("Sushi Rolls", "California Roll", ENTREES),
    ("Sushi Burrito", "Arctic Sushi Burrito", ENTREES),
    ("Sashimi & Nigiri", "Yellowtail", ENTREES),
    ("$5 Deal", "Veggie Roll and Edamame Pods", ENTREES),
    ("Personal Artisan Pizza Gluten Free Crust", "Cheese Pizza Cauliflower Crust", ENTREES),
    ("Pizza by the Slice", "Cheese Pizza Slice", ENTREES),
    ("Pasta Station", "Blackened Shrimp Scampi", ENTREES),
    ("Seafood on the Grill", "Chili Rubbed Mahi Mahi", ENTREES),
    ("Sandwiches (Choose 1 Side)", "Prime Rib Steak Sandwich", SANDWICHES),
    ("Sandwiches (Choose 1 Side)", "Chophouse Steakburger", SANDWICHES),
    ("Hot Sandwiches", "French Beef Panini", SANDWICHES),
    ("Sandwiches, Wraps and More", "Hummus Veggie Sandwich", SANDWICHES),
    ("Marine Lab Salad Bar", "Boiled Egg", SALADS),
    ("Signature Sauces and Butters (Choose 1)", "House Steak Sauce", SAUCES),
    ("Salad Add Ons", "Grilled Chicken Breast", SAUCES),
    ("Drink Add Ons", "Oat Milk", SAUCES),
    ("Syrup Add Ons", "Syrup Strawberry 1883 Btl", SAUCES),
    ("Green Monster Add Ons", "Kale", SAUCES),
    ("Add Ons", "Wasabi", SAUCES),
    ("Skillet Fast Lane, Blue Plate and Omelet Toppings", "Veggie Mix", SAUCES),
    # The header is silent or names several types, so the item name decides.
    ("Grab and Go", "Chicken Caesar Wrap", SANDWICHES),
    ("Grab and Go", "Chicken Salad Croissant", SANDWICHES),
    ("Grab and Go", "Buffalo Chicken Pita", SANDWICHES),
    ("Grab and Go", "Pita Crisps", SNACKS),
    ("Grab and Go", "Hummus and Pita Crisp", SNACKS),
    ("Grab and Go", "Greek Salad", SALADS),
    ("Grab and Go", "Chicken Salad Bento Box", SALADS),
    ("Grab and Go", "Salmon Bowl", SALADS),
    ("Grab and Go", "Broccoli Quiche", BREAKFAST),
    ("Grab and Go", "Greek Scrambler", BREAKFAST),
    ("Grab and Go", "Fruit Cup", SNACKS),
    ("Grab and Go", "Crudite Cup", SNACKS),
    ("Trinity Cafe Grab-n-Go", "Gala Apple", SNACKS),
    ("Trinity Cafe Grab-n-Go", "Hard Boiled Eggs", BREAKFAST),
    ("Trinity Cafe Grab-n-Go", "Tortilla Chips with Pico", SNACKS),
    ("Egg Bites", "Bacon Swiss and Arugula Egg Bite", BREAKFAST),
    ("Dumplings & Small Bites", "Soup Dumpling", ENTREES),
    ("Dumplings & Small Bites", "Steamed Vegetable Dumpling", ENTREES),
    ("Dumplings & Small Bites", "Vegetable Spring Roll", SIDES),
    ("Dumplings & Small Bites", "Pork Buns", ENTREES),
    ("Soups, Sides and Drinks", "Miso Soup", SOUPS),
    ("Soups, Sides and Drinks", "Edamame", SIDES),
    ("Soups, Sides and Drinks", "Milk Bubble Tea", DRINKS),
    ("Wood Fired", "Broccoli and Red Onion Pizza", ENTREES),
    ("Wood Fired", "Italian Veggie Pizza", ENTREES),
    ("Chop House Classics", "Petite Sirloin", ENTREES),
    ("Chop House Classics", "Paella Mixta", ENTREES),
    ("Carved To Order", "London Broil", ENTREES),
    ("Carving Station", "Gravy Brown", SAUCES),
    ("Carving Station", "Smoked Beef Brisket", ENTREES),
    ("Harvest", "Buffalo Cauliflower", SIDES),
    ("Harvest", "Brown Rice Pilaf", SIDES),
    ("Gluten Free", "Gluten Free Hamburger Bun", PASTRIES),
    ("Gluten Free", "Cheerios Cereal Bowl", BREAKFAST),
    ("Gluten Free", "Gluten Free Chocolate Chip Brownie Bar", DESSERTS),
    ("Gluten Free", "Snack Bar Cereal Apple GF SS Glutino", SNACKS),
    ("Sausage Biscuits and Gravy", "Biscuits and Gravy", BREAKFAST),
    ("Chicken and Waffles", "Chicken and Waffles", BREAKFAST),
    ("French Toast", "French Toast", BREAKFAST),
    ("Waffle Station", "Chocolate Chips", SAUCES),
    ("Waffle Station", "Fried Chicken Breast", ENTREES),
    ("Oatmeal and Yogurt", "Cinnamon Oatmeal", BREAKFAST),
    ("Oatmeal and Yogurt", "Brown Sugar", SAUCES),
    ("Trinity Café Ice Cream and Toppings", "Vanilla Ice Cream", DESSERTS),
    ("Trinity Café Ice Cream and Toppings", "Oreo Cookie Pieces", DESSERTS),
    ("Trinity Cafe", "Mustard", SAUCES),
    ("Choose Protein", "Steak", ENTREES),
    ("Choose Protein", "Chili Lime Mahi", ENTREES),
    ("Ramen (Toppings)", "Beef Sub Nadura for Spicy Miso Ramen", ENTREES),
    ("Pad Thai", "Pad Thai", ENTREES),
]


@pytest.mark.parametrize("header,name,expected", REAL_ITEMS)
def test_real_items_get_the_expected_food_type(header, name, expected):
    assert classify(header, name) == expected


def test_table_is_large_enough_and_uses_only_the_fixed_list():
    assert len(REAL_ITEMS) >= 60
    assert {expected for _, _, expected in REAL_ITEMS} <= set(FOOD_TYPES)


SUBSTRING_TRAPS = [
    # (real item name, the type a substring check wrongly gave it)
    ("Steak", DRINKS),
    ("Chophouse Steakburger", DRINKS),
    ("Steamed Chicken Dumpling", DRINKS),
    ("Steamer Oat Milk", SANDWICHES),
    ("Watermelon Mint", DRINKS),
    ("Oreo Cookie Pieces", None),
    ("Beef Sub Nadura for Spicy Miso Ramen", SANDWICHES),
    ("Chopped Egg", ENTREES),
    ("Chili Lime Mahi", SOUPS),
    ("Banana Pepper", SNACKS),
    ("Hot Dog Chili Sauce", SOUPS),
]


@pytest.mark.parametrize("name,wrong", SUBSTRING_TRAPS)
def test_real_names_that_used_to_trip_substring_matching(name, wrong):
    assert food_type_for_name(name) != wrong


def test_keywords_match_whole_words_only():
    assert _find(_words("Steak"), "tea") is None
    assert _find(_words("Hot Tea Decaf"), "tea") is not None
    assert _find(_words("Roasted Eggplant"), "egg") is None
    assert _find(_words("Farm Fresh Eggs"), "egg") is not None
    assert _find(_words("Substitute Gluten Free Bun"), "sub") is None
    assert _find(_words("Italian Sub"), "sub") is not None
    assert _find(_words("Oreo Cookie Pieces"), "pie") is None
    assert _find(_words("Oreo Cream Pie"), "pie") is not None
    assert _find(_words("Fresh Berries"), "berry") is not None


def test_names_not_on_the_audited_menus_still_avoid_the_traps():
    # Eggplant and "substitute" were on no menu the day of the audit, so these
    # four names are written by hand rather than captured.
    assert food_type_for_name("Eggplant Parmesan") != BREAKFAST
    assert food_type_for_name("Egg Substitute") == BREAKFAST
    assert food_type_for_name("Substitute Vegan Cheese") != SANDWICHES
    assert food_type_for_name("Piece of Fruit") != DESSERTS


def test_header_only_decides_when_it_names_one_type():
    assert food_type_for_header("Desserts") == DESSERTS
    assert food_type_for_header("Sides") == SIDES
    assert food_type_for_header("Durham Market Entrées") == ENTREES
    assert food_type_for_header("Freeman Café Hot Entreés") == ENTREES
    assert food_type_for_header("Sandwiches (Choose 1 Side)") == SANDWICHES
    assert food_type_for_header("Coffee and Tea") == DRINKS
    assert food_type_for_header("Salads and Bowls") == SALADS
    assert food_type_for_header("Salad Add Ons") == SAUCES
    assert food_type_for_header("Breakfast Side") == SIDES
    assert food_type_for_header("Soups, Sides and Drinks") is None
    assert food_type_for_header("Trinity Café Ice Cream and Toppings") is None
    assert food_type_for_header("Grab and Go") is None
    assert food_type_for_header("Wood Fired") is None


def test_unknown_food_is_other_never_a_guess():
    assert classify("Harvest", "Bubu Arare") == OTHER
    assert classify("", "") == OTHER


def _cat(cid, header, names):
    return {"categoryId": cid, "header": header,
            "items": [{"detailOid": f"{cid}-{i}", "name": n} for i, n in enumerate(names)]}


def test_every_standalone_item_carries_a_food_type_and_its_station():
    cats = [
        _cat("4", "Desserts", ["Oreo Cream Pie"]),
        _cat("5060", "Grab and Go", ["Chicken Caesar Wrap", "Fruit Cup"]),
        _cat("2087", "A La Carte", ["Bubu Arare"]),
    ]
    result = group_categories(cats, overrides={})
    assert [c["header"] for c in result["standalone"]] == [
        "Desserts", "Grab and Go", "A La Carte"]
    items = [i for c in result["standalone"] for i in c["items"]]
    assert all(i["foodType"] in FOOD_TYPES for i in items)
    assert {i["name"]: i["station"] for i in items}["Fruit Cup"] == "Grab and Go"


def test_small_categories_are_typed_too_not_only_ten_item_ones():
    result = group_categories([_cat("22", "Soups", ["Tomato Basil"])], overrides={})
    assert result["standalone"][0]["items"][0]["foodType"] == SOUPS
    assert result["standalone"][0]["categoryId"] == "22"


def test_sections_come_back_in_the_fixed_display_order_with_counts():
    cats = [
        _cat("2", "Coffee and Tea", ["Hot Tea"]),
        _cat("4", "Desserts", ["Oreo Cream Pie", "Vanilla Gelato"]),
        _cat("2087", "A La Carte", ["Bubu Arare", "Prime Rib"]),
        _cat("22", "Soups", ["Miso Soup"]),
    ]
    sections = group_categories(cats, overrides={})["standaloneByFoodType"]
    assert [s["foodType"] for s in sections] == [ENTREES, SOUPS, DESSERTS, DRINKS, OTHER]
    assert [s["itemCount"] for s in sections] == [1, 1, 2, 1, 1]
    assert all(s["itemCount"] == len(s["items"]) for s in sections)
    order = [FOOD_TYPES.index(s["foodType"]) for s in sections]
    assert order == sorted(order)


def test_items_inside_a_dish_are_left_out_of_the_food_type_sections():
    cats = [
        _cat("431", "Sashimi Bowl (Base- Choose One)", ["Sushi Rice"]),
        _cat("432", "Sashimi Bowl Dressing", ["Ponzu Sauce"]),
        _cat("4", "Desserts", ["Oreo Cream Pie"]),
    ]
    result = group_categories(cats, overrides={})
    assert [d["dishName"] for d in result["dishes"]] == ["Sashimi Bowl"]
    assert [s["foodType"] for s in result["standaloneByFoodType"]] == [DESSERTS]


def test_a_pinned_venue_still_gets_food_types():
    cats = [_cat("4693", "Marine Lab Desserts", ["Funnel Cake Fries"]),
            _cat("4699", "Marine Lab Beverages", ["Sweetened Iced Tea"])]
    result = group_categories(cats, overrides={}, unit_name="Duke Marine Lab",
                              standalone_units={"duke marine lab"})
    assert result["dishes"] == []
    assert [s["foodType"] for s in result["standaloneByFoodType"]] == [DESSERTS, DRINKS]


def test_duplicate_items_appear_once_per_food_type():
    cats = [{"categoryId": "1", "header": "Desserts",
             "items": [{"detailOid": "9", "name": "Oreo Cream Pie"}]},
            {"categoryId": "2", "header": "Soft Serve",
             "items": [{"detailOid": "9", "name": "Oreo Cream Pie"}]}]
    sections = group_by_food_type(
        group_categories(cats, overrides={})["standalone"])
    assert sections == [{"foodType": DESSERTS, "itemCount": 1,
                         "items": sections[0]["items"]}]
