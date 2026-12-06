<div align="center">
  <h1>Duke NetNutrition API</h1>
  <h3>Log what you eat at Duke's dining halls, with accurate macros.</h3>
  <p>A small backend that reads Duke's NetNutrition menus and turns them into clean JSON: calories, protein, fat and carbs, down to a fraction of a serving.</p>
  <p>
    <a href="https://duke-nutrition-tracker.replit.app">Try the app</a> ·
    <a href="#what-you-can-do">What you can do</a> ·
    <a href="#get-started">Get started</a> ·
    <a href="#documentation">Docs</a>
  </p>
</div>

## What you can do

- **Browse every dining hall's menu.** The list of halls is read from the live site, so a new place shows up on its own.
- **Get the macros for any item**, scaled to the amount you ate, including fractions of a serving.
- **Build your own dish.** Pick the components of a bowl or a plate, and each one is scaled and added up.
- **Keep a food log** by day, per NetID. A logged meal keeps its total even when Duke's menu changes.
- **Enter a meal by hand** when a place isn't on NetNutrition.

## How it's built

Python and FastAPI. It walks Duke's NetNutrition site the way a browser does, parses the pages, and caches menus and labels in SQLite. No API keys and no paid services.

## Get started

The app that uses this API is live at [duke-nutrition-tracker.replit.app](https://duke-nutrition-tracker.replit.app).

To run the API yourself:

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8799
pytest
```

## Documentation

| Need | Start here |
|---|---|
| Every route, to try in the browser | `/docs` on a running server, for example `http://localhost:8799/docs` |
| The API's resources and shapes | [API_STRUCTURE.md](API_STRUCTURE.md) |
| Running on Replit | [replit.md](replit.md) · [Dockerfile](Dockerfile) |
| Hand-edited dish groupings | [app/dish_overrides.json](app/dish_overrides.json) |

The design notes (the NetNutrition requests as captured, why each choice was made, how dishes and food types are worked out, and deployment troubleshooting) are kept in my project log, outside this repository.
