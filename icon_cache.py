import argparse
import json
import logging
import os
import tempfile
from pathlib import Path

import httpx

from collector import PAGE_SIZE, Provider
from db import connection, execute, init_db
from recipe_catalog import CATALOG_PATH


ICON_DIR = Path(__file__).resolve().parent / "icon_cache"
log = logging.getLogger("icon-cache")


def recipe_item_ids(provider: Provider, house: int) -> set[int]:
    result: set[int] = set()
    offset = 0
    snapshot = None
    while True:
        data = provider.get(f"/v1/houses/{house}/crafting",
                            {"profession": 171, "limit": PAGE_SIZE, "offset": offset})
        if data["house"]["house_key"] != house or data["house"]["region"] != "us":
            raise ValueError("Provider returned a different market")
        if snapshot is None:
            snapshot = data["as_of"]
        if not snapshot or data["as_of"] != snapshot:
            raise ValueError("Provider snapshot changed during recipe pagination")
        rows = data["rows"]
        for row in rows:
            item = row.get("item")
            if item:
                result.add(item["item_id"])
                result.update(reagent["item_id"] for reagent in row["reagents"])
        offset += len(rows)
        if offset >= data["total"]:
            break
        if not rows:
            raise ValueError("Provider returned an incomplete recipe page")
    if any(not isinstance(item, int) or isinstance(item, bool) or item <= 0 for item in result):
        raise ValueError("Provider returned an invalid item ID")
    return result


def preload(provider: Provider, item_ids: set[int], directory: Path, refresh: bool = False) -> tuple[int, list[int]]:
    directory.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    missing: list[int] = []
    for position, item_id in enumerate(sorted(item_ids), 1):
        if not isinstance(item_id, int) or isinstance(item_id, bool) or item_id <= 0:
            raise ValueError(f"Invalid item ID: {item_id!r}")
        path = directory / f"{item_id}.jpg"
        if path.is_file() and not refresh:
            with path.open("rb") as cached:
                cached.seek(0, os.SEEK_END)
                size = cached.tell()
                if size >= 4:
                    cached.seek(0)
                    start = cached.read(2)
                    cached.seek(-2, os.SEEK_END)
                    if start == b"\xff\xd8" and cached.read(2) == b"\xff\xd9":
                        continue
            log.warning("Replacing invalid cached icon for item %s", item_id)
        try:
            response = provider.request(f"/v1/items/{item_id}/icon")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 404:
                raise
            log.warning("No icon available for item %s", item_id)
            missing.append(item_id)
            continue
        content = response.content
        if response.headers.get("content-type", "").split(";")[0].strip().lower() != "image/jpeg" or not (
            content.startswith(b"\xff\xd8") and content.endswith(b"\xff\xd9")
        ):
            raise ValueError(f"Provider returned an invalid JPEG for item {item_id}")
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(dir=directory, suffix=".tmp", delete=False) as temp:
                temp_path = Path(temp.name)
                temp.write(content)
            os.replace(temp_path, path)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
        downloaded += 1
        if downloaded % 25 == 0:
            log.info("Downloaded %s icons (%s/%s items checked)", downloaded, position, len(item_ids))
    return downloaded, missing


def main() -> None:
    parser = argparse.ArgumentParser(description="Preload Forever AH item icons for this project")
    parser.add_argument("--house", type=int, default=2, help="US provider house key for recipes (default: 2)")
    parser.add_argument("--refresh", action="store_true", help="Download existing icons again")
    args = parser.parse_args()
    if args.house <= 0:
        parser.error("--house must be positive")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    init_db()
    with connection() as db:
        ids = {row["id"] for row in execute(db, "SELECT id FROM items").fetchall()}
    if not ids:
        raise ValueError("No market items found; run collector.py once first")
    provider = Provider()
    try:
        if CATALOG_PATH.is_file():
            catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
            for recipe in catalog["rows"]:
                ids.add(recipe["item"]["item_id"])
                ids.update(reagent["item_id"] for reagent in recipe["reagents"])
        else:
            ids.update(recipe_item_ids(provider, args.house))
        log.info("Checking %s market and recipe item icons", len(ids))
        count, missing = preload(provider, ids, ICON_DIR, args.refresh)
    finally:
        provider.close()
    log.info("Downloaded %s icons into %s; %s unavailable", count, ICON_DIR, len(missing))
    if missing:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
