import time
from datetime import datetime

from db import connection, execute


AUTO_INTERVAL = 3600
SNAPSHOT_BUFFER = 180
RETRY_INTERVAL = 300
MIN_INTERVAL = 120
LEASE_SECONDS = 30


def timestamp() -> int:
    return int(time.time() * 1000)


def heartbeat(keys: list[int], owner: str) -> None:
    now = timestamp()
    with connection() as db:
        for key in keys:
            execute(db, "INSERT INTO refresh_state (house_key) VALUES (?) ON CONFLICT (house_key) DO NOTHING", (key,))
            row = execute(db, """UPDATE refresh_state SET owner=?, heartbeat=?,
                running=CASE WHEN owner=? THEN running ELSE 0 END
                WHERE house_key=? AND (owner IS NULL OR owner=? OR heartbeat<=?)
                RETURNING house_key""",
                (owner, now, owner, key, owner, now - LEASE_SECONDS * 1000)).fetchone()
            if row is None:
                raise RuntimeError(f"Another collector owns house {key}; run only one collector per market")


def release(keys: list[int], owner: str) -> None:
    with connection() as db:
        for key in keys:
            execute(db, """UPDATE refresh_state SET owner=NULL, heartbeat=NULL, running=0
                WHERE house_key=? AND owner=?""", (key, owner))


def begin_collection(key: int, owner: str) -> bool:
    now = timestamp()
    with connection() as db:
        house = execute(db, "SELECT snapshot_at FROM houses WHERE key=?", (key,)).fetchone()
        due = 0
        if house is not None:
            snapshot = datetime.fromisoformat(house["snapshot_at"].replace("Z", "+00:00"))
            if snapshot.tzinfo is None:
                raise ValueError(f"House {key} snapshot timestamp has no timezone")
            due = int(snapshot.timestamp() * 1000) + (AUTO_INTERVAL + SNAPSHOT_BUFFER) * 1000
        row = execute(db, """UPDATE refresh_state SET running=1, pending=0, started_at=?
            WHERE house_key=? AND owner=? AND heartbeat>? AND running=0
            AND (started_at IS NULL OR started_at<=?)
            AND (pending=1 OR started_at IS NULL OR (started_at<=? AND ?<=?))
            RETURNING house_key""",
            (now, key, owner, now - LEASE_SECONDS * 1000, now - MIN_INTERVAL * 1000,
             now - RETRY_INTERVAL * 1000, due, now)).fetchone()
        return row is not None


def assert_owner(db, key: int, owner: str) -> None:
    row = execute(db, """UPDATE refresh_state SET heartbeat=heartbeat
        WHERE house_key=? AND owner=? AND running=1 AND heartbeat>?
        RETURNING house_key""", (key, owner, timestamp() - LEASE_SECONDS * 1000)).fetchone()
    if row is None:
        raise RuntimeError(f"Collector lost ownership of house {key}; snapshot not saved")


def finish_collection(key: int, owner: str, success: bool) -> None:
    with connection() as db:
        row = execute(db, """UPDATE refresh_state SET running=0, finished_at=?, result=?
            WHERE house_key=? AND owner=? RETURNING house_key""",
            (timestamp(), "ok" if success else "error", key, owner)).fetchone()
        if row is None:
            raise RuntimeError(f"Collector lost ownership of house {key}")


def status(key: int) -> dict:
    now = timestamp()
    with connection() as db:
        row = execute(db, "SELECT * FROM refresh_state WHERE house_key=?", (key,)).fetchone()
    if row is None:
        return {"online": False, "running": False, "pending": False, "retry_after": 0, "finished_at": None}
    remaining = max(0, max(row["started_at"] or 0, row["requested_at"] or 0) + MIN_INTERVAL * 1000 - now)
    retry_after = (remaining + 999) // 1000
    return {"online": row["heartbeat"] is not None and row["heartbeat"] > now - LEASE_SECONDS * 1000,
            "running": bool(row["running"]), "pending": bool(row["pending"]),
            "retry_after": retry_after, "finished_at": row["finished_at"], "result": row["result"]}


def request_refresh(key: int) -> bool:
    now = timestamp()
    with connection() as db:
        row = execute(db, """UPDATE refresh_state SET requested_at=?, pending=1
            WHERE house_key=? AND heartbeat>? AND running=0 AND pending=0
            AND (started_at IS NULL OR started_at<=?)
            AND (requested_at IS NULL OR requested_at<=?)
            RETURNING house_key""",
            (now, key, now - LEASE_SECONDS * 1000, now - MIN_INTERVAL * 1000, now - MIN_INTERVAL * 1000)).fetchone()
        return row is not None
