import os
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import httpx
from fastapi.testclient import TestClient


TEMP = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(TEMP.name) / "test.db").replace("\\", "/")

from app import app, pacific_day_bounds  # noqa: E402
from blizzard import BlizzardProvider, fetch_blizzard_market  # noqa: E402
from catalog import category, recipe_outputs, tracked_recipe_outputs  # noqa: E402
from collector import collect_once, fetch_market, save_market  # noqa: E402
from collector import run_loop  # noqa: E402
from db import connection, execute, init_db  # noqa: E402
from icon_cache import preload, recipe_item_ids  # noqa: E402
from recipe_catalog import CATALOG_PATH, build_catalog, prepare_recipes, write_catalog  # noqa: E402
from refresh import begin_collection, finish_collection, heartbeat, release  # noqa: E402


class RefreshTests(unittest.TestCase):
    def setUp(self):
        init_db()
        self.now = 1_000_000
        self.clock = patch("refresh.timestamp", side_effect=lambda: self.now)
        self.clock.start()
        self.addCleanup(self.clock.stop)
        with connection() as db:
            execute(db, "DELETE FROM refresh_state WHERE house_key=?", (91234,))
            execute(db, """INSERT INTO houses (key, house_id, name, snapshot_at) VALUES (?, ?, ?, ?)
                ON CONFLICT (key) DO UPDATE SET name=excluded.name, snapshot_at=excluded.snapshot_at""",
                (91234, 110, "Test", datetime.fromtimestamp(self.now / 1000, timezone.utc).isoformat()))

    def test_manual_refresh_is_shared_and_limited_to_two_minutes(self):
        with TestClient(app) as client:
            url = "/api/refresh/91234"
            headers = {"X-Requested-With": "XMLHttpRequest"}
            self.assertEqual(client.post(url, headers=headers).status_code, 503)
            self.assertEqual(client.post(url).status_code, 403)
            heartbeat([91234], "owner")
            self.assertEqual(client.post(url, headers=headers).status_code, 202)
            self.assertEqual(client.post(url, headers=headers).status_code, 409)
            self.assertTrue(begin_collection(91234, "owner"))
            self.assertEqual(client.post(url, headers=headers).status_code, 409)
            self.now += 1
            finish_collection(91234, "owner", True)
            self.now = 1_119_999
            heartbeat([91234], "owner")
            response = client.post(url, headers=headers)
            self.assertEqual(response.status_code, 429)
            self.assertEqual(response.headers["retry-after"], "1")
            self.now += 1
            self.assertEqual(client.post(url, headers=headers).status_code, 202)
            self.assertTrue(begin_collection(91234, "owner"))
            self.assertEqual(client.get(url).json()["running"], True)

    def test_auto_schedule_and_exclusive_collector_lease(self):
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        with self.assertRaises(RuntimeError):
            heartbeat([91234], "other")
        finish_collection(91234, "owner", True)
        self.now += 300_000
        heartbeat([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 3_299_999
        heartbeat([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 1
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 180_000
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        self.now += 30_000
        heartbeat([91234], "other")
        self.assertFalse(begin_collection(91234, "owner"))
        with self.assertRaises(RuntimeError):
            save_market({"house_key": 91234, "house_id": 110, "name": "Stale",
                         "_snapshot": datetime.now(timezone.utc).isoformat()}, [], owner="owner")
        with connection() as db:
            self.assertEqual(execute(db, "SELECT name FROM houses WHERE key=?", (91234,)).fetchone()["name"], "Test")
        with self.assertRaises(RuntimeError):
            finish_collection(91234, "owner", True)
        release([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        with self.assertRaises(RuntimeError):
            heartbeat([91234], "owner")
        release([91234], "other")
        heartbeat([91234], "owner")

    def test_retries_late_and_failed_snapshots_then_tracks_new_snapshot(self):
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", True)
        self.now += 3_780_000
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", True)
        self.now += 299_999
        heartbeat([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 1
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", False)
        self.now += 300_000
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        latest = self.now - 180_000
        with connection() as db:
            execute(db, "UPDATE houses SET snapshot_at=? WHERE key=?",
                    (datetime.fromtimestamp(latest / 1000, timezone.utc).isoformat(), 91234))
        finish_collection(91234, "owner", True)
        self.now = latest + 3_779_999
        heartbeat([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 1
        self.assertTrue(begin_collection(91234, "owner"))

    def test_manual_refresh_does_not_shift_expected_snapshot_time(self):
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", True)
        self.now += 1_200_000
        heartbeat([91234], "owner")
        with TestClient(app) as client:
            self.assertEqual(client.post("/api/refresh/91234",
                                         headers={"X-Requested-With": "XMLHttpRequest"}).status_code, 202)
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", True)
        self.now += 2_580_000
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))

    def test_manual_refresh_close_to_expected_time_limits_automatic_retry(self):
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", True)
        self.now += 3_720_000
        heartbeat([91234], "owner")
        with TestClient(app) as client:
            self.assertEqual(client.post("/api/refresh/91234",
                                         headers={"X-Requested-With": "XMLHttpRequest"}).status_code, 202)
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", True)
        self.now += 60_000
        heartbeat([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 239_999
        heartbeat([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 1
        self.assertTrue(begin_collection(91234, "owner"))

    def test_initial_failure_without_a_snapshot_retries_after_five_minutes(self):
        with connection() as db:
            execute(db, "DELETE FROM houses WHERE key=?", (91234,))
        heartbeat([91234], "owner")
        self.assertTrue(begin_collection(91234, "owner"))
        finish_collection(91234, "owner", False)
        self.now += 299_999
        heartbeat([91234], "owner")
        self.assertFalse(begin_collection(91234, "owner"))
        self.now += 1
        self.assertTrue(begin_collection(91234, "owner"))

    def test_unknown_house_and_stopped_collector(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/refresh/999999").status_code, 404)
            heartbeat([91234], "owner")
            self.now += 30_000
            state = client.get("/api/refresh/91234").json()
            self.assertFalse(state["online"])
            self.assertEqual(client.post("/api/refresh/91234",
                                         headers={"X-Requested-With": "XMLHttpRequest"}).status_code, 503)

    def test_worker_handles_queued_refresh_and_saves_snapshot(self):
        with connection() as db:
            execute(db, "INSERT INTO refresh_state (house_key, started_at) VALUES (?, ?)", (91234, self.now - 121_000))
        done = threading.Event()
        errors = []
        calls = []

        def fake_collection(keys, owner):
            calls.append(keys)
            save_market({"house_key": keys[0], "house_id": 110, "name": "Fresh",
                         "_snapshot": datetime.now(timezone.utc).isoformat()}, [], owner=owner)
            done.set()
            return True

        def begin_or_stop(key, owner):
            if done.is_set():
                raise InterruptedError("test complete")
            return begin_collection(key, owner)

        def worker():
            try:
                run_loop([91234])
            except InterruptedError:
                pass
            except Exception as exc:
                errors.append(exc)

        with patch("collector.collect_once", side_effect=fake_collection), \
                patch("collector.begin_collection", side_effect=begin_or_stop), TestClient(app) as client:
            thread = threading.Thread(target=worker, daemon=True)
            thread.start()
            try:
                deadline = threading.Event()
                for _ in range(100):
                    if client.get("/api/refresh/91234").json()["online"]:
                        break
                    deadline.wait(.01)
                response = client.post("/api/refresh/91234", headers={"X-Requested-With": "XMLHttpRequest"})
                self.assertEqual(response.status_code, 202)
                self.assertTrue(done.wait(5))
            finally:
                done.set()
                thread.join(5)
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            self.assertEqual(calls, [[91234]])
            state = client.get("/api/refresh/91234").json()
            self.assertFalse(state["running"])
            self.assertFalse(state["online"])
            self.assertEqual(state["result"], "ok")
            with connection() as db:
                self.assertEqual(execute(db, "SELECT name FROM houses WHERE key=?", (91234,)).fetchone()["name"], "Fresh")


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

    def test_existing_database_gains_price_columns_without_losing_observations(self):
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
                    row = execute(db, "SELECT min_unit, mean_unit, market_value FROM observations").fetchone()
                    self.assertEqual((row["min_unit"], row["mean_unit"], row["market_value"]), (123, None, None))

    def test_market_value_is_saved_and_missing_values_can_be_backfilled(self):
        snapshot = datetime.now(timezone.utc)
        house = {"house_key": 97, "house_id": 110, "name": "Test", "_snapshot": snapshot.isoformat()}
        row = dict(self.row, current=dict(self.row["current"], ts=snapshot.isoformat()), stats={})
        save_market(house, [row])
        with TestClient(app) as client:
            get_item = lambda: client.get("/api/market", params={"house": 97, "q": "13468"}).json()["items"][0]
            self.assertIsNone(get_item()["market_value"])
            save_market(house, [dict(row, stats={"market_value": 5328})])
            self.assertEqual(get_item()["market_value"], 5328)
            save_market(house, [dict(row, stats={"market_value": 6000})])
            self.assertEqual(get_item()["market_value"], 5328)
            unavailable = client.get("/api/market", params={"house": 97, "q": "8845"}).json()["items"][0]
            self.assertIsNone(unavailable["market_value"])

    def test_blizzard_combines_commodities_and_regular_auctions_without_stale_presence(self):
        from email.utils import format_datetime

        stamp = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=2)
        requests = []
        market = {
            "regular": [{"item": {"id": 13444}, "quantity": 2, "buyout": 700}],
            "commodities": [{"item": {"id": 8845}, "quantity": 10, "unit_price": 2500},
                            {"item": {"id": 8845}, "quantity": 2, "unit_price": 3000}],
        }

        def response(request):
            requests.append(request)
            if request.url.host == "oauth.battle.net":
                return httpx.Response(200, json={"access_token": "test-token"})
            self.assertEqual(request.headers["Authorization"], "Bearer test-token")
            self.assertEqual(request.url.params["namespace"], "dynamic-forever-us")
            commodity = request.url.path.endswith("/commodities")
            return httpx.Response(200, headers={"Last-Modified": format_datetime(
                stamp + (timedelta(minutes=1) if commodity else timedelta()), usegmt=True)},
                json={"auctions": market["commodities" if commodity else "regular"]})

        metadata = {
            8845: {"item_id": 8845, "name": "Ghost Mushroom", "_category": "herb", "sell_price": 375},
            13444: {"item_id": 13444, "name": "Major Mana Potion", "_category": "potion", "sell_price": 100},
        }
        with patch.dict(os.environ, {"BLIZZARD_CLIENT_ID": "id", "BLIZZARD_CLIENT_SECRET": "secret"}), \
                patch("blizzard.item_metadata", return_value=metadata):
            provider = BlizzardProvider()
            provider.client.close()
            provider.client = httpx.Client(transport=httpx.MockTransport(response))
            self.addCleanup(provider.close)
            house, rows = fetch_blizzard_market(provider, 2)
            self.assertEqual(len(requests), 3)
            by_id = {row["item"]["item_id"]: row for row in rows}
            current = by_id[8845]["current"]
            self.assertEqual((current["min_unit"], current["mean_unit"], current["quantity"], current["listings"]),
                             (2500, 2583, 12, 2))
            self.assertEqual(by_id[13444]["current"]["min_unit"], 350)
            save_market(house, rows, {8845}, {13444})
            with TestClient(app) as client:
                data = client.get("/api/market", params={"house": 2}).json()
                items = {item["id"]: item for item in data["items"]}
                self.assertEqual(items[8845]["min_unit"], 2500)
                self.assertEqual(items[8845]["mean_unit"], 2583)
                self.assertEqual(items[13444]["min_unit"], 350)
                self.assertEqual(items[8845]["observed_at"], (stamp + timedelta(minutes=1)).isoformat())
                self.assertEqual(data["recipe_prices"]["8845"], 2500)
                self.assertEqual(data["recipe_prices"]["13444"], 350)
                self.assertIsNone(items[8845]["market_value"])
                conflicting = dict(by_id[8845], current=dict(current, min_unit=1))
                with self.assertRaisesRegex(ValueError, "conflicts"):
                    save_market(house, [conflicting], {8845}, {13444})
                self.assertEqual(client.get("/api/market", params={"house": 2, "q": "8845"})
                                 .json()["items"][0]["min_unit"], 2500)
                legacy_house = {key: value for key, value in house.items() if key != "_current_per_item"}
                legacy = {"item": {"item_id": 13444, "name": "Major Mana Potion",
                                   "item_class": "Consumable", "item_subclass": "Potions", "sell_price": 100},
                          "current": {"ts": stamp.isoformat(), "min_unit": 350}}
                save_market(legacy_house, [legacy], {8845}, {13444})
                item = client.get("/api/market", params={"house": 2, "q": "8845"}).json()["items"][0]
                self.assertTrue(item["unavailable"])
                market["commodities"] = [{"item": {"id": 999999}, "quantity": 1, "unit_price": 5}]
                house, rows = fetch_blizzard_market(provider, 2)
                save_market(house, rows, {8845}, {13444})
                item = client.get("/api/market", params={"house": 2, "q": "8845"}).json()["items"][0]
                self.assertTrue(item["unavailable"])

    def test_blizzard_rejects_inconsistent_snapshots_and_missing_credentials(self):
        with patch.dict(os.environ, {}, clear=True), patch("blizzard.ENV_PATH", Path(TEMP.name) / "missing.env"):
            with self.assertRaisesRegex(ValueError, "BLIZZARD_CLIENT_ID"):
                BlizzardProvider()
        provider = Mock()
        stamp = datetime.now(timezone.utc)
        provider.auctions.side_effect = [(stamp, [{"item": {"id": 8845}, "quantity": 1, "buyout": 1}]),
                                         (stamp + timedelta(minutes=6),
                                          [{"item": {"id": 8845}, "quantity": 1, "unit_price": 1}])]
        with self.assertRaisesRegex(ValueError, "more than five minutes"):
            fetch_blizzard_market(provider, 2)

    def test_blizzard_loads_local_credentials_and_prefers_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / ".env"
            config.write_text('BLIZZARD_CLIENT_ID=file-id\nBLIZZARD_CLIENT_SECRET="file-secret"\n', encoding="utf-8")
            with patch("blizzard.ENV_PATH", config), patch.dict(os.environ, {}, clear=True):
                provider = BlizzardProvider()
                self.addCleanup(provider.close)
                self.assertEqual((provider.client_id, provider.secret), ("file-id", "file-secret"))
                with patch.dict(os.environ, {"BLIZZARD_CLIENT_ID": "environment-id",
                                            "BLIZZARD_CLIENT_SECRET": "environment-secret"}):
                    provider = BlizzardProvider()
                    self.addCleanup(provider.close)
                    self.assertEqual((provider.client_id, provider.secret), ("environment-id", "environment-secret"))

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

    def test_recipe_prices_use_current_snapshot_without_expanding_heatmap(self):
        snapshot = datetime.now(timezone.utc)
        house = {"house_key": 93, "house_id": 110, "name": "Test", "_snapshot": snapshot.isoformat()}
        ghost = {"item": {"item_id": 8845, "name": "Ghost Mushroom", "item_class": "Trade Goods",
                          "item_subclass": "Herb"}, "current": {"ts": snapshot.isoformat(), "min_unit": 2647}}
        hidden_output = {"item": {"item_id": 8827, "name": "Draught of Water Walking",
                                  "item_class": "Trade Goods", "item_subclass": "Other"},
                         "current": {"ts": snapshot.isoformat(), "min_unit": 5000}}
        stale = {"item": {"item_id": 3382, "name": "Minor Troll's Blood Elixir",
                          "item_class": "Consumable", "item_subclass": "Elixirs"},
                 "current": {"ts": (snapshot - timedelta(hours=1)).isoformat(), "min_unit": 1234}}
        self.assertIn(8827, recipe_outputs())
        self.assertNotIn(8827, tracked_recipe_outputs())
        save_market(house, [ghost, hidden_output, stale], {8845}, {8827})
        with TestClient(app) as client:
            data = client.get("/api/market", params={"house": 93, "q": "8845"}).json()
            self.assertEqual([item["id"] for item in data["items"]], [8845])
            self.assertEqual(data["recipe_prices"]["8845"], 2647)
            self.assertEqual(data["recipe_prices"]["8827"], 5000)
            self.assertNotIn("3382", data["recipe_prices"])
            all_items = client.get("/api/market", params={"house": 93}).json()["items"]
            self.assertNotIn(8827, [item["id"] for item in all_items])

    def test_alchemy_dyes_appear_in_heatmap_with_prices_and_unavailable_state(self):
        snapshot = datetime.now(timezone.utc).isoformat()
        house = {"house_key": 96, "house_id": 110, "name": "Test", "_snapshot": snapshot}
        dyes = {9210: "Ghost Dye", 249409: "Cerulean Dye", 249430: "Magenta Dye", 249431: "Viridian Dye"}
        rows = [
            {"item": {"item_id": item_id, "name": name, "item_class": "Trade Goods",
                      "item_subclass": "Other"},
             "current": {"ts": snapshot, "min_unit": 100 + item_id}}
            for item_id, name in dyes.items() if item_id != 249431
        ]
        save_market(house, rows, set(), set(dyes))
        with TestClient(app) as client:
            items = client.get("/api/market", params={"house": 96, "q": "dye"}).json()["items"]
            by_id = {item["id"]: item for item in items}
            for item_id in (9210, 249409, 249430):
                self.assertEqual(by_id[item_id]["min_unit"], 100 + item_id)
                self.assertFalse(by_id[item_id]["unavailable"])
            self.assertTrue(by_id[249431]["unavailable"])
            self.assertIsNone(by_id[249431]["min_unit"])
            translated = client.get("/api/market", params={"house": 96, "q": "幻象染料"}).json()["items"]
            self.assertEqual([item["id"] for item in translated], [9210])

    def test_daily_heatmap_change_uses_previous_close_or_today_open(self):
        snapshot = datetime(2026, 1, 16, 15, tzinfo=timezone.utc)
        house = {"house_key": 95, "house_id": 110, "name": "Test", "_snapshot": snapshot.isoformat()}
        prices = {8845: 150, 3356: 50, 3357: 70, 3358: 100, 3359: 120, 3369: 100, 3370: 100}
        rows = [
            {"item": {"item_id": item_id, "name": f"Herb {item_id}", "item_subclass": "Herb"},
             "current": {"ts": (snapshot - timedelta(hours=1) if item_id == 3369 else snapshot).isoformat(),
                         "min_unit": price},
             "median_change_pct": -55}
            for item_id, price in prices.items()
        ]
        save_market(house, rows)
        prior = [
            (8845, "2026-01-15T10:00:00+00:00", 80),
            (8845, "2026-01-16T07:59:59+00:00", 100),
            (8845, "2026-01-16T08:01:00+00:00", 120),
            (3356, "2026-01-16T07:00:00+00:00", 100),
            (3357, "2026-01-16T09:00:00+00:00", 50),
            (3359, "2026-01-14T07:00:00+00:00", 10),
            (3369, "2026-01-16T07:00:00+00:00", 50),
            (3370, "2026-01-16T07:00:00+00:00", 0),
        ]
        with connection() as db:
            for item_id, timestamp, price in prior:
                execute(db, "INSERT INTO observations (house_key, item_id, observed_at, min_unit) VALUES (?, ?, ?, ?)",
                        (95, item_id, timestamp, price))
        with patch("app.pacific_day_bounds", return_value=pacific_day_bounds(snapshot)), TestClient(app) as client:
            items = {item["id"]: item for item in client.get("/api/market", params={"house": 95}).json()["items"]}
            self.assertEqual(items[8845]["change_pct"], 50)
            self.assertEqual(items[3356]["change_pct"], -50)
            self.assertEqual(items[3357]["change_pct"], 40)
            self.assertEqual(items[3358]["change_pct"], 0)
            self.assertEqual(items[3359]["change_pct"], 0)
            self.assertIsNone(items[3369]["change_pct"])
            self.assertIsNone(items[3370]["change_pct"])
            self.assertIsNone(items[13468]["change_pct"])
        with patch("app.pacific_day_bounds", return_value=pacific_day_bounds(snapshot + timedelta(days=1))), TestClient(app) as client:
            items = {item["id"]: item for item in client.get("/api/market", params={"house": 95}).json()["items"]}
            self.assertIsNone(items[8845]["change_pct"])

    def test_pacific_market_day_bounds_follow_daylight_saving(self):
        previous, today, tomorrow = pacific_day_bounds(datetime(2026, 3, 8, 18, tzinfo=timezone.utc))
        self.assertEqual((today - previous, tomorrow - today), (timedelta(days=1), timedelta(hours=23)))
        previous, today, tomorrow = pacific_day_bounds(datetime(2026, 11, 1, 18, tzinfo=timezone.utc))
        self.assertEqual((today - previous, tomorrow - today), (timedelta(days=1), timedelta(hours=25)))

    def test_collector_requests_all_auctionable_recipe_outputs(self):
        house = {"_snapshot": datetime.now(timezone.utc).isoformat()}
        with patch("collector.Provider"), patch("collector.fetch_market", return_value=(house, [])) as fetch, \
                patch("collector.save_market", return_value=0) as save:
            self.assertTrue(collect_once([2]))
        self.assertIn(8827, fetch.call_args.args[2])
        self.assertIn(8827, save.call_args.args[3])

    def test_market_shortens_http_errors_but_keeps_status(self):
        house = {"house_key": 94, "house_id": 110, "name": "Test", "_snapshot": datetime.now(timezone.utc).isoformat()}
        save_market(house, [])
        error = ("Server error '503 Service Unavailable' for url 'https://example.invalid'\n"
                 "For more information check: https://example.invalid/docs")
        with connection() as db:
            execute(db, "INSERT INTO collection_runs (house_key, finished_at, status, message) VALUES (?, ?, ?, ?)",
                    (94, (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat(), "error", error))
        with TestClient(app) as client:
            run = client.get("/api/market", params={"house": 94}).json()["last_run"]
            self.assertEqual(run["message"], "Server error '503 Service Unavailable'")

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
            self.assertIn('src="/assets/app.js?v=20"', index.text)
            self.assertNotIn('id="house"', index.text)
            self.assertIn("US PvP Alliance", index.text)
            self.assertEqual(client.get("/assets/app.js?v=13").headers["cache-control"], "no-cache")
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
