import os
import sqlite3
from contextlib import contextmanager


DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./market.db")


@contextmanager
def connection():
    if DATABASE_URL.startswith("sqlite:///"):
        db = sqlite3.connect(DATABASE_URL[len("sqlite:///"):], timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()
    elif DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg://")):
        import psycopg
        from psycopg.rows import dict_row

        url = DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)
        with psycopg.connect(url, row_factory=dict_row) as db:
            yield db
    else:
        raise ValueError("DATABASE_URL must use sqlite:/// or postgresql://")


def execute(db, statement, params=()):
    if not isinstance(db, sqlite3.Connection):
        statement = statement.replace("?", "%s")
    return db.execute(statement, params)


def init_db():
    with connection() as db:
        postgres = not isinstance(db, sqlite3.Connection)
        if postgres:
            execute(db, "SELECT pg_advisory_xact_lock(1987654321)")
        else:
            execute(db, "BEGIN IMMEDIATE")
        serial = "BIGSERIAL PRIMARY KEY" if postgres else "INTEGER PRIMARY KEY"
        statements = [
            """CREATE TABLE IF NOT EXISTS houses (
                key INTEGER PRIMARY KEY, house_id INTEGER NOT NULL,
                name VARCHAR(100) NOT NULL, snapshot_at VARCHAR(40) NOT NULL, batch_id VARCHAR(32))""",
            """CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY, name VARCHAR(200) NOT NULL,
                category VARCHAR(20) NOT NULL, vendor_sell BIGINT)""",
            f"""CREATE TABLE IF NOT EXISTS observations (
                id {serial}, house_key INTEGER NOT NULL REFERENCES houses(key),
                item_id INTEGER NOT NULL REFERENCES items(id), observed_at VARCHAR(40) NOT NULL,
                min_unit BIGINT, median_unit BIGINT, mean_unit BIGINT, market_value BIGINT, quantity INTEGER, listings INTEGER,
                sold_per_day FLOAT, change_pct FLOAT,
                UNIQUE(house_key, item_id, observed_at))""",
            """CREATE TABLE IF NOT EXISTS market_presence (
                house_key INTEGER NOT NULL REFERENCES houses(key),
                item_id INTEGER NOT NULL REFERENCES items(id), seen_at VARCHAR(40) NOT NULL,
                current_at VARCHAR(40), batch_id VARCHAR(32),
                PRIMARY KEY(house_key, item_id))""",
            f"""CREATE TABLE IF NOT EXISTS collection_runs (
                id {serial}, house_key INTEGER NOT NULL, finished_at VARCHAR(40) NOT NULL,
                status VARCHAR(10) NOT NULL, message VARCHAR(500))""",
            """CREATE TABLE IF NOT EXISTS refresh_state (
                house_key INTEGER PRIMARY KEY, owner VARCHAR(64), heartbeat BIGINT,
                requested_at BIGINT, pending INTEGER NOT NULL DEFAULT 0,
                started_at BIGINT, finished_at BIGINT, running INTEGER NOT NULL DEFAULT 0,
                result VARCHAR(10))""",
            "CREATE INDEX IF NOT EXISTS ix_observations_house_item_time ON observations(house_key, item_id, observed_at)",
            "CREATE INDEX IF NOT EXISTS ix_collection_runs_house_time ON collection_runs(house_key, finished_at)",
        ]
        for statement in statements:
            execute(db, statement)
        if postgres:
            execute(db, "ALTER TABLE observations ADD COLUMN IF NOT EXISTS mean_unit BIGINT")
            execute(db, "ALTER TABLE observations ADD COLUMN IF NOT EXISTS market_value BIGINT")
            execute(db, "ALTER TABLE houses ADD COLUMN IF NOT EXISTS batch_id VARCHAR(32)")
            execute(db, "ALTER TABLE market_presence ADD COLUMN IF NOT EXISTS current_at VARCHAR(40)")
            execute(db, "ALTER TABLE market_presence ADD COLUMN IF NOT EXISTS batch_id VARCHAR(32)")
        else:
            columns = {row["name"] for row in execute(db, "PRAGMA table_info(observations)").fetchall()}
            if "mean_unit" not in columns:
                execute(db, "ALTER TABLE observations ADD COLUMN mean_unit BIGINT")
            if "market_value" not in columns:
                execute(db, "ALTER TABLE observations ADD COLUMN market_value BIGINT")
            house_columns = {row["name"] for row in execute(db, "PRAGMA table_info(houses)").fetchall()}
            if "batch_id" not in house_columns:
                execute(db, "ALTER TABLE houses ADD COLUMN batch_id VARCHAR(32)")
            presence_columns = {row["name"] for row in execute(db, "PRAGMA table_info(market_presence)").fetchall()}
            if "current_at" not in presence_columns:
                execute(db, "ALTER TABLE market_presence ADD COLUMN current_at VARCHAR(40)")
            if "batch_id" not in presence_columns:
                execute(db, "ALTER TABLE market_presence ADD COLUMN batch_id VARCHAR(32)")
