from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from catalog import HOUSE_NAMES, TRANSLATIONS, recipe_ingredients, tracked_recipe_outputs
from db import connection, execute, init_db
from icon_cache import ICON_DIR
from recipe_catalog import CATALOG_PATH
from refresh import request_refresh, status as refresh_status


ROOT = Path(__file__).resolve().parent
PACIFIC = ZoneInfo("America/Los_Angeles")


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


def pacific_day_bounds(now: datetime) -> tuple[datetime, datetime, datetime]:
    day = now.astimezone(PACIFIC).date()
    bounds = [datetime.combine(day + timedelta(days=offset), time.min, tzinfo=PACIFIC).astimezone(timezone.utc)
              for offset in (-1, 0, 1)]
    return bounds[0], bounds[1], bounds[2]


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


@app.get("/api/refresh/{house}")
def get_refresh_status(house: int) -> dict:
    with connection() as db:
        if execute(db, "SELECT key FROM houses WHERE key=?", (house,)).fetchone() is None:
            raise HTTPException(404, "House has not been collected")
    return refresh_status(house)


@app.post("/api/refresh/{house}", status_code=202)
def refresh_market(house: int, x_requested_with: str | None = Header(default=None)) -> dict:
    if x_requested_with != "XMLHttpRequest":
        raise HTTPException(403, "Refresh must be requested from the dashboard")
    get_refresh_status(house)
    if request_refresh(house):
        return {"status": "queued"}
    state = refresh_status(house)
    if not state["online"]:
        raise HTTPException(503, "Collector is offline. Start collector.py --loop.")
    if state["running"] or state["pending"]:
        raise HTTPException(409, "A refresh is already in progress")
    if state["retry_after"]:
        raise HTTPException(429, f"Try again in {state['retry_after']} seconds",
                            headers={"Retry-After": str(state["retry_after"])})
    raise HTTPException(409, "Refresh is unavailable; try again")


@app.get("/api/market")
def market(house: int, q: str = Query(default="", max_length=100), category: str = "") -> dict:
    try:
        ingredients = recipe_ingredients()
        outputs = tracked_recipe_outputs()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(503, f"Recipe ingredients unavailable: {exc}") from exc
    yesterday, today, tomorrow = pacific_day_bounds(datetime.now(timezone.utc))
    with connection() as db:
        selected_house = execute(db, "SELECT * FROM houses WHERE key = ?", (house,)).fetchone()
        if selected_house is None:
            raise HTTPException(404, "House has not been collected")
        entries = execute(db, """SELECT i.id, i.name, i.category, i.vendor_sell, o.observed_at, p.current_at,
            o.min_unit, o.median_unit, o.mean_unit, o.market_value, o.quantity, o.listings, o.sold_per_day,
            COALESCE(
                (SELECT prior.min_unit FROM observations prior
                 WHERE prior.house_key=p.house_key AND prior.item_id=i.id
                   AND prior.observed_at>=? AND prior.observed_at<? AND prior.min_unit IS NOT NULL
                 ORDER BY prior.observed_at DESC, prior.id DESC LIMIT 1),
                (SELECT opening.min_unit FROM observations opening
                 WHERE opening.house_key=p.house_key AND opening.item_id=i.id
                   AND opening.observed_at>=? AND opening.observed_at<? AND opening.min_unit IS NOT NULL
                 ORDER BY opening.observed_at, opening.id LIMIT 1)
            ) AS baseline_unit
            FROM items i
            JOIN market_presence p ON p.item_id=i.id AND p.house_key=?
            JOIN observations o ON o.item_id=i.id AND o.house_key=p.house_key
            WHERE p.seen_at=? AND ((? IS NULL AND p.batch_id IS NULL) OR p.batch_id=?) AND o.id=(
                SELECT o2.id FROM observations o2 WHERE o2.house_key=p.house_key AND o2.item_id=i.id
                AND (p.current_at IS NULL OR o2.observed_at=p.current_at)
                ORDER BY o2.observed_at DESC, o2.id DESC LIMIT 1)
            ORDER BY i.name""", (yesterday.isoformat(), today.isoformat(), today.isoformat(),
                                  tomorrow.isoformat(), house, selected_house["snapshot_at"],
                                  selected_house["batch_id"], selected_house["batch_id"])).fetchall()
        rows = []
        recipe_prices = {}
        snapshot_at = iso(selected_house["snapshot_at"])
        direct = selected_house["batch_id"] is not None
        snapshot_is_today = snapshot_at is not None and today <= datetime.fromisoformat(snapshot_at) < tomorrow
        for item in entries:
            is_current = iso(item["observed_at"]) == (iso(item["current_at"]) if item["current_at"] else snapshot_at)
            if is_current and item["min_unit"] is not None:
                recipe_prices[str(item["id"])] = item["min_unit"]
            if item["category"] == "product" and item["id"] not in outputs and item["id"] not in ingredients:
                continue
            zh = TRANSLATIONS.get(item["id"])
            baseline = item["baseline_unit"]
            change_pct = None
            if (snapshot_is_today and is_current
                    and item["min_unit"] is not None and baseline is not None and baseline > 0):
                change_pct = (item["min_unit"] - baseline) * 100 / baseline
            rows.append({
                "id": item["id"], "name": item["name"], "name_zh": zh, "category": item["category"],
                "vendor_sell": item["vendor_sell"], "observed_at": iso(item["observed_at"]),
                "min_unit": item["min_unit"], "median_unit": item["median_unit"], "mean_unit": item["mean_unit"],
                "market_value": None if direct else item["market_value"],
                "quantity": item["quantity"], "listings": item["listings"],
                "sold_per_day": None if direct else item["sold_per_day"], "change_pct": change_pct,
                "is_ingredient": item["id"] in ingredients, "unavailable": False,
            })
        present = {row["id"] for row in rows}
        for item_id, ingredient in ingredients.items():
            if item_id not in present:
                rows.append({**ingredient, "category": "ingredient", "vendor_sell": None,
                             "observed_at": None, "min_unit": None, "median_unit": None, "mean_unit": None, "market_value": None,
                             "quantity": None, "listings": None, "sold_per_day": None, "change_pct": None,
                             "is_ingredient": True, "unavailable": True})
        for item_id, product in outputs.items():
            if item_id not in present and item_id not in ingredients:
                rows.append({**product, "category": "product", "vendor_sell": None,
                             "observed_at": None, "min_unit": None, "median_unit": None, "mean_unit": None, "market_value": None,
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
        message = None if run is None else run["message"]
        if message:
            message = message.splitlines()[0]
            if message.startswith(("Server error '", "Client error '")):
                message = message.split(" for url ", 1)[0]
        return {"items": rows, "recipe_prices": recipe_prices, "snapshot_at": snapshot_at,
                "last_run": None if run is None else {
                    "at": iso(run["finished_at"]), "status": run["status"], "message": message}}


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
