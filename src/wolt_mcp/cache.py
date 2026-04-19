"""Tiny SQLite-backed TTL cache for Wolt API responses."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

from platformdirs import user_cache_dir

_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    expires_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS entries_expires_idx ON entries (expires_at);
"""


def _resolve_cache_dir() -> Path:
    override = os.environ.get("WOLT_CACHE_DIR")
    base = Path(override) if override else Path(user_cache_dir("wolt-mcp", "wolt-mcp"))
    base.mkdir(parents=True, exist_ok=True)
    return base


class TTLCache:
    """SQLite-backed cache. Safe for single-process use; not for multi-writer concurrency."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or (_resolve_cache_dir() / "cache.sqlite")
        self._conn = sqlite3.connect(self._path, isolation_level=None)
        self._conn.executescript(_SCHEMA)

    def get(self, key: str) -> Any | None:
        row = self._conn.execute(
            "SELECT value, expires_at FROM entries WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        value, expires_at = row
        if expires_at < time.time():
            self._conn.execute("DELETE FROM entries WHERE key = ?", (key,))
            return None
        return json.loads(value)

    def set(self, key: str, value: Any, ttl_seconds: float) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO entries (key, value, expires_at) VALUES (?, ?, ?)",
            (key, json.dumps(value), time.time() + ttl_seconds),
        )

    def purge_expired(self) -> int:
        cur = self._conn.execute("DELETE FROM entries WHERE expires_at < ?", (time.time(),))
        return cur.rowcount or 0

    def close(self) -> None:
        self._conn.close()
