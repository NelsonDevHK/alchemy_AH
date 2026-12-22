import argparse
import logging
import os
import threading
import time
import uuid
from datetime import datetime, timezone

import httpx
from catalog import category, recipe_ingredients, recipe_outputs
from blizzard import BlizzardProvider, fetch_blizzard_market
from db import connection, execute, init_db
from refresh import assert_owner, begin_collection, finish_collection, heartbeat, release


log = logging.getLogger("collector")
BASE_URL = "https://forever-ah.com"
PAGE_SIZE = 200


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Provider timestamp has no timezone")
    return parsed.astimezone(timezone.utc)


class Provider:
    def __init__(self) -> None:
        self.client = httpx.Client(base_url=BASE_URL, timeout=30, headers={"User-Agent": "WoWAHMarketDashboard/1.0"})
        self.next_request = 0.0

    def request(self, path: str, params: dict | None = None) -> httpx.Response:
        time.sleep(max(0, self.next_request - time.monotonic()))
        self.next_request = time.monotonic() + 1.1
        response = self.client.get(path, params=params)
        response.raise_for_status()
        return response

    def get(self, path: str, params: dict) -> dict:
        return self.request(path, params).json()

    def close(self) -> None:
        self.client.close()


def fetch_market(provider: Provider, house_key: int, tracked_ids: set[int]) -> tuple[dict, list[dict]]:
    rows = []
    house = None
    snapshot = None
    for item_class in (0, 7):
        offset = 0
        while True:
            data = provider.get(
                f"/v1/houses/{house_key}/market",
                {"class": item_class, "limit": PAGE_SIZE, "offset": offset},
            )
            if data["house"]["region"] != "us" or data["house"]["house_type"] != "real":
                raise ValueError(f"House {house_key} is not a US individual house")
            if house is None:
                house = data["house"]
                snapshot = data["as_of"]
            if data["as_of"] != snapshot or data["house"]["house_key"] != house_key:
                raise ValueError("Provider snapshot changed during pagination; retry next run")
            page = data["rows"]
            for entry in page:
                item = entry["item"]
                if category(item) is None:
                    continue
                current = entry.get("current")
                if item["item_id"] in tracked_ids and (
                        not current or parse_time(current["ts"]) != parse_time(snapshot)):
                    continue
                rows.append(entry)
            offset += len(page)
            if offset >= data["total"]:
                break
            if not page:
                raise ValueError("Provider returned an incomplete market page")
    if house is None or not snapshot:
        raise ValueError("Provider returned no market snapshot timestamp")
    seen = {entry["item"]["item_id"] for entry in rows}
    ids = sorted(tracked_ids - seen)
    for start in range(0, len(ids), 100):
        batch = set(ids[start:start + 100])
        offset = 0
        total = None
        while True:
            data = provider.get(f"/v1/houses/{house_key}/market",
                                {"ids": ",".join(map(str, sorted(batch))), "limit": PAGE_SIZE, "offset": offset})
            if (data["house"]["region"] != "us" or data["house"]["house_type"] != "real" or
                    data["house"]["house_key"] != house_key or data["as_of"] != snapshot):
                raise ValueError("Provider returned an inconsistent tracked-item snapshot")
            page = data["rows"]
            page_total = data["total"]
            if (not isinstance(page, list) or not isinstance(page_total, int) or isinstance(page_total, bool) or
                    page_total < 0 or (total is not None and total != page_total) or
                    offset + len(page) > page_total or (not page and offset < page_total)):
                raise ValueError("Provider returned an incomplete tracked-item page")
            total = page_total
            for entry in page:
                item_id = entry["item"]["item_id"]
                if item_id not in batch or item_id in seen:
                    raise ValueError("Provider returned a duplicate or unexpected tracked item")
                seen.add(item_id)
                current = entry.get("current")
                if current and parse_time(current["ts"]) == parse_time(snapshot):
                    rows.append(entry)
            offset += len(page)
            if offset == total:
                break
    house["_snapshot"] = snapshot
    return house, rows


