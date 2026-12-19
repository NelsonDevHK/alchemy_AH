import os
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import httpx
from fastapi.testclient import TestClient


TEMP = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(TEMP.name) / "test.db").replace("\\", "/")

from app import app  # noqa: E402
from catalog import category, tracked_recipe_outputs  # noqa: E402
from collector import fetch_market, save_market  # noqa: E402
from db import connection, execute, init_db  # noqa: E402
from icon_cache import preload, recipe_item_ids  # noqa: E402
from recipe_catalog import CATALOG_PATH, build_catalog, prepare_recipes, write_catalog  # noqa: E402


class MarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        now = datetime.now(timezone.utc)
        cls.house = {"house_key": 3, "house_id": 111, "name": "Alliance Auction House",
                     "_snapshot": now.isoformat()}
        cls.row = {
            "item": {"item_id": 13468, "name": "Black Lotus", "item_subclass": "Herb",
                     "item_class": "Trade Goods", "sell_price": 1000},
            "current": {"ts": (now - timedelta(hours=1)).isoformat(), "min_unit": 10000,
                        "median_unit": 12000, "quantity": 10, "listings": 3},
            "stats": {"sold_per_day": 4.5}, "median_change_pct": 2.5,
        }
        save_market(cls.house, [cls.row])
        vial = {
            "item": {"item_id": 3371, "name": "Empty Vial", "item_subclass": "Other",
                     "item_class": "Trade Goods", "sell_price": 1},
            "current": dict(cls.row["current"]), "stats": {},
        }
        save_market(cls.house, [vial])

    def test_collection_deduplicates_source_timestamp(self):
        self.assertEqual(save_market(self.house, [self.row]), 0)
        with connection() as db:
            self.assertEqual(execute(db, "SELECT COUNT(*) AS count FROM observations WHERE item_id=?", (13468,)).fetchone()["count"], 1)

    def test_collection_normalizes_equivalent_timestamps(self):
        row = dict(self.row)
        row["current"] = dict(self.row["current"])
        original = datetime.fromisoformat(row["current"]["ts"])
        row["current"]["ts"] = original.astimezone(timezone(timedelta(hours=8))).isoformat()
        self.assertEqual(save_market(self.house, [row]), 0)

    def test_existing_database_gains_mean_column_without_losing_observations(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "old.db"
            with closing(sqlite3.connect(path)) as old, old:
                old.execute("""CREATE TABLE observations (id INTEGER PRIMARY KEY, house_key INTEGER,
                    item_id INTEGER, observed_at VARCHAR(40), min_unit BIGINT, median_unit BIGINT,
                    quantity INTEGER, listings INTEGER, sold_per_day FLOAT, change_pct FLOAT)""")
                old.execute("INSERT INTO observations (house_key, item_id, observed_at, min_unit) VALUES (2, 1, '2026-01-01', 123)")
            with patch("db.DATABASE_URL", "sqlite:///" + str(path).replace("\\", "/")):
                init_db()
                init_db()
                with connection() as db:
                    row = execute(db, "SELECT min_unit, mean_unit FROM observations").fetchone()
                    self.assertEqual((row["min_unit"], row["mean_unit"]), (123, None))

    def test_history_preserves_provider_mean_and_fills_missing_duplicate(self):
        start = datetime.now(timezone.utc) - timedelta(hours=2)
        house = {"house_key": 88, "house_id": 110, "name": "Test House", "_snapshot": start.isoformat()}
        row = dict(self.row, current=dict(self.row["current"], ts=start.isoformat(), min_unit=100))
        self.assertEqual(save_market(house, [row]), 1)
        with TestClient(app) as client:
            self.assertIsNone(client.get("/api/history/88/13468").json()["points"][0]["mean"])
            enriched = dict(row, current=dict(row["current"], mean_unit=250, median_unit=175))
            self.assertEqual(save_market(house, [enriched]), 0)
            self.assertEqual(save_market(house, [dict(enriched, current=dict(enriched["current"], mean_unit=300))]), 0)
            mean_only = dict(row, current=dict(row["current"], ts=(start + timedelta(hours=1)).isoformat(),
                                               min_unit=None, mean_unit=400))
            self.assertEqual(save_market(house, [mean_only]), 1)
            points = client.get("/api/history/88/13468").json()["points"]
            self.assertEqual([(point["price"], point["mean"]) for point in points], [(100, 250), (None, 400)])

    def test_incomplete_save_rolls_back(self):
        house = dict(self.house, house_key=55)
        invalid = dict(self.row, current=dict(self.row["current"], ts="invalid"))
        with self.assertRaises(ValueError):
            save_market(house, [self.row, invalid])
        with connection() as db:
            self.assertIsNone(execute(db, "SELECT key FROM houses WHERE key=?", (55,)).fetchone())

    def test_market_chinese_search_and_history(self):
        with TestClient(app) as client:
            response = client.get("/api/market", params={"house": 3, "q": "黑蓮花"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["items"][0]["id"], 13468)
            vial = client.get("/api/market", params={"house": 3, "q": "空瓶"}).json()["items"][0]
            self.assertEqual((vial["id"], vial["name"], vial["name_zh"]), (3371, "Empty Vial", "空瓶"))
            history = client.get("/api/history/3/13468").json()
            candle = history["candles"][0]
            self.assertEqual((candle["open"], candle["high"], candle["low"], candle["close"]),
                             (10000, 10000, 10000, 10000))
            self.assertEqual(candle["samples"], 1)

    def test_hourly_candles_group_observations_and_leave_gaps(self):
        first_hour = (datetime.now(timezone.utc) - timedelta(hours=4)).replace(minute=0, second=0, microsecond=0)
        house = {"house_key": 77, "house_id": 110, "name": "Test House", "_snapshot": first_hour.isoformat()}
        samples = [(5, 120), (20, 90), (50, 110), (125, 150)]
        for minute, price in samples:
            row = dict(self.row, current=dict(self.row["current"],
                       ts=(first_hour + timedelta(minutes=minute)).isoformat(), min_unit=price))
            save_market(house, [row])
        with TestClient(app) as client:
            result = client.get("/api/history/77/13468").json()
        self.assertEqual(result["hourly_candles"], [
            {"time": first_hour.isoformat(), "open": 120, "high": 120, "low": 90, "close": 110, "samples": 3},
            {"time": (first_hour + timedelta(hours=2)).isoformat(), "open": 150, "high": 150,
             "low": 150, "close": 150, "samples": 1},
        ])
        self.assertEqual(sum(candle["samples"] for candle in result["candles"]), 4)

    def test_removed_item_does_not_show_as_current_but_keeps_history(self):
        first = datetime.now(timezone.utc)
        house = {"house_key": 44, "house_id": 111, "name": "Test House", "_snapshot": first.isoformat()}
        save_market(house, [self.row])
        house["_snapshot"] = (first + timedelta(hours=1)).isoformat()
        save_market(house, [])
        with TestClient(app) as client:
            item = client.get("/api/market", params={"house": 44, "q": "13468"}).json()["items"][0]
            self.assertTrue(item["unavailable"])
            self.assertIsNone(item["min_unit"])
            self.assertEqual(len(client.get("/api/history/44/13468").json()["candles"]), 1)
            self.assertEqual(client.get("/api/items/13468").json()["name"], "Black Lotus")
            self.assertEqual(client.get("/api/items/999999999").status_code, 404)

    def test_deposit_rates_minimum_and_neutral(self):
        with TestClient(app) as client:
            for hours, expected in ((2, 50), (8, 200), (24, 600)):
                response = client.get("/api/deposit", params={"item_id": 13468, "quantity": 1, "hours": hours})
                self.assertEqual(response.json()["deposit"], expected)
            self.assertEqual(client.get("/api/deposit", params={
                "item_id": 3371, "quantity": 1, "hours": 2
            }).json()["deposit"], 1)
            self.assertEqual(client.get("/api/deposit", params={
                "item_id": 13468, "quantity": 1, "faction": "Blackwater"
            }).status_code, 400)

    def test_categories_distinguish_flasks(self):
        self.assertEqual(category({"name": "Flask of Example", "item_class": "Consumable",
                                   "item_subclass": "Elixirs"}), "flask")

    def test_history_page_and_its_assets_are_served(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/history?house=3&item=13468").status_code, 200)
            icon = client.get("/favicon.ico")
            self.assertEqual(icon.status_code, 200)
            self.assertEqual(icon.headers["content-type"], "image/x-icon")
            self.assertTrue(icon.content.startswith(b"\x00\x00\x01\x00"))
            for page in ("/", "/history"):
                html = client.get(page).text
                self.assertIn('href="/favicon.ico?v=1"', html)
                self.assertNotIn('class="topbar"', html)
                self.assertNotIn('id="language"', html)
            index = client.get("/")
            self.assertEqual(index.headers["cache-control"], "no-cache")
            self.assertIn('src="/assets/app.js?v=11"', index.text)
            self.assertEqual(client.get("/assets/app.js?v=11").headers["cache-control"], "no-cache")
            for asset in ("history.js", "common.js", "favicon.svg", "Cinzel.ttf", "Cinzel-OFL.txt"):
                self.assertEqual(client.get(f"/assets/{asset}").status_code, 200)
            self.assertEqual(client.get("/assets/not-allowed.txt").status_code, 404)

    def test_icon_cache_serves_only_available_numeric_icons(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "13468.jpg").write_bytes(b"\xff\xd8test\xff\xd9")
            (path / "other.jpg").write_bytes(b"not an icon")
            with patch("app.ICON_DIR", path), TestClient(app) as client:
                self.assertEqual(client.get("/api/icons").json(), [13468])
                icon = client.get("/api/icons/13468")
                self.assertEqual(icon.content, b"\xff\xd8test\xff\xd9")
                self.assertEqual(icon.headers["content-type"], "image/jpeg")
                self.assertEqual(icon.headers["cache-control"], "public, max-age=86400")
                self.assertEqual(client.get("/api/icons/3371").status_code, 404)
                self.assertEqual(client.get("/api/icons/-1").status_code, 422)

    def test_preload_resumes_and_replaces_corrupt_files(self):
        provider = Mock()
        provider.request.return_value = httpx.Response(200, headers={"content-type": "image/jpeg"},
                                                       content=b"\xff\xd8data\xff\xd9")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            self.assertEqual(preload(provider, {1, 2}, path), (2, []))
            self.assertEqual(preload(provider, {1, 2}, path), (0, []))
            (path / "1.jpg").write_bytes(b"corrupt")
            self.assertEqual(preload(provider, {1, 2}, path), (1, []))
            self.assertEqual((path / "1.jpg").read_bytes(), b"\xff\xd8data\xff\xd9")
            self.assertEqual(provider.request.call_count, 3)

    def test_preload_surfaces_missing_and_invalid_provider_images(self):
        provider = Mock()
        request = httpx.Request("GET", "https://example.invalid/icon")
        missing = httpx.Response(404, request=request)
        provider.request.side_effect = httpx.HTTPStatusError("missing", request=request, response=missing)
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(preload(provider, {1}, Path(directory)), (0, [1]))
            provider.request.side_effect = None
            provider.request.return_value = httpx.Response(200, headers={"content-type": "image/jpeg"}, content=b"bad")
            with self.assertRaises(ValueError):
                preload(provider, {1}, Path(directory))
            self.assertFalse((Path(directory) / "1.jpg").exists())
            limited = httpx.Response(429, request=request)
            provider.request.side_effect = httpx.HTTPStatusError("limited", request=request, response=limited)
            with self.assertRaises(httpx.HTTPStatusError):
                preload(provider, {1}, Path(directory))

    def test_recipe_icon_ids_include_products_and_ingredients_across_pages(self):
        provider = Mock()
        house = {"house_key": 2, "region": "us"}
        provider.get.side_effect = [
            {"house": house, "as_of": "same", "total": 2, "rows": [{
                "item": {"item_id": 1, "item_subclass": "Potions"},
                "reagents": [{"item_id": 2}],
            }]},
            {"house": house, "as_of": "same", "total": 2, "rows": [{
                "item": {"item_id": 3, "item_subclass": "Elixirs"},
                "reagents": [{"item_id": 2}, {"item_id": 4}],
            }]},
        ]
        self.assertEqual(recipe_item_ids(provider, 2), {1, 2, 3, 4})
        self.assertEqual(provider.get.call_args_list[1].args[1]["offset"], 1)

    def test_recipe_catalog_api_and_missing_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "recipes.json"
            with patch("app.CATALOG_PATH", path), TestClient(app) as client:
                self.assertEqual(client.get("/api/recipes").status_code, 503)
                write_catalog({"rows": [{"recipe_id": 1}]}, path)
                result = client.get("/api/recipes")
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.json()["rows"][0]["recipe_id"], 1)
                self.assertEqual(result.headers["cache-control"], "no-cache")
                self.assertEqual(result.headers["content-type"], "application/json; charset=utf-8")

    def test_local_catalog_includes_previously_missing_alchemy_recipes(self):
        data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        names = {row["recipe_name"] for row in data["rows"]}
        self.assertTrue({"Stonescale Oil", "Purification Potion", "Living Action Potion"} <= names)
        self.assertEqual(len(data["rows"]), len({row["recipe_id"] for row in data["rows"]}))
        purification = next(row for row in data["rows"] if row["item"]["item_id"] == 13462)
        self.assertEqual(purification["item"]["name_zh"], "淨化藥水")
        for row in data["rows"]:
            for item in [row["item"], *row["reagents"]]:
                self.assertTrue(item.get("name_zh"), f"Missing translation for {item['name']}")
        restored = {"Fire Oil", "Sulfuric Acid", "Transmute: Legionite", "Transmute: Arcanite",
                    "Transmute: Earth to Life", "Transmute: Undeath to Water", "Transmute: Earth to Water",
                    "Transmute: Fire to Earth", "Transmute: Iron to Gold", "Transmute: Mithril to Truesilver",
                    "Transmute: Air to Fire", "Transmute: Water to Undeath", "Transmute: Water to Air",
                    "Transmute: Life to Earth"}
        self.assertTrue(restored <= names)

    def test_recipe_outputs_and_ingredient_translations(self):
        def recipe(output):
            return {"item": {"item_id": 13462, "name": output},
                    "reagents": [{"item_id": 3371, "name": "Empty Vial", "quantity": 1},
                                 {"item_id": 6371, "name": "Fire Oil", "quantity": 1}]}
        rows = [recipe(name) for name in ("Gold Bar", "Living Essence", "Sulfuric Acid",
                                          "Fire Oil", "Stonescale Oil", "Barley Potion")]
        prepared = prepare_recipes(rows)
        self.assertEqual([row["item"]["name"] for row in prepared], [row["item"]["name"] for row in rows])
        self.assertEqual(prepared[0]["item"]["name_zh"], "淨化藥水")
        self.assertEqual(prepared[0]["reagents"][0]["name_zh"], "空瓶")
        self.assertEqual(prepared[0]["reagents"][1]["name"], "Fire Oil")
        self.assertNotIn("name_zh", rows[0]["item"])

    def test_catalog_merge_and_incomplete_provider_page(self):
        provider = Mock()
        row = {"recipe_id": 1, "recipe_name": "Example", "crafted_quantity": 1,
               "item": {"item_id": 2, "name": "Example", "sell_price": 5},
               "reagents": [{"item_id": 3, "name": "Herb", "quantity": 1}]}
        extra = dict(row, recipe_id=4, recipe_name="Extra")
        page = {"house": {"house_key": 2, "region": "us"}, "as_of": "same",
                "total": 1, "rows": [row]}
        provider.get.return_value = page
        result = build_catalog(provider, 2, [extra])
        self.assertEqual([r["recipe_id"] for r in result["rows"]], [1, 4])
        merged = build_catalog(provider, 2, [dict(row, recipe_id=9)])
        self.assertEqual([r["recipe_id"] for r in merged["rows"]], [9])
        restored = dict(row, recipe_id=5, recipe_name="Fire Oil", item=dict(row["item"], name="Fire Oil"))
        self.assertEqual([r["recipe_id"] for r in build_catalog(provider, 2, [restored])["rows"]], [1, 5])
        provider.get.return_value = dict(page, rows=[], total=2)
        with self.assertRaises(ValueError):
            build_catalog(provider, 2, [])

    def test_ingredient_collection_and_unavailable_history(self):
        snapshot = datetime.now(timezone.utc).isoformat()
        house = {"house_key": 66, "house_id": 110, "name": "Alliance",
                 "region": "us", "house_type": "real"}
        herb = dict(self.row, current=dict(self.row["current"], ts=snapshot))
        ghost = {"item": {"item_id": 8845, "name": "Ghost Mushroom", "item_class": "Trade Goods",
                          "item_subclass": "Herb", "sell_price": 375},
                 "current": {"ts": snapshot, "min_unit": 2647}, "stats": {}}
        fire_oil = {"item": {"item_id": 6371, "name": "Fire Oil", "item_class": "Trade Goods",
                             "item_subclass": "Other", "sell_price": 50},
                    "current": {"ts": snapshot, "min_unit": 400}, "stats": {}}
        stale = {"item": {"item_id": 730, "name": "Murloc Eye", "item_class": "Trade Goods",
                          "item_subclass": "Other"},
                 "current": {"ts": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(),
                             "min_unit": 123}, "stats": {}}
        page = {"house": house, "as_of": snapshot}
        provider = Mock()
        provider.get.side_effect = [
            dict(page, rows=[], total=0), dict(page, rows=[herb, ghost], total=2),
            dict(page, rows=[fire_oil], total=2), dict(page, rows=[stale], total=2),
        ]
        ingredient_ids = {13468, 6371, 730, 12938, 8845}
        fetched_house, rows = fetch_market(provider, 66, ingredient_ids)
        self.assertEqual({row["item"]["item_id"] for row in rows}, {13468, 6371, 8845})
        self.assertEqual(provider.get.call_args_list[-1].args[1]["offset"], 1)
        save_market(fetched_house, rows, ingredient_ids)
        with TestClient(app) as client:
            data = client.get("/api/market", params={"house": 66}).json()["items"]
            by_id = {item["id"]: item for item in data}
            catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
            all_ingredients = {item["item_id"] for row in catalog["rows"] for item in row["reagents"]}
            self.assertTrue(all_ingredients <= by_id.keys())
            self.assertTrue(all(by_id[item_id]["name_zh"] for item_id in all_ingredients))
            output_ids = set(tracked_recipe_outputs())
            self.assertTrue({3577, 6037, 12360, 251290, 249410, 6371} <= output_ids)
            self.assertTrue(output_ids <= by_id.keys())
            self.assertTrue(all(by_id[item_id]["name_zh"] for item_id in output_ids))
            self.assertEqual((by_id[6371]["name_zh"], by_id[6371]["min_unit"]), ("火焰之油", 400))
            self.assertEqual(by_id[13468]["category"], "herb")
            self.assertTrue(by_id[13468]["is_ingredient"])
            self.assertEqual((by_id[8845]["name_zh"], by_id[8845]["category"], by_id[8845]["min_unit"]),
                             ("幽靈菇", "herb", 2647))
            self.assertTrue(by_id[8845]["is_ingredient"])
            self.assertTrue(by_id[730]["unavailable"])
            self.assertIsNone(by_id[730]["min_unit"])
            self.assertIsNone(by_id[12938]["min_unit"])
            searched = client.get("/api/market", params={"house": 66, "q": "火焰之油", "category": "ingredients"}).json()["items"]
            self.assertEqual([item["id"] for item in searched], [6371])
        fetched_house["_snapshot"] = (datetime.fromisoformat(snapshot) + timedelta(hours=1)).isoformat()
        save_market(fetched_house, [], ingredient_ids)
        with TestClient(app) as client:
            item = client.get("/api/market", params={"house": 66, "q": 6371}).json()["items"][0]
            self.assertTrue(item["unavailable"])
            self.assertIsNone(item["min_unit"])
            self.assertEqual(len(client.get("/api/history/66/6371").json()["candles"]), 1)

    def test_ingredient_snapshot_mismatch_and_missing_catalog_fail(self):
        house = {"house_key": 2, "region": "us", "house_type": "real"}
        page = {"house": house, "as_of": "2026-12-18T14:00:00Z", "rows": [], "total": 0}
        provider = Mock()
        provider.get.side_effect = [page, page, dict(page, as_of="2026-12-18T15:00:00Z")]
        with self.assertRaisesRegex(ValueError, "inconsistent tracked-item snapshot"):
            fetch_market(provider, 2, {6371})
        with tempfile.TemporaryDirectory() as directory:
            with patch("catalog.RECIPE_CATALOG_PATH", Path(directory) / "missing.json"), TestClient(app) as client:
                self.assertEqual(client.get("/api/market", params={"house": 3}).status_code, 503)

    def test_restored_output_is_collected_and_available_in_heatmap(self):
        snapshot = datetime.now(timezone.utc).isoformat()
        house = {"house_key": 92, "house_id": 110, "name": "Alliance",
                 "region": "us", "house_type": "real"}
        gold = {"item": {"item_id": 3577, "name": "Gold Bar", "item_class": "Trade Goods",
                         "item_subclass": "Metal & Stone", "sell_price": 600},
                "current": {"ts": snapshot, "min_unit": 400}, "stats": {}}
        page = {"house": house, "as_of": snapshot}
        provider = Mock()
        provider.get.side_effect = [dict(page, rows=[], total=0), dict(page, rows=[], total=0),
                                    dict(page, rows=[gold], total=1)]
        output = {3577: {"id": 3577, "name": "Gold Bar", "name_zh": "金錠"}}
        fetched_house, rows = fetch_market(provider, 92, {3577})
        self.assertEqual(save_market(fetched_house, rows, set(), {3577}), 1)
        with patch("app.tracked_recipe_outputs", return_value=output), TestClient(app) as client:
            item = client.get("/api/market", params={"house": 92, "q": "金錠"}).json()["items"][0]
            self.assertEqual((item["id"], item["category"], item["min_unit"]), (3577, "product", 400))
            self.assertFalse(item["is_ingredient"])
            self.assertFalse(item["unavailable"])
            fetched_house["_snapshot"] = (datetime.fromisoformat(snapshot) + timedelta(hours=1)).isoformat()
            save_market(fetched_house, [], set(), {3577})
            item = client.get("/api/market", params={"house": 92, "q": "金錠"}).json()["items"][0]
            self.assertTrue(item["unavailable"])
            self.assertIsNone(item["min_unit"])

    def test_stale_ingredient_is_not_treated_as_current_from_class_pages(self):
        snapshot = "2026-12-18T15:00:00Z"
        house = {"house_key": 2, "region": "us", "house_type": "real"}
        herb = dict(self.row, current=dict(self.row["current"], ts="2026-12-18T14:00:00Z"))
        page = {"house": house, "as_of": snapshot}
        provider = Mock()
        provider.get.side_effect = [dict(page, rows=[], total=0), dict(page, rows=[herb], total=1),
                                    dict(page, rows=[herb], total=1)]
        _, rows = fetch_market(provider, 2, {13468})
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
