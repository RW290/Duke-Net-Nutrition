from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import dishes, parsers
from app.cbord import CbordClient, CbordError

_DATE_FORMATS = ("%A, %B %d, %Y", "%B %d, %Y", "%m/%d/%Y", "%Y-%m-%d")


def parse_period_date(text):
    cleaned = " ".join((text or "").split())
    for fmt in _DATE_FORMATS:
        try:
            return dt.datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def collect_unit(client, unit, start, days):
    panels = client.select_unit(unit["id"])
    periods = parsers.parse_menu_periods(panels["menuPanelHtml"])
    menus = []
    if not periods:
        if panels["itemPanelHtml"].strip():
            menu = parsers.parse_menu(panels["itemPanelHtml"])
            menus.append({"date": "direct", "period": "Current menu",
                          "categories": menu["categories"]})
        return menus
    end = start + dt.timedelta(days=days)
    for period in periods:
        when = parse_period_date(period.get("date"))
        if when is not None and not (start <= when < end):
            continue
        try:
            html = client.select_menu(period["menuOid"], unit_oid=unit["id"])
        except CbordError as exc:
            menus.append({"date": str(when or period.get("date")),
                          "period": period["name"], "error": str(exc),
                          "categories": []})
            continue
        menus.append({"date": str(when or period.get("date")),
                      "period": period["name"],
                      "categories": parsers.parse_menu(html)["categories"]})
    return menus


def merge_categories(menus):
    merged = {}
    for menu in menus:
        for cat in menu["categories"]:
            cid = str(cat.get("categoryId"))
            entry = merged.setdefault(cid, {
                "categoryId": cid, "header": cat.get("header", ""),
                "items": {}, "dates": set(), "periods": set()})
            entry["dates"].add(menu["date"])
            entry["periods"].add(menu["period"])
            for item in cat.get("items", []):
                entry["items"].setdefault(item["name"], item.get("servingSizeText"))
    return list(merged.values())


def matcher_result(menus, unit_name, overrides, standalone_units):
    placed = {}
    for menu in menus:
        grouped = dishes.group_categories(menu["categories"], overrides,
                                          unit_name=unit_name,
                                          standalone_units=standalone_units)
        for dish in grouped["dishes"]:
            for section in dish["sections"]:
                placed.setdefault(str(section["categoryId"]), set()).add(dish["dishName"])
    return placed


def status_for(cid, overrides, placed, unit_is_standalone):
    if unit_is_standalone:
        return "standalone (whole venue pinned)"
    if cid in overrides:
        dish = overrides[cid]
        return f"mapped -> {dish}" if dish else "pinned standalone"
    auto = sorted(placed.get(cid, []))
    if auto:
        return f"unmapped (matcher groups it into: {', '.join(auto)})"
    return "unmapped (standalone)"


def main():
    ap = argparse.ArgumentParser(
        description="Audit Duke's live menus against app/dish_overrides.json.")
    ap.add_argument("--days", type=int, default=7,
                    help="how many days ahead to check, starting today")
    ap.add_argument("--json", dest="json_path",
                    help="also write the full audit, with item names, to this file")
    ap.add_argument("--items", action="store_true",
                    help="print every item name under its category")
    args = ap.parse_args()

    client = CbordClient()
    overrides = dishes.load_overrides()
    standalone_units = dishes.load_standalone_units()
    units = parsers.parse_units(client.get_landing_html())
    start = dt.date.today()

    seen_ids = set()
    unreachable = []
    report = []
    for unit in units:
        try:
            menus = collect_unit(client, unit, start, args.days)
        except Exception as exc:
            unreachable.append(f"{unit['name']}: {exc}")
            continue
        dates = sorted({m["date"] for m in menus})
        cats = merge_categories(menus)
        seen_ids.update(c["categoryId"] for c in cats)
        unit_is_standalone = dishes._venue_key(unit["name"]) in standalone_units
        placed = matcher_result(menus, unit["name"], overrides, standalone_units)

        print(f"\n=== {unit['name']} (unit {unit['id']}) ===")
        if not menus:
            print("  no menus in the window (closed, or nothing published)")
        else:
            print(f"  dates checked: {', '.join(dates)} "
                  f"({len(menus)} menu{'s' if len(menus) != 1 else ''})")
        for menu in menus:
            if menu.get("error"):
                print(f"  ! {menu['date']} {menu['period']}: {menu['error']}")
        unit_rows = []
        for cat in cats:
            status = status_for(cat["categoryId"], overrides, placed, unit_is_standalone)
            print(f"  {cat['categoryId']:>6}  {cat['header']:<62} "
                  f"{len(cat['items']):>3} items  {status}")
            if args.items:
                for name, serving in cat["items"].items():
                    print(f"            - {name} [{serving or '-'}]")
            unit_rows.append({
                "categoryId": cat["categoryId"], "header": cat["header"],
                "itemCount": len(cat["items"]), "status": status,
                "dates": sorted(cat["dates"]), "periods": sorted(cat["periods"]),
                "items": [{"name": n, "servingSizeText": s}
                          for n, s in cat["items"].items()]})
        report.append({"unit": unit["name"], "unitId": unit["id"],
                       "datesChecked": dates, "menuCount": len(menus),
                       "categories": unit_rows})

    dead = sorted((cid for cid in overrides if cid not in seen_ids), key=int)
    print("\n=== Override ids not found on any menu checked ===")
    if dead:
        for cid in dead:
            print(f"  {cid:>6}  was: {overrides[cid] or 'pinned standalone'}")
    else:
        print("  none")
    silent = [r["unit"] for r in report if not r["menuCount"]]
    if dead and silent:
        print(f"\n  {len(silent)} venues published no menu in the window, so ids that "
              f"belong to them look dead here without being dead:")
        print(f"  {', '.join(silent)}")
    if unreachable:
        print("\n=== Unreachable venues (their override ids are NOT proven dead) ===")
        for line in unreachable:
            print(f"  {line}")

    if args.json_path:
        with open(args.json_path, "w") as f:
            json.dump({"generatedAt": dt.datetime.now().isoformat(timespec="seconds"),
                       "days": args.days, "units": report,
                       "deadOverrideIds": dead, "venuesWithNoMenus": silent,
                       "unreachable": unreachable},
                      f, indent=1)
        print(f"\nwrote {args.json_path}")


if __name__ == "__main__":
    main()
