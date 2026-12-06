# Duke NetNutrition API

A personal REST backend that scrapes Duke's CBORD **NetNutrition** system so a
separate frontend (built elsewhere, e.g. Replit) can log dining-hall food and
get accurate macros — including fractional portions.

**Live frontend:** https://duke-nutrition-tracker.replit.app

Surfaced macros: **Calories, Protein, Fat, Carbs** (the full label is parsed
internally but responses project down to these four).

## How it works

- **Duke's NetNutrition site is a session, and its steps are ordered**: pick
  a dining hall, then a menu, then an item's nutrition label. The backend
  remembers which hall each menu belongs to, and when a step fails it
  selects the hall again and retries.
- **Dining halls are never hardcoded.** The list is read from the live site,
  so a new place shows up on its own. A place NetNutrition doesn't cover
  comes back as `found: false`, and the client offers manual entry.
- **A custom dish is summed here.** Duke has no build-your-own endpoint, so
  each component is scaled by its own quantity and added up
  (`POST /meals/compute`). A value Duke marks `NA` is never counted as 0: it
  is listed in the total's `incomplete` array.
- **Item ids change every day.** Use the `detailOid` from the menu you just
  fetched and never store one for tomorrow; store the item's name instead. A
  known stale id returns `410` with `error: "stale_detail_oid"`.
- **Logging freezes the total.** A logged meal keeps its components and the
  total computed at that moment, so it never changes when Duke's menu does.
- **Logs are per NetID**, sent in the `X-Duke-NetID` header on every `/log`
  request. This identifies a person; it does not authenticate them. Without
  the header, requests share an `anonymous` log.
- **Serving size and grams** come with every item. Grams are taken from the
  label or converted from a weight in the serving text, and stay `null` for
  a count or a volume; a weight is never guessed.
- **Items are grouped** into buildable dishes by their category headers, and
  each standalone item gets a food type. `app/dish_overrides.json` is a
  hand-editable map that always wins.
- **Menus and labels are cached in SQLite** (6 hours for menus and halls, 12
  for labels), so the cache survives a restart. A weekly job on Monday at
  4am campus time clears menu data and re-pulls the lineup.

The design notes (the CBORD requests as captured, why each of these choices
was made, how dishes and food types are worked out, what happens when Duke
renumbers its dining halls, and deployment troubleshooting) are kept in my
project log, outside this repository.

## Our REST API

Interactive docs at **`/docs`** (Swagger UI) once running.

```
GET    /health
GET    /units                          live dining units (never hardcoded)
GET    /units/lookup?name=             resolve a place; found=false → manual entry
GET    /units/{unitId}/menus           meal periods (`periods`) or `directItems`
GET    /units/{unitId}/dishes          dish grouping (single-period units)
GET    /menus/{menuOid}/items          full menu: categories + items
GET    /menus/{menuOid}/dishes         categories clustered into buildable dishes
GET    /dish-overrides                 the manual grouping overrides in effect
GET    /items/{detailOid}/nutrition    base macros; ?menuOid= or ?unitId=
POST   /items/{detailOid}/scale        {quantity, menuOid|unitId} → scaled macros
POST   /meals/compute                  scale N components + sum → running total
POST   /log                            save a LogEntry (components + frozen total)
GET    /log?date=                      past entries + dayTotal
DELETE /log/{entryId}
POST   /admin/refresh?audit=           re-pull the lineup; ?audit=true re-sorts dishes
POST   /cache/clear?prefix=            force a live refetch
```

Add `?refresh=true` to any menu/unit GET to bypass the cache.

## Run

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8799
pytest                       # parser tests run against real captured fixtures
```

## Layout

```
app/
  cbord.py            session wrapper: stateful chain, expiry recovery
  parsers.py          HTML → normalized macros (units, menus, periods, labels)
  scaling.py          fractional scaling + multi-component summing
  dishes.py           category-header clustering into buildable dishes
  subcategorize.py    food type for each standalone item
  dish_overrides.json hand-editable grouping overrides
  db.py               SQLite cache + food log
  main.py             FastAPI routes
scripts/
  audit_menus.py      live audit of every hall's categories against the overrides
tests/
  fixtures/           real captured NetNutrition responses (HTML + JSON envelopes)
  test_parsers.py  test_cbord_session.py
  test_store_and_sum.py  test_dishes.py
  test_serving.py  test_food_types.py
```

## Deploying on Replit

Use the included `Dockerfile`, or configure the Replit run command as:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

Attach persistent storage and set `DUKE_NUTRITION_DB` to its SQLite path so
food logs survive restarts. This needs a **Reserved VM** deployment — Autoscale
has no persistent disk, so the log resets on every restart. Replit's public URL
is the API base URL for the frontend; the interactive docs are at `/docs`.

**CORS** is enabled (default `*`) so the Replit frontend can call this API.
Set `ALLOWED_ORIGINS` to the deployed frontend's address to restrict it.

If every route fails, `/health` included, the app failed to start: read the
deploy log. `/health` answers `degraded`, with the reason, when the database
path is not on mounted storage.

## Status

Complete: session wrapper, HTML parsing, dish grouping, fractional scaling,
multi-component meals, caching, SQLite log, and manual-entry fallback.
**218 tests pass**, verified end-to-end against live NetNutrition in production.

**No API keys, no paid services** — the whole thing runs on free infrastructure.
