"""
User Preference Memory — persistent cross-session context across sessionsß.

Stores lightweight facts about a user (name, role, preferred channel, timezone)
so the AI can personalize responses without being told every time.

Production swap: persist to Redis HSET or a users table.
"""

# user_key → preference dict
# In production, user_key would come from auth (JWT sub / employee ID)
_preferences: dict[str, dict] = {}


def get_preferences(user_key: str) -> dict:
    return dict(_preferences.get(user_key, {}))


def set_preference(user_key: str, key: str, value: str) -> dict:
    if user_key not in _preferences:
        _preferences[user_key] = {}
    _preferences[user_key][key] = value
    return {"user_key": user_key, "updated": {key: value}, "all": _preferences[user_key]}


def get_preference(user_key: str, key: str) -> str | None:
    return _preferences.get(user_key, {}).get(key)


def clear_preferences(user_key: str) -> None:
    _preferences.pop(user_key, None)


def build_user_context_snippet(user_key: str) -> str:
    """
    Returns a short string injected into the system prompt
    so the model knows who it's talking to without re-asking.
    """
    prefs = _preferences.get(user_key, {})
    if not prefs:
        return ""
    parts = []
    if "name"     in prefs: parts.append(f"User's name: {prefs['name']}")
    if "role"     in prefs: parts.append(f"Role: {prefs['role']}")
    if "dept"     in prefs: parts.append(f"Department: {prefs['dept']}")
    if "timezone" in prefs: parts.append(f"Timezone: {prefs['timezone']}")
    if "employee_id" in prefs: parts.append(f"Employee ID: {prefs['employee_id']}")
    return "\n".join(parts)
