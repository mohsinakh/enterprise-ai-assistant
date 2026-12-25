"""
SQLite persistence (standard library only).

Holds what must survive a restart: conversations, user preferences, and the
tickets, meetings and notifications the assistant creates or changes. The demo
company data in mock_data.py is the starting point; stored records go on top.

The file is DATA_DIR/assistant.db. One server process per database: records are
also kept in memory, so a second process would not see the first one's changes.
"""

import json
import sqlite3
import threading
from pathlib import Path

from config import DATA_DIR

_lock = threading.RLock()
_db: sqlite3.Connection | None = None

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, session_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL,
    actions TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS messages_session ON messages (session_id, id);
CREATE TABLE IF NOT EXISTS preferences (
    user_key TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY (user_key, key));
CREATE TABLE IF NOT EXISTS records (
    kind TEXT NOT NULL, id TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY (kind, id));
"""


def _connect() -> sqlite3.Connection:
    global _db
    if _db is None:
        folder = Path(DATA_DIR)
        folder.mkdir(parents=True, exist_ok=True)
        _db = sqlite3.connect(folder / "assistant.db", check_same_thread=False)
        _db.execute("PRAGMA journal_mode=WAL")
        _db.executescript(_SCHEMA)
    return _db


def query(sql: str, params: tuple = ()) -> list[tuple]:
    with _lock:
        return _connect().execute(sql, params).fetchall()


def write(*statements: tuple[str, tuple]) -> None:
    """Runs the statements in one transaction: all of them or none."""
    with _lock, _connect() as db:
        for sql, params in statements:
            db.execute(sql, params)


def save_record(kind: str, record: dict) -> None:
    write(("INSERT OR REPLACE INTO records VALUES (?, ?, ?)", (kind, record["id"], json.dumps(record))))


def load_records(kind: str) -> list[dict]:
    return [json.loads(body) for (body,) in query("SELECT body FROM records WHERE kind = ? ORDER BY rowid", (kind,))]


def ping() -> None:
    """Raises if the database cannot be used."""
    query("SELECT 1")
