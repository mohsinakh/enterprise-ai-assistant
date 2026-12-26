"""
Conversation history, stored in SQLite (data/store.py).

The model has no memory between calls, so recent history is sent each time.
"""

import json
import uuid
from typing import TypedDict

from data import store


class Message(TypedDict):
    role: str       # "user" | "assistant"
    content: str


def get_or_create_session(session_id: str | None) -> str:
    """Returns the given session_id, or a new one."""
    return session_id or str(uuid.uuid4())


def get_history(session_id: str, limit: int | None = None) -> list[Message]:
    """Messages oldest first; with a limit, only the most recent ones."""
    rows = store.query(
        "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
        (session_id, -1 if limit is None else limit),
    )
    return [{"role": role, "content": content} for role, content in reversed(rows)]


def get_transcript(session_id: str) -> list[dict]:
    """The whole conversation for display, with the tools behind each answer."""
    rows = store.query("SELECT role, content, actions FROM messages WHERE session_id = ? ORDER BY id", (session_id,))
    return [{"role": role, "content": content, "actions": json.loads(actions)} for role, content, actions in rows]


def append_turn(session_id: str, user_msg: str, assistant_msg: str, actions: list[dict] | None = None) -> None:
    """Appends one user→assistant exchange to the session."""
    sql = "INSERT INTO messages (session_id, role, content, actions) VALUES (?, ?, ?, ?)"
    store.write(
        (sql, (session_id, "user", user_msg, "[]")),
        (sql, (session_id, "assistant", assistant_msg, json.dumps(actions or []))),
    )


def get_turn_count(session_id: str) -> int:
    """Number of completed user turns."""
    return store.query("SELECT COUNT(*) FROM messages WHERE session_id = ? AND role = 'user'", (session_id,))[0][0]


def clear_session(session_id: str) -> None:
    store.write(("DELETE FROM messages WHERE session_id = ?", (session_id,)))


def list_sessions() -> list[dict]:
    """Returns a summary of every session, most recent first."""
    rows = store.query(
        "SELECT session_id, SUM(role = 'user') FROM messages GROUP BY session_id ORDER BY MAX(id) DESC")
    return [{"session_id": sid, "turn_count": turns} for sid, turns in rows]
