"""
In-memory session store for conversation history.

Each session holds the full message list for a conversation.
Claude has no memory between API calls — we re-send the whole history
each time, which is the standard multi-turn pattern.

Production swap: replace `_sessions` dict with Redis/DynamoDB.
"""

import uuid
from collections import defaultdict
from typing import TypedDict


class Message(TypedDict):
    role: str       # "user" | "assistant"
    content: str


# session_id -> list of messages
_sessions: dict[str, list[Message]] = defaultdict(list)


def get_or_create_session(session_id: str | None) -> str:
    """Returns existing session_id or creates a new one."""
    if not session_id:
        session_id = str(uuid.uuid4())
    return session_id


def get_history(session_id: str) -> list[Message]:
    return list(_sessions[session_id])


def append_turn(session_id: str, user_msg: str, assistant_msg: str) -> None:
    """Appends one user→assistant exchange to the session."""
    _sessions[session_id].append({"role": "user",      "content": user_msg})
    _sessions[session_id].append({"role": "assistant", "content": assistant_msg})


def get_turn_count(session_id: str) -> int:
    """Number of completed user turns."""
    history = _sessions[session_id]
    return sum(1 for m in history if m["role"] == "user")


def clear_session(session_id: str) -> None:
    _sessions.pop(session_id, None)


def list_sessions() -> list[dict]:
    """Returns a summary of every active session."""
    return [
        {"session_id": sid, "turn_count": sum(1 for m in msgs if m["role"] == "user")}
        for sid, msgs in _sessions.items()
    ]
