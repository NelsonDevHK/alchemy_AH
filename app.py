from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from catalog import HOUSE_NAMES, TRANSLATIONS, recipe_ingredients, tracked_recipe_outputs
from db import connection, execute, init_db
from icon_cache import ICON_DIR
from recipe_catalog import CATALOG_PATH


ROOT = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Forever Market", lifespan=lifespan)
def iso(value: datetime | str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc).isoformat()


@app.get("/healthz")
def health() -> dict:
    with connection() as db:
        execute(db, "SELECT 1")
    return {"status": "ok"}


@app.get("/api/houses")
def houses() -> list[dict]:
    with connection() as db:
        records = execute(db, "SELECT * FROM houses ORDER BY house_id").fetchall()
        return [
            {"key": record["key"], "house_id": record["house_id"], "name": record["name"],
             "ruleset": HOUSE_NAMES.get(record["house_id"], ("Unknown", record["name"]))[0],
             "faction": HOUSE_NAMES.get(record["house_id"], ("Unknown", record["name"]))[1]}
            for record in records
        ]


@app.get("/api/market")
def market(house: int, q: str = Query(default="", max_length=100), category: str = "") -> dict:
    try:
        ingredients = recipe_ingredients()
        outputs = tracked_recipe_outputs()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, f"Recipe ingredients unavailable: {exc}") from exc
    with connection() as db:
        selected_house = execute(db, "SELECT * FROM houses WHERE key = ?", (house,)).fetchone()
        if selected_house is None:
            raise HTTPException(404, "House has not been collected")
        entries = execute(db, """SELECT i.id, i.name, i.category, i.vendor_sell, o.observed_at,
            o.min_unit, o.median_unit, o.quantity, o.listings, o.sold_per_day, o.change_pct
            FROM items i
            JOIN market_presence p ON p.item_id=i.id AND p.house_key=?
            JOIN observations o ON o.item_id=i.id AND o.house_key=p.house_key
            WHERE p.seen_at=? AND o.id=(
                SELECT o2.id FROM observations o2 WHERE o2.house_key=p.house_key AND o2.item_id=i.id
                ORDER BY o2.observed_at DESC, o2.id DESC LIMIT 1)
            ORDER BY i.name""", (house, selected_house["snapshot_at"])).fetchall()
        rows = []
        for item in entries:
            zh = TRANSLATIONS.get(item["id"])
            rows.append({
                "id": item["id"], "name": item["name"], "name_zh": zh, "category": item["category"],
                "vendor_sell": item["vendor_sell"], "observed_at": iso(item["observed_at"]),
                "min_unit": item["min_unit"], "median_unit": item["median_unit"],
                "quantity": item["quantity"], "listings": item["listings"],
                "sold_per_day": item["sold_per_day"], "change_pct": item["change_pct"],
                "is_ingredient": item["id"] in ingredients, "unavailable": False,
            })
        present = {row["id"] for row in rows}
        for item_id, ingredient in ingredients.items():
            if item_id not in present:
                rows.append({**ingredient, "category": "ingredient", "vendor_sell": None,
                             "observed_at": None, "min_unit": None, "median_unit": None,
                             "quantity": None, "listings": None, "sold_per_day": None, "change_pct": None,
                             "is_ingredient": True, "unavailable": True})
        for item_id, product in outputs.items():
            if item_id not in present and item_id not in ingredients:
                rows.append({**product, "category": "product", "vendor_sell": None,
                             "observed_at": None, "min_unit": None, "median_unit": None,
                             "quantity": None, "listings": None, "sold_per_day": None, "change_pct": None,
                             "is_ingredient": False, "unavailable": True})
        term = q.strip().casefold()
        rows = [item for item in rows
                if (not category or (item["is_ingredient"] if category == "ingredients" else item["category"] == category))
                and (not term or term in item["name"].casefold() or
                     term in (item["name_zh"] or "").casefold() or term == str(item["id"]))]
        rows.sort(key=lambda item: item["name"].casefold())
        run = execute(db, """SELECT * FROM collection_runs WHERE house_key=?
                      ORDER BY finished_at DESC, id DESC LIMIT 1""", (house,)).fetchone()
        return {"items": rows, "snapshot_at": iso(selected_house["snapshot_at"]), "last_run": None if run is None else {
            "at": iso(run["finished_at"]), "status": run["status"], "message": run["message"]}}