def save_market(house: dict, rows: list[dict], ingredient_ids: set[int] | None = None,
                output_ids: set[int] | None = None, owner: str | None = None) -> int:
    inserted = 0
    with connection() as db:
        house_key = house["house_key"]
        if owner is not None:
            assert_owner(db, house_key, owner)
        snapshot_at = parse_time(house["_snapshot"]).isoformat()
        direct = house.get("_current_per_item", False)
        batch_id = uuid.uuid4().hex if direct else None
        previous = execute(db, "SELECT snapshot_at FROM houses WHERE key=?", (house_key,)).fetchone()
        if direct and previous and parse_time(previous["snapshot_at"]) > parse_time(snapshot_at):
            raise ValueError("Blizzard snapshot is older than the saved market snapshot")
        execute(db, """INSERT INTO houses (key, house_id, name, snapshot_at, batch_id) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (key) DO UPDATE SET house_id=excluded.house_id,
            name=excluded.name, snapshot_at=excluded.snapshot_at, batch_id=excluded.batch_id""",
            (house_key, house["house_id"], house["name"], snapshot_at, batch_id))
        for entry in rows:
            raw = entry["item"]
            current = entry.get("current")
            item_category = raw.get("_category") if direct else category(raw)
            item_category = item_category or (
                "ingredient" if ingredient_ids is not None and raw["item_id"] in ingredient_ids else
                "product" if output_ids is not None and raw["item_id"] in output_ids else None)
            if not current or item_category is None:
                continue
            item_id = raw["item_id"]
            execute(db, """INSERT INTO items (id, name, category, vendor_sell) VALUES (?, ?, ?, ?)
                ON CONFLICT (id) DO UPDATE SET name=excluded.name, category=excluded.category,
                vendor_sell=excluded.vendor_sell""", (item_id, raw["name"], item_category, raw.get("sell_price")))
            observed = parse_time(current["ts"]).isoformat()
            execute(db, """INSERT INTO market_presence (house_key, item_id, seen_at, current_at, batch_id)
                VALUES (?, ?, ?, ?, ?) ON CONFLICT (house_key, item_id) DO UPDATE SET
                seen_at=excluded.seen_at, current_at=excluded.current_at, batch_id=excluded.batch_id""",
                (house_key, item_id, snapshot_at, observed if direct else None, batch_id))
            stats = entry.get("stats") or {}
            cursor = execute(db, """INSERT INTO observations
                (house_key, item_id, observed_at, min_unit, median_unit, mean_unit, market_value, quantity, listings, sold_per_day, change_pct)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (house_key, item_id, observed_at) DO NOTHING""",
                (house_key, item_id, observed, current.get("min_unit"), current.get("median_unit"),
                 current.get("mean_unit"), stats.get("market_value"), current.get("quantity"), current.get("listings"),
                 stats.get("sold_per_day"), entry.get("median_change_pct")))
            inserted += cursor.rowcount
            if cursor.rowcount == 0 and direct:
                old = execute(db, """SELECT min_unit, median_unit, mean_unit, quantity, listings FROM observations
                    WHERE house_key=? AND item_id=? AND observed_at=?""", (house_key, item_id, observed)).fetchone()
                if any(old[field] is not None and current.get(field) is not None and old[field] != current[field]
                       for field in ("min_unit", "median_unit", "mean_unit", "quantity", "listings")):
                    raise ValueError(f"Existing observation conflicts with Blizzard data for item {item_id}")
            if cursor.rowcount == 0 and current.get("mean_unit") is not None:
                execute(db, """UPDATE observations SET mean_unit=?
                    WHERE house_key=? AND item_id=? AND observed_at=? AND mean_unit IS NULL""",
                    (current["mean_unit"], house_key, item_id, observed))
            if cursor.rowcount == 0 and stats.get("market_value") is not None:
                execute(db, """UPDATE observations SET market_value=?
                    WHERE house_key=? AND item_id=? AND observed_at=? AND market_value IS NULL""",
                    (stats["market_value"], house_key, item_id, observed))
        execute(db, "INSERT INTO collection_runs (house_key, finished_at, status) VALUES (?, ?, ?)",
                (house_key, datetime.now(timezone.utc).isoformat(), "ok"))
    return inserted


def collect_once(keys: list[int], owner: str | None = None, source: str = "forever") -> bool:
    provider = BlizzardProvider() if source == "blizzard" else Provider()
    ok = True
    try:
        for key in keys:
            try:
                ingredient_ids = set(recipe_ingredients())
                output_ids = set(recipe_outputs())
                if source == "blizzard":
                    house, rows = fetch_blizzard_market(provider, key)
                else:
                    house, rows = fetch_market(provider, key, ingredient_ids | output_ids)
                count = save_market(house, rows, ingredient_ids, output_ids, owner)
                log.info("House %s: snapshot %s; saved %s new observations from %s matching items",
                         key, house["_snapshot"], count, len(rows))
            except (httpx.HTTPError, OSError, ValueError, KeyError, TypeError) as exc:
                ok = False
                log.exception("House %s collection failed", key)
                with connection() as db:
                    execute(db, "INSERT INTO collection_runs (house_key, finished_at, status, message) VALUES (?, ?, ?, ?)",
                            (key, datetime.now(timezone.utc).isoformat(), "error", str(exc)[:500]))
    finally:
        provider.close()
    return ok


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Forever AH snapshots")
    parser.add_argument("--loop", action="store_true", help="Collect after expected provider updates and process refresh requests")
    parser.add_argument("--source", choices=("forever", "blizzard"), default="forever",
                        help="Price source (default: forever)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    keys = [int(value.strip()) for value in os.environ.get("HOUSE_KEYS", "2").split(",") if value.strip()]
    if not keys or any(key <= 0 for key in keys):
        raise ValueError("HOUSE_KEYS must contain positive provider house keys")
    if args.source == "blizzard" and keys != [2]:
        raise ValueError("Direct Blizzard collection supports only HOUSE_KEYS=2")
    init_db()
    if not args.loop:
        if not collect_once(keys, source=args.source):
            raise SystemExit(1)
        return
    run_loop(keys, source=args.source)


def run_loop(keys: list[int], source: str = "forever") -> None:
    owner = uuid.uuid4().hex
    heartbeat(keys, owner)
    stopped = threading.Event()

    def renew() -> None:
        while not stopped.wait(10):
            try:
                heartbeat(keys, owner)
            except Exception:
                log.exception("Collector heartbeat failed; stopping to avoid overlapping collectors")
                stopped.set()

    thread = threading.Thread(target=renew, daemon=True)
    thread.start()
    try:
        while not stopped.is_set():
            for key in keys:
                if stopped.is_set():
                    break
                if begin_collection(key, owner):
                    success = False
                    started = time.monotonic()
                    log.info("House %s: collection started (provider-synchronized schedule)", key)
                    try:
                        success = collect_once([key], owner, source) if source != "forever" else collect_once([key], owner)
                    finally:
                        finish_collection(key, owner, success)
                        log.info("House %s: collection %s in %.1f seconds", key,
                                 "completed" if success else "failed", time.monotonic() - started)
            stopped.wait(2)
        raise RuntimeError("Collector heartbeat stopped")
    finally:
        stopped.set()
        thread.join()
        release(keys, owner)


if __name__ == "__main__":
    main()
