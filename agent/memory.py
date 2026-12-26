"""
User preferences that carry over between conversations, stored in SQLite.

user_key identifies the person. It comes from the API request, never from the
model, so a prompt cannot read or change somebody else's preferences.
"""

from data import store

# What the assistant may remember, and how the model is told about it.
PREFERENCE_LABELS = {
    "name": "User's name",
    "role": "Role",
    "dept": "Department",
    "timezone": "Timezone",
    "employee_id": "Employee ID",
    "preferred_channel": "Preferred notification channel",
    "notes": "Notes",
}


def get_preferences(user_key: str) -> dict:
    return dict(store.query("SELECT key, value FROM preferences WHERE user_key = ? ORDER BY rowid", (user_key,)))


def set_preference(user_key: str, key: str, value: str) -> dict:
    """Saves a fact. Notes add up; any other key keeps only the latest value."""
    if key == "notes":
        notes = (get_preference(user_key, "notes") or "").split("; ")
        value = "; ".join([n for n in notes if n and n != value] + [value])
    store.write(("INSERT OR REPLACE INTO preferences VALUES (?, ?, ?)", (user_key, key, str(value))))
    return {"updated": {key: value}, "all": get_preferences(user_key)}


def get_preference(user_key: str, key: str) -> str | None:
    return get_preferences(user_key).get(key)


def clear_preferences(user_key: str) -> None:
    store.write(("DELETE FROM preferences WHERE user_key = ?", (user_key,)))


def build_user_context_snippet(user_key: str) -> str:
    """Lines added to the system prompt, so the model knows who it is talking to."""
    prefs = get_preferences(user_key)
    return "\n".join(f"{label}: {prefs[key]}" for key, label in PREFERENCE_LABELS.items() if key in prefs)