@app.get("/api/history/{house}/{item_id}")
def history(house: int, item_id: int, days: int = Query(default=30, ge=1, le=365)) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    with connection() as db:
        observations = execute(db, """SELECT observed_at, min_unit, mean_unit FROM observations
            WHERE house_key=? AND item_id=? AND observed_at>=?
            AND (min_unit IS NOT NULL OR mean_unit IS NOT NULL)
            ORDER BY observed_at""", (house, item_id, cutoff.isoformat())).fetchall()
    daily: dict[str, list[int]] = defaultdict(list)
    hourly: dict[str, list[int]] = defaultdict(list)
    points = []
    for obs in observations:
        timestamp = iso(obs["observed_at"])
        if timestamp is None:
            continue
        if obs["min_unit"] is not None:
            daily[timestamp[:10]].append(obs["min_unit"])
            hourly[timestamp[:13] + ":00:00+00:00"].append(obs["min_unit"])
        points.append({"time": timestamp, "price": obs["min_unit"], "mean": obs["mean_unit"]})
    candles = [{"date": date, "open": values[0], "high": max(values), "low": min(values),
                "close": values[-1], "samples": len(values)} for date, values in daily.items()]
    hourly_candles = [{"time": hour, "open": values[0], "high": max(values), "low": min(values),
                       "close": values[-1], "samples": len(values)} for hour, values in hourly.items()]
    return {"points": points, "candles": candles, "hourly_candles": hourly_candles}


@app.get("/api/items/{item_id}")
def item_details(item_id: int) -> dict:
    with connection() as db:
        item = execute(db, "SELECT id, name, category, vendor_sell FROM items WHERE id=?", (item_id,)).fetchone()
        if item is None:
            raise HTTPException(404, "Item not found")
        return {"id": item["id"], "name": item["name"], "name_zh": TRANSLATIONS.get(item["id"]),
                "category": item["category"], "vendor_sell": item["vendor_sell"]}


@app.get("/api/icons")
def cached_icons() -> list[int]:
    if not ICON_DIR.exists():
        return []
    return sorted(int(path.stem) for path in ICON_DIR.glob("*.jpg")
                  if path.is_file() and path.stem.isascii() and path.stem.isdecimal() and int(path.stem) > 0)


@app.get("/api/recipes")
def recipe_catalog() -> FileResponse:
    if not CATALOG_PATH.is_file():
        raise HTTPException(503, "Recipe catalog is missing; run recipe_catalog.py")
    return FileResponse(CATALOG_PATH, media_type="application/json; charset=utf-8", headers={"Cache-Control": "no-cache"})


@app.get("/api/icons/{item_id}")
def cached_icon(item_id: int) -> FileResponse:
    if item_id <= 0:
        raise HTTPException(422, "Item ID must be positive")
    path = ICON_DIR / f"{item_id}.jpg"
    if not path.is_file():
        raise HTTPException(404, "Icon is not cached")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/api/deposit")
def deposit(item_id: int, quantity: int = Query(ge=1, le=1000000), hours: int = 2,
            faction: str = "Alliance") -> dict:
    if hours not in (2, 8, 24) or faction not in ("Alliance", "Horde"):
        raise HTTPException(400, "Only 2, 8 or 24 hours on Alliance/Horde houses are supported")
    with connection() as db:
        item = execute(db, "SELECT vendor_sell FROM items WHERE id=?", (item_id,)).fetchone()
        if item is None:
            raise HTTPException(404, "Item not found")
        if item["vendor_sell"] is None:
            raise HTTPException(422, "Vendor sell price is unavailable")
        rate = {2: 5, 8: 20, 24: 60}[hours]
        amount = max(1, item["vendor_sell"] * quantity * rate // 100)
        return {"deposit": amount, "vendor_sell": item["vendor_sell"], "rate_percent": rate,
                "estimated": True, "rounding": "floor; not yet verified in-game"}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/history", include_in_schema=False)
def history_page() -> FileResponse:
    return FileResponse(ROOT / "static" / "history.html")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    return FileResponse(ROOT / "static" / "favicon.ico", media_type="image/x-icon")


@app.get("/assets/{filename}", include_in_schema=False)
def assets(filename: str) -> FileResponse:
    if filename not in ("app.js", "history.js", "common.js", "style.css", "favicon.svg", "Cinzel.ttf", "Cinzel-OFL.txt"):
        raise HTTPException(404, "Not found")
    headers = {"Cache-Control": "no-cache"} if filename in ("app.js", "history.js") else None
    return FileResponse(ROOT / "static" / filename, headers=headers)
