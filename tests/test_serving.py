"""Serving-size tests. Serving texts are real ones captured from Duke's menus
by scripts/audit_menus.py on 2026-11-29; the two menu rows are trimmed copies
of live J.B.'s Roast & Chops rows."""
import os
import tempfile

import pytest

from app import parsers
from app.db import Store
from app.scaling import scale_macros, sum_macros

HERE = os.path.dirname(__file__)


def _fixture(name: str) -> str:
    with open(os.path.join(HERE, "fixtures", name)) as f:
        return f.read()


@pytest.mark.parametrize("text,grams", [
    ("4 oz Portion", 113.4),
    ("5 oz Portion", 141.7),
    (".5 oz Portion", 14.2),
    ("5.65 oz Portion", 160.2),
    ("1 oz Serving", 28.3),
    ("2 oz Ladle", 56.7),
    ("12 oz", 340.2),
    ("8 oz Portions", 226.8),
    ("1 Gram Portion", 1.0),
    ("1/2 oz Serving", 14.2),
    ("1 lb", 453.6),
    ("113 g", 113.0),
])
def test_weights_in_the_serving_text_convert_to_grams(text, grams):
    assert parsers.grams_from_serving_text(text) == grams


@pytest.mark.parametrize("text", [
    "Sandwich", "Slice", "Scoop", "Large", "Small", "Each", "Portion",
    "1/2 Cup Serving", "2 Tablespoon Serving", "7 Dumpling Portion",
    "2 Egg Portion", "2 Slice Portion", "1/4 Chicken Portion", "3 Roll Portion",
    "Tablespoon", "Glass", "", None,
])
def test_counts_and_volumes_never_get_a_guessed_weight(text):
    assert parsers.grams_from_serving_text(text) is None


def test_label_grams_win_over_the_serving_text():
    label = parsers.parse_nutrition_label(_fixture("nutrition_edamame.html"))
    assert label["servingSizeText"] == "5 oz Portion (171g)"
    assert parsers.grams_from_serving_text(label["servingSizeText"]) == 141.7
    assert label["servingSizeGrams"] == 171.0
    assert label["servingSizeGramsSource"] == "label"
    macros = parsers.to_macros(label)
    assert macros["servingSizeGrams"] == 171.0
    assert macros["servingSizeGramsSource"] == "label"
    assert "dataWarning" not in macros


def test_label_without_stated_grams_falls_back_to_the_serving_text():
    html = _fixture("nutrition_edamame.html").replace("5 oz Portion&nbsp;(171g)", "5 oz Portion")
    label = parsers.parse_nutrition_label(html)
    assert label["servingSizeText"] == "5 oz Portion"
    assert label["servingSizeGrams"] == 141.7
    assert label["servingSizeGramsSource"] == "serving_text"


def test_label_with_a_count_serving_keeps_grams_null():
    html = _fixture("nutrition_edamame.html").replace("5 oz Portion&nbsp;(171g)", "Sandwich")
    label = parsers.parse_nutrition_label(html)
    assert label["servingSizeGrams"] is None
    assert label["servingSizeGramsSource"] is None
    assert parsers.to_macros(label)["servingSizeGrams"] is None


def test_serving_mismatch_warning_is_unchanged():
    bulk = {"name": "Yogurt Chips", "servingSizeText": "1 oz Portion (4536g)",
            "servingSizeGrams": 4536.0, "calories": 22680}
    warning = parsers.to_macros(bulk)["dataWarning"]
    assert warning["type"] == "serving_size_mismatch"
    assert warning["labelGrams"] == 4536.0
    assert warning["impliedGrams"] == 28.3
    assert warning["suggestedQuantity"] == round(28.3495 / 4536.0, 6)
    assert parsers.to_macros(bulk)["servingSizeGrams"] == 4536.0

    derived = parsers.with_serving_grams(
        {"name": "Fruit Cup", "servingSizeText": "8 oz Portion", "servingSizeGrams": None})
    assert parsers.detect_serving_mismatch(derived) is None


_ROW = """
<table><tr class="cbo_nn_itemGroupRow" onclick="toggleCourseItems(this, 477);">
<td><div>Carved To Order</div></td></tr>
<tr class="cbo_nn_itemPrimaryRow" data-categoryid="477"><td>
<button data-detailoid="303725213" type="button"></button></td>
<td><a onclick="javascript:NetNutrition.UI.getItemNutritionLabelOnClick(event,303725213);">London Broil</a></td>
<td class="align-middle"><select aria-label="Serving Size">
<option selected="selected" value="7341927">5 oz Portion</option>
<option value="7341999">8 oz Portion</option></select></td>
<td><select><option selected="selected" value="100">1</option><option value="200">2</option></select></td></tr>
<tr class="cbo_nn_itemAlternateRow" data-categoryid="477"><td>
<button data-detailoid="303725223" type="button"></button></td>
<td><a onclick="javascript:NetNutrition.UI.getItemNutritionLabelOnClick(event,303725223);">Beef Au Jus</a></td>
<td class="align-middle">2 oz Ladle</td><td></td></tr>
<tr class="cbo_nn_itemPrimaryRow" data-categoryid="477"><td>
<button data-detailoid="303725207" type="button"></button></td>
<td><a onclick="javascript:NetNutrition.UI.getItemNutritionLabelOnClick(event,303725207);">Grilled Salmon</a></td>
<td class="align-middle">Fillet</td><td></td></tr></table>
"""


