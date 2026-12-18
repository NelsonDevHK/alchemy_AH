import argparse
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from collector import PAGE_SIZE, Provider
from catalog import RECIPE_CATALOG_PATH, TRANSLATIONS


DATA_DIR = Path(__file__).resolve().parent / "data"
CATALOG_PATH = RECIPE_CATALOG_PATH
EXTRA_PATH = DATA_DIR / "extra_recipes.json"
EXCLUDED_OUTPUTS = re.compile(r"\b(?:bar|essence|acid)\b|\bfire oil\b", re.IGNORECASE)


def prepare_recipes(recipes: list[dict]) -> list[dict]:
    result = []
    for recipe in recipes:
        if EXCLUDED_OUTPUTS.search(recipe["item"]["name"]):
            continue
        item = {key: value for key, value in recipe["item"].items() if key != "name_zh"}
        reagents = [{key: value for key, value in reagent.items() if key != "name_zh"}
                    for reagent in recipe["reagents"]]
        for entry in [item, *reagents]:
            translation = TRANSLATIONS.get(entry["item_id"])
            if translation:
                entry["name_zh"] = translation
        result.append({**recipe, "item": item, "reagents": reagents})
    return result


def normalize_recipe(row: dict) -> dict:
    def positive_int(value: object) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and value > 0

    def name(value: object) -> bool:
        return isinstance(value, str) and bool(value.strip())

    item = row["item"]
    quantity = row["crafted_quantity"]
    if (not positive_int(row["recipe_id"]) or not name(row["recipe_name"]) or
            not isinstance(item, dict) or not positive_int(item["item_id"]) or not name(item["name"]) or
            not isinstance(quantity, (int, float)) or isinstance(quantity, bool) or
            not float(quantity).is_integer() or quantity <= 0):
        raise ValueError("Invalid recipe identity or output")
    sell = item.get("sell_price")
    if sell is not None and (not isinstance(sell, int) or isinstance(sell, bool) or sell < 0):
        raise ValueError(f"Invalid vendor price for recipe {row['recipe_id']}")
    reagents = row["reagents"]
    if not isinstance(reagents, list) or not reagents:
        raise ValueError(f"Missing reagents for recipe {row['recipe_id']}")
    result_reagents = []
    for reagent in reagents:
        if (not isinstance(reagent, dict) or not positive_int(reagent["item_id"]) or
                not name(reagent["name"]) or not positive_int(reagent["quantity"])):
            raise ValueError(f"Invalid reagent for recipe {row['recipe_id']}")
        result_reagents.append({key: reagent[key] for key in ("item_id", "name", "quantity")})
    result_item = {"item_id": item["item_id"], "name": item["name"], "sell_price": sell}
    if "auctionable" in item:
        if not isinstance(item["auctionable"], bool):
            raise ValueError(f"Invalid auctionability for recipe {row['recipe_id']}")
        result_item["auctionable"] = item["auctionable"]
    result = {"recipe_id": row["recipe_id"], "recipe_name": row["recipe_name"],
              "crafted_quantity": int(quantity), "item": result_item, "reagents": result_reagents}
    if "source_url" in row:
        result["source_url"] = row["source_url"]
    return result


def fetch_recipes(provider: Provider, house: int) -> tuple[str, list[dict]]:
    rows = []
    offset = 0
    snapshot = None
    total = None
    while True:
        data = provider.get(f"/v1/houses/{house}/crafting",
                            {"profession": 171, "limit": PAGE_SIZE, "offset": offset})
        if data["house"]["house_key"] != house or data["house"]["region"] != "us":
            raise ValueError("Provider returned a different market")
        if not data["as_of"] or (snapshot is not None and data["as_of"] != snapshot):
            raise ValueError("Provider snapshot changed during recipe pagination")
        snapshot = data["as_of"]
        if (not isinstance(data["total"], int) or isinstance(data["total"], bool) or data["total"] <= 0 or
                (total is not None and total != data["total"])):
            raise ValueError("Invalid or inconsistent recipe total")
        total = data["total"]
        page = data["rows"]
        if not isinstance(page, list) or not page or offset + len(page) > total:
            raise ValueError("Provider returned an incomplete recipe page")
        rows.extend(normalize_recipe(row) for row in page)
        offset += len(page)
        if offset == total:
            break
    return snapshot, rows


def build_catalog(provider: Provider, house: int, extras: list[dict]) -> dict:
    snapshot, recipes = fetch_recipes(provider, house)
    names = {row["recipe_name"].casefold(): row for row in recipes}
    ids = {row["recipe_id"] for row in recipes}
    if len(ids) != len(recipes):
        raise ValueError("Provider returned duplicate recipe IDs")
    for extra in extras:
        recipe = normalize_recipe(extra)
        existing = names.get(recipe["recipe_name"].casefold())
        if existing:
            if existing["recipe_id"] != recipe["recipe_id"]:
                if recipe["recipe_id"] in ids:
                    raise ValueError(f"Conflicting recipe ID {recipe['recipe_id']}")
                ids.remove(existing["recipe_id"])
                existing["recipe_id"] = recipe["recipe_id"]
                ids.add(recipe["recipe_id"])
            continue
        if recipe["recipe_id"] in ids:
            raise ValueError(f"Conflicting recipe ID {recipe['recipe_id']}")
        recipes.append(recipe)
        names[recipe["recipe_name"].casefold()] = recipe
        ids.add(recipe["recipe_id"])
    return {"source": "Forever AH and individually verified Wowhead Forever tooltips",
            "source_house": house, "source_as_of": snapshot,
            "generated_at": datetime.now(timezone.utc).isoformat(), "rows": prepare_recipes(recipes)}


def write_catalog(catalog: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         suffix=".tmp", delete=False) as out:
            temporary = Path(out.name)
            json.dump(catalog, out, ensure_ascii=False, indent=2)
            out.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Preload the local Forever alchemy recipe catalog")
    parser.add_argument("--house", type=int, default=2, help="US provider house key (default: 2)")
    args = parser.parse_args()
    if args.house <= 0:
        parser.error("--house must be positive")
    extras = json.loads(EXTRA_PATH.read_text(encoding="utf-8"))
    if not isinstance(extras, list):
        raise ValueError("Supplemental recipes must be a list")
    provider = Provider()
    try:
        catalog = build_catalog(provider, args.house, extras)
    finally:
        provider.close()
    write_catalog(catalog, CATALOG_PATH)
    print(f"Saved {len(catalog['rows'])} recipes to {CATALOG_PATH}; source snapshot {catalog['source_as_of']}")


if __name__ == "__main__":
    main()
