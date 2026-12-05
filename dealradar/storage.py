"""SQLite storage: price history, sent alerts and small key/value state."""
from __future__ import annotations

import sqlite3
import threading
import time
from datetime import date

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (key TEXT, title TEXT, price INTEGER, source TEXT, ts INTEGER);
CREATE INDEX IF NOT EXISTS prices_key_ts ON prices(key, ts);
CREATE TABLE IF NOT EXISTS alerts (key TEXT, price INTEGER, ts INTEGER);
CREATE INDEX IF NOT EXISTS alerts_key ON alerts(key, ts);
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
"""


class Storage:
    def __init__(self, path: str = "dealradar.db") -> None:
        self._lock = threading.Lock()
        self.db = sqlite3.connect(path, timeout=30, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA busy_timeout=30000")
        self.db.executescript(SCHEMA)

    def record_price(self, key: str, title: str, price: int, source: str) -> None:
        with self._lock, self.db:
            self.db.execute("INSERT INTO prices VALUES (?,?,?,?,?)", (key, title, price, source, int(time.time())))

    def history(self, key: str, days: int = 90) -> list[tuple[str, int]]:
        """Daily lowest price for `key` over the last `days` days (oldest first, today excluded)."""
        since = int(time.time()) - days * 86400
        today = date.today().isoformat()
        with self._lock:
            rows = self.db.execute(
                "SELECT date(ts,'unixepoch','localtime') d, MIN(price) FROM prices "
                "WHERE key=? AND ts>=? GROUP BY d ORDER BY d", (key, since)).fetchall()
        return [(d, p) for d, p in rows if d != today]

    def already_alerted(self, key: str, price: int, realert_drop: float, days: int = 30) -> bool:
        """True if we alerted this item recently and the price has not dropped another `realert_drop`."""
        since = int(time.time()) - days * 86400
        with self._lock:
            row = self.db.execute("SELECT MIN(price) FROM alerts WHERE key=? AND ts>=?", (key, since)).fetchone()
        return bool(row and row[0]) and price > row[0] * (1 - realert_drop)

    def mark_alerted(self, key: str, price: int) -> None:
        with self._lock, self.db:
            self.db.execute("INSERT INTO alerts VALUES (?,?,?)", (key, price, int(time.time())))

    def kv_get(self, k: str, default: str | None = None) -> str | None:
        with self._lock:
            row = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return row[0] if row else default

    def kv_set(self, k: str, v: str) -> None:
        with self._lock, self.db:
            self.db.execute("INSERT INTO kv VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))

    def prune(self, keep_days: int = 120) -> None:
        cutoff = int(time.time()) - keep_days * 86400
        with self._lock, self.db:
            self.db.execute("DELETE FROM prices WHERE ts<?", (cutoff,))