def test_menu_rows_carry_serving_text_and_grams():
    items = parsers.parse_menu(_ROW)["categories"][0]["items"]
    broil, jus, salmon = items
    assert broil["servingSizeText"] == "5 oz Portion"
    assert broil["servingOptions"] == ["5 oz Portion", "8 oz Portion"]
    assert broil["servingSizeGrams"] == 141.7
    assert jus["servingSizeText"] == "2 oz Ladle"
    assert jus["servingSizeGrams"] == 56.7
    assert "servingOptions" not in jus
    assert salmon["servingSizeText"] == "Fillet"
    assert salmon["servingSizeGrams"] is None


def test_every_item_on_a_real_menu_has_both_serving_fields():
    menu = parsers.parse_menu(_fixture("menu_gyotaku.html"))
    items = [i for c in menu["categories"] for i in c["items"]]
    assert items
    assert all("servingSizeText" in i and "servingSizeGrams" in i for i in items)
    assert all(i["servingSizeGrams"] is None or i["servingSizeGrams"] > 0 for i in items)
    assert any(i["servingSizeGrams"] for i in items)


def test_scaling_reports_total_grams_without_touching_macros():
    base = {"name": "London Broil", "servingSizeText": "5 oz Portion (142g)",
            "servingSizeGrams": 142.0, "servingSizeGramsSource": "label",
            "calories": 250, "proteinG": 30, "totalFatG": 12, "totalCarbG": 0,
            "qualifiers": {}}
    scaled = scale_macros(base, 1.5)
    assert scaled["totalGrams"] == 213.0
    assert scaled["servingSizeGrams"] == 142.0
    assert scaled["servingSizeText"] == "5 oz Portion (142g)"
    assert scaled["calories"] == 375.0

    unknown = scale_macros({**base, "servingSizeGrams": None}, 2)
    assert unknown["totalGrams"] is None
    assert unknown["calories"] == 500
    assert "totalGrams" not in sum_macros([scaled, unknown])


def _swap_store(monkeypatch, tmp):
    import app.main as m
    store = Store(os.path.join(tmp, "t.sqlite3"))
    monkeypatch.setattr(m, "store", store)
    return m, store


def test_menu_responses_prefer_cached_label_grams(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        m, store = _swap_store(monkeypatch, tmp)
        store.cache_set("label:1", {"servingSizeText": "5 oz Portion (171g)",
                                    "servingSizeGrams": 171.0,
                                    "servingSizeGramsSource": "label"})
        store.cache_set("label:4", {"servingSizeText": "Sandwich",
                                    "servingSizeGrams": None})
        menu = {"categories": [{"categoryId": "9", "header": "Sides", "items": [
            {"detailOid": "1", "name": "Edamame", "servingSizeText": "5 oz Portion"},
            {"detailOid": "2", "name": "Fruit Cup", "servingSizeText": "8 oz Portion"},
            {"detailOid": "3", "name": "Banana", "servingSizeText": "Banana"},
            {"detailOid": "4", "name": "Club", "servingSizeText": "Sandwich"},
        ]}]}
        m._fill_serving_grams(menu)
        got = {i["name"]: (i["servingSizeGrams"], i["servingSizeGramsSource"])
               for i in menu["categories"][0]["items"]}
        assert got == {"Edamame": (171.0, "label"),
                       "Fruit Cup": (226.8, "serving_text"),
                       "Banana": (None, None),
                       "Club": (None, None)}
        store.close()


def test_logged_components_freeze_serving_text_and_grams(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        m, store = _swap_store(monkeypatch, tmp)
        store.upsert_menu_items([{"detailOid": "1", "unitId": "7", "menuOid": None,
                                  "name": "London Broil"}])
        store.cache_set("label:1", {
            "name": "London Broil", "servingSizeText": "5 oz Portion (142g)",
            "servingSizeGrams": 142.0, "servingSizeGramsSource": "label",
            "calories": 250, "proteinG": 30, "totalFatG": 12, "totalCarbG": 0,
            "qualifiers": {}})
        req = m.LogRequest(components=[
            m.Component(detailOid="1", unitId="7", quantity=1.5),
            m.Component(manualName="Prime Rib", quantity=2, calories=350,
                        servingSizeText="5 oz Portion", servingSizeGrams=142),
            m.Component(manualName="Apple", quantity=1, calories=95),
        ], timestamp="2026-11-29T12:00:00")
        m.create_log_entry(req, user_id="netid:test")

        store.cache_set("label:1", {"name": "London Broil",
                                    "servingSizeText": "8 oz Portion (227g)",
                                    "servingSizeGrams": 227.0, "calories": 400,
                                    "proteinG": 48, "totalFatG": 19, "totalCarbG": 0,
                                    "qualifiers": {}})
        entry = m.read_log(date="2026-11-29", user_id="netid:test")["entries"][0]
        broil, rib, apple = entry["components"]
        assert (broil["servingSizeText"], broil["servingSizeGrams"]) == (
            "5 oz Portion (142g)", 142.0)
        assert broil["totalGrams"] == 213.0
        assert (rib["servingSizeText"], rib["servingSizeGrams"]) == ("5 oz Portion", 142)
        assert rib["totalGrams"] == 284
        assert apple["servingSizeText"] is None
        assert apple["servingSizeGrams"] is None and apple["totalGrams"] is None
        assert entry["totalNutrition"]["calories"] == 375 + 700 + 95
        store.close()
