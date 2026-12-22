import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from fractions import Fraction
from pathlib import Path

import httpx
from dotenv import dotenv_values

from catalog import recipe_rows
from db import connection, execute


USER_AGENT = "WoWAHMarketDashboard/1.0"
AUCTIONS_PATH = "/data/wow/ruleset/2/auctions/110"
ENV_PATH = Path(__file__).resolve().with_name(".env")


class BlizzardProvider:
    def __init__(self) -> None:
        values = {}
        if "BLIZZARD_CLIENT_ID" not in os.environ or "BLIZZARD_CLIENT_SECRET" not in os.environ:
            values = dotenv_values(ENV_PATH, interpolate=False)
        client_id = os.environ.get("BLIZZARD_CLIENT_ID", values.get("BLIZZARD_CLIENT_ID"))
        secret = os.environ.get("BLIZZARD_CLIENT_SECRET", values.get("BLIZZARD_CLIENT_SECRET"))
        if not client_id or not secret:
            raise ValueError("Set BLIZZARD_CLIENT_ID and BLIZZARD_CLIENT_SECRET in .env or the collector's environment")
        self.client_id = client_id
        self.secret = secret
        self.client = httpx.Client(timeout=60, headers={"User-Agent": USER_AGENT})
        self.token = None

    def authenticate(self) -> None:
        response = self.client.post("https://oauth.battle.net/token",
                                    auth=(self.client_id, self.secret),
                                    data={"grant_type": "client_credentials"})
        response.raise_for_status()
        token = response.json().get("access_token")
        if not isinstance(token, str) or not token:
            raise ValueError("Blizzard OAuth response did not contain an access token")
        self.token = token

    def auctions(self, commodities: bool) -> tuple[datetime, list[dict]]:
        if not self.token:
            self.authenticate()
        path = AUCTIONS_PATH + ("/commodities" if commodities else "")
        response = self.client.get(f"https://us.api.blizzard.com{path}",
                                   params={"namespace": "dynamic-forever-us", "locale": "en_US"},
                                   headers={"Authorization": f"Bearer {self.token}"})
        response.raise_for_status()
        header = response.headers.get("Last-Modified")
        if not header:
            raise ValueError(f"Blizzard did not return Last-Modified for {path}")
        stamp = parsedate_to_datetime(header)
        if stamp.tzinfo is None:
            raise ValueError(f"Blizzard returned a timestamp without a timezone for {path}")
        stamp = stamp.astimezone(timezone.utc)
        if stamp > datetime.now(timezone.utc) + timedelta(minutes=5):
            raise ValueError(f"Blizzard returned a future timestamp for {path}")
        data = response.json()
        if not isinstance(data, dict) or not isinstance(data.get("auctions"), list) or not data["auctions"]:
            raise ValueError(f"Blizzard returned an empty or invalid auction snapshot for {path}")
        return stamp, data["auctions"]

    def close(self) -> None:
        self.client.close()


def item_metadata() -> dict[int, dict]:
    with connection() as db:
        records = execute(db, "SELECT id, name, category, vendor_sell FROM items").fetchall()
    items = {r["id"]: {"item_id": r["id"], "name": r["name"], "sell_price": r["vendor_sell"],
                       "_category": r["category"]} for r in records}
    for recipe in recipe_rows():
        product = recipe["item"]
        if product.get("auctionable") is not False:
            item_id = product["item_id"]
            name = product["name"]
            name_lower = name.lower()
            kind = ("vial" if "vial" in name_lower else
                    "flask" if "flask" in name_lower else
                    "potion" if "potion" in name_lower else
                    "elixir" if "elixir" in name_lower else "product")
            items.setdefault(item_id, {"item_id": item_id, "name": name, "_category": kind,
                                       "sell_price": product.get("sell_price")})
        for reagent in recipe["reagents"]:
            item_id = reagent["item_id"]
            items.setdefault(item_id, {"item_id": item_id, "name": reagent["name"],
                                       "_category": "vial" if "vial" in reagent["name"].lower() else "ingredient",
                                       "sell_price": None})
    return items


def fetch_blizzard_market(provider: BlizzardProvider, house_key: int) -> tuple[dict, list[dict]]:
    if house_key != 2:
        raise ValueError("Direct Blizzard collection currently supports only house key 2 (US Alliance house 110)")
    metadata = item_metadata()
    if not metadata:
        raise ValueError("No item metadata is available; collect with Forever AH or restore the recipe catalog first")
    regular_time, regular = provider.auctions(False)
    commodity_time, commodities = provider.auctions(True)
    if abs(regular_time - commodity_time) > timedelta(minutes=5):
        raise ValueError("Blizzard auction and commodity snapshots are more than five minutes apart")
    grouped = defaultdict(list)
    endpoint = {}
    for stamp, listings, is_commodity in ((regular_time, regular, False), (commodity_time, commodities, True)):
        for listing in listings:
            if not isinstance(listing, dict) or not isinstance(listing.get("item"), dict):
                raise ValueError("Blizzard returned an invalid auction listing")
            item = listing["item"]
            item_id = item.get("id")
            if item_id not in metadata or item.get("bonus_lists"):
                continue
            quantity = listing.get("quantity")
            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
                raise ValueError(f"Blizzard returned an invalid quantity for item {item_id}")
            amount = listing.get("unit_price") if is_commodity else listing.get("buyout")
            if amount is None:
                continue
            if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
                raise ValueError(f"Blizzard returned an invalid buyout for item {item_id}")
            if item_id in endpoint and endpoint[item_id] != stamp:
                raise ValueError(f"Item {item_id} appears in snapshots with different timestamps")
            endpoint[item_id] = stamp
            grouped[item_id].append((Fraction(amount) if is_commodity else Fraction(amount, quantity), quantity))
    rows = []
    for item_id, lots in grouped.items():
        lots.sort()
        total = sum(quantity for _, quantity in lots)
        median_rank = (total + 1) // 2
        seen = 0
        median = lots[0][0]
        for price, quantity in lots:
            seen += quantity
            if seen >= median_rank:
                median = price
                break
        mean = sum((price * quantity for price, quantity in lots), Fraction()) / total
        rows.append({"item": metadata[item_id], "current": {
            "ts": endpoint[item_id].isoformat(), "min_unit": round(lots[0][0]),
            "median_unit": round(median), "mean_unit": round(mean),
            "quantity": total, "listings": len(lots)}, "stats": {}})
    if not rows:
        raise ValueError("Blizzard returned no priced listings for known tracked items")
    house = {"house_key": 2, "house_id": 110, "name": "Alliance Auction House",
             "_snapshot": min(regular_time, commodity_time).isoformat(), "_current_per_item": True}
    return house, rows
