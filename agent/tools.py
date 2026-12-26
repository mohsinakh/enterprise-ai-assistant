"""
Tool definitions — OpenAI / Ollama format.

14 tools across 6 domains:
  Tickets      : create_ticket, update_ticket_status, search_tickets
  Reports      : generate_report
  People       : lookup_employee
  Meetings     : schedule_meeting, get_upcoming_meetings
  Company      : get_announcements, send_notification
  Analytics    : get_workload_summary, get_leave_overview
  Knowledge    : search_knowledge_base
  Preferences  : set_user_preference, get_user_preferences
"""

from services.ticket_service       import create_ticket, update_ticket_status, search_tickets
from services.report_service       import generate_report
from services.meeting_service      import schedule_meeting, get_upcoming_meetings
from services.announcement_service import get_announcements
from services.notification_service import send_notification, get_notification_log
from services.analytics_service    import get_workload_summary, get_leave_overview
from services.knowledge_service    import search_knowledge_base
from agent.memory                  import PREFERENCE_LABELS, set_preference, get_preferences
from data.mock_data                import EMPLOYEES, find_employees


# ---------------------------------------------------------------------------
# Tool schemas
# ---------------------------------------------------------------------------
TOOL_SCHEMAS_OPENAI = [

    # ── Tickets ────────────────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": (
                "Creates a new support or engineering ticket. "
                "Use when the user reports a bug, feature request, or anything needing tracking. "
                "Infer a concise title and detailed description from the user's message."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title":       {"type": "string",  "description": "Short ticket title (max 80 chars)."},
                    "description": {"type": "string",  "description": "Detailed description of the issue."},
                    "priority":    {"type": "string",  "enum": ["low", "medium", "high", "critical"],
                                    "description": "Priority level. Default medium unless urgency is stated."},
                    "assignee_id": {"type": "string",  "description": "Employee name or ID. Optional."},
                    "tags":        {"type": "array",   "items": {"type": "string"},
                                    "description": "Optional tag list e.g. ['bug', 'auth']."},
                },
                "required": ["title", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_ticket_status",
            "description": (
                "Updates the status of an existing ticket. "
                "Use when the user wants to close, reopen, start, or mark a ticket resolved."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id":  {"type": "string", "description": "Ticket ID e.g. TKT-001."},
                    "new_status": {"type": "string", "enum": ["open", "in_progress", "resolved", "closed"]},
                    "comment":    {"type": "string", "description": "Optional reason for the change."},
                },
                "required": ["ticket_id", "new_status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_tickets",
            "description": (
                "Searches and filters tickets. "
                "Use when the user wants to find tickets by keyword, status, priority, assignee, or tag."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword":     {"type": "string", "description": "Search term for title/description."},
                    "status":      {"type": "string", "enum": ["open", "in_progress", "resolved", "closed"]},
                    "priority":    {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                    "assignee_id": {"type": "string", "description": "Employee name or ID."},
                    "tag":         {"type": "string", "description": "Filter by tag e.g. 'bug'."},
                },
                "required": [],
            },
        },
    },

    # ── Reports ────────────────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "generate_report",
            "description": (
                "Generates a structured business report. "
                "Use for summaries, status updates, overviews, or sprint data."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "report_type": {
                        "type": "string",
                        "enum": ["ticket_status", "project_health", "team_overview", "sprint_velocity"],
                        "description": (
                            "ticket_status: open/closed summary with priority breakdown. "
                            "project_health: completion %, velocity, budget, risk flags. "
                            "team_overview: headcount by department with locations. "
                            "sprint_velocity: sprint-by-sprint velocity and trends."
                        ),
                    },
                    "project_id": {"type": "string", "description": "Optional project ID filter (PRJ-01, PRJ-02, PRJ-03)."},
                },
                "required": ["report_type"],
            },
        },
    },

    # ── People ─────────────────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "lookup_employee",
            "description": "Look up an employee by name or ID. Returns role, department, email, manager, location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Employee name or ID (e.g. E003 or 'Layla')."},
                },
                "required": ["query"],
            },
        },
    },

    # ── Meetings ───────────────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "schedule_meeting",
            "description": "Schedules a new meeting. Use when the user wants to book, set up, or arrange a meeting.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title":        {"type": "string",  "description": "Meeting title."},
                    "date":         {"type": "string",  "description": "Date in YYYY-MM-DD."},
                    "time":         {"type": "string",  "description": "Start time in HH:MM (24h)."},
                    "duration_min": {"type": "integer", "description": "Duration in minutes. Default 30."},
                    "attendee_ids": {"type": "array",   "items": {"type": "string"},
                                     "description": "Names or IDs of the people to invite."},
                    "location":     {"type": "string",  "description": "Room or video link. Default 'Google Meet'."},
                    "agenda":       {"type": "string",  "description": "Meeting agenda."},
                    "organiser_id": {"type": "string",  "description": "Organiser's name or ID."},
                },
                "required": ["title", "date", "time"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_upcoming_meetings",
            "description": "Returns upcoming scheduled meetings. Use when asked about calendar or schedule.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "string", "description": "Name or ID. Leave out unless the user names a person."},
                },
                "required": [],
            },
        },
    },

    # ── Company ────────────────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "get_announcements",
            "description": "Fetches company announcements. Use when asked about news, notices, or company updates.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category":    {"type": "string",
                                    "enum": ["all", "hr", "finance", "engineering", "culture"]},
                    "pinned_only": {"type": "boolean", "description": "Return only pinned announcements."},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_notification",
            "description": (
                "Sends a notification (email, Slack, or SMS) to an employee. "
                "Use when the user wants to alert, ping, message, or notify a colleague."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "recipient_id": {"type": "string",  "description": "Recipient's name or ID."},
                    "message":      {"type": "string",  "description": "The notification message body."},
                    "channel":      {"type": "string",  "enum": ["email", "slack", "sms"],
                                     "description": "Delivery channel. Default 'slack'."},
                    "subject":      {"type": "string",  "description": "Subject line (used for email)."},
                    "priority":     {"type": "string",  "enum": ["low", "normal", "high", "urgent"],
                                     "description": "Message priority. Default 'normal'."},
                },
                "required": ["recipient_id", "message"],
            },
        },
    },

    # ── Analytics ──────────────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "get_workload_summary",
            "description": (
                "Returns per-employee open ticket count ranked by workload. "
                "Use when asked who is busiest, overloaded, or about team capacity."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_leave_overview",
            "description": "Returns who is on leave today and upcoming leave. Use when asked about absences or who is out.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },

    # ── Knowledge Base ─────────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "Searches the internal knowledge base / FAQ for help articles, runbooks, and policies. "
                "Use when the user asks 'how do I', 'what is the process for', or needs IT/HR/policy help."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query":    {"type": "string",  "description": "Search query — what the user needs help with."},
                    "category": {"type": "string",
                                 "enum": ["it_support", "finance", "engineering", "hr"],
                                 "description": "Optional category filter."},
                },
                "required": ["query"],
            },
        },
    },

    # ── User Preferences ───────────────────────────────────────────────────
    {
        "type": "function",
        "function": {
            "name": "set_user_preference",
            "description": (
                "Remembers a lasting fact the user states about themselves ('my name is', 'I prefer'). "
                "Call it once for each fact. Not for problems, requests or questions."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "key":   {"type": "string", "enum": list(PREFERENCE_LABELS)},
                    "value": {"type": "string", "description": "Value to store."},
                },
                "required": ["key", "value"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_user_preferences",
            "description": (
                "Retrieves saved preferences for the current user. "
                "Use when the assistant needs to recall the user's name, role, or other stored facts."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]


# ---------------------------------------------------------------------------
# Tool executor
# ---------------------------------------------------------------------------
_PARAMETERS = {t["function"]["name"]: t["function"]["parameters"] for t in TOOL_SCHEMAS_OPENAI}


def _convert(name: str, value, spec: dict):
    """The value in the type the tool declares. Small models mix up text, numbers and lists."""
    match spec["type"]:
        case "string" if isinstance(value, (str, int, float)):
            value = str(value)
            allowed = spec.get("enum")
            if allowed and value not in allowed:
                value = value.strip().lower().replace(" ", "_")
                if value not in allowed:
                    raise ValueError(f"{name} must be one of {allowed}")
            return value
        case "integer" if not isinstance(value, bool):
            return int(value)
        case "boolean" if isinstance(value, bool) or str(value).lower() in ("true", "false"):
            return str(value).lower() == "true"
        case "array":
            items = value.split(",") if isinstance(value, str) else value
            if isinstance(items, list) and all(isinstance(i, (str, int)) for i in items):
                return [str(i).strip() for i in items if str(i).strip()]
    raise ValueError(f"{name} must be of type {spec['type']}")


def check_arguments(tool_name: str, tool_input: dict) -> dict:
    """The arguments a tool declares, in their declared types. Raises ValueError otherwise."""
    if tool_name not in _PARAMETERS:
        raise ValueError(f"Unknown tool: '{tool_name}'")
    if not isinstance(tool_input, dict):
        raise ValueError("arguments must be an object")
    specs = _PARAMETERS[tool_name]["properties"]
    # Models send null for optional arguments they do not need.
    checked = {k: _convert(k, v, specs[k]) for k, v in tool_input.items() if k in specs and v is not None}
    missing = [k for k in _PARAMETERS[tool_name]["required"] if k not in checked]
    if missing:
        raise ValueError(f"missing {', '.join(missing)}")
    return checked


def _own_employee_ref(user_key: str) -> str | None:
    """How the user can be found in the directory, from what they told the assistant."""
    prefs = get_preferences(user_key)
    return prefs.get("employee_id") or prefs.get("name")


def execute_tool(tool_name: str, tool_input: dict, user_key: str) -> tuple[dict, str]:
    """Dispatches a tool call for one user. Returns (result_dict, action_name)."""

    match tool_name:
        case "create_ticket":
            return create_ticket(
                title=tool_input["title"],
                description=tool_input["description"],
                priority=tool_input.get("priority", "medium"),
                assignee_id=tool_input.get("assignee_id"),
                tags=tool_input.get("tags", []),
            ), "create_ticket"

        case "update_ticket_status":
            return update_ticket_status(
                ticket_id=tool_input["ticket_id"],
                new_status=tool_input["new_status"],
                comment=tool_input.get("comment", ""),
            ), "update_ticket_status"

        case "search_tickets":
            return search_tickets(
                keyword=tool_input.get("keyword", ""),
                status=tool_input.get("status"),
                priority=tool_input.get("priority"),
                assignee_id=tool_input.get("assignee_id"),
                tag=tool_input.get("tag"),
            ), "search_tickets"

        case "generate_report":
            return generate_report(
                report_type=tool_input["report_type"],
                project_id=tool_input.get("project_id"),
            ), "generate_report"

        case "lookup_employee":
            matches = [
                {**emp, "manager_name": EMPLOYEES.get(emp["manager"], {}).get("name")}
                for emp in find_employees(tool_input["query"])
            ]
            if matches:
                return {"employees": matches, "count": len(matches)}, "lookup_employee"
            return {"employees": [], "message": f"No employee found matching '{tool_input['query']}'"}, "lookup_employee"

        case "schedule_meeting":
            return schedule_meeting(
                title=tool_input["title"],
                date=tool_input["date"],
                time=tool_input["time"],
                duration_min=tool_input.get("duration_min", 30),
                attendee_ids=tool_input.get("attendee_ids", []),
                location=tool_input.get("location", "Google Meet"),
                agenda=tool_input.get("agenda", ""),
                organiser_id=tool_input.get("organiser_id") or _own_employee_ref(user_key),
            ), "schedule_meeting"

        case "get_upcoming_meetings":
            result = get_upcoming_meetings(employee_id=tool_input.get("employee_id"))
            if "error" in result:
                # Models often pass the user's own name, who may not be in the directory.
                result = {**get_upcoming_meetings(), "note": f"{result['error']} These are all upcoming meetings."}
            return result, "get_upcoming_meetings"

        case "get_announcements":
            return get_announcements(
                category=tool_input.get("category", "all"),
                pinned_only=tool_input.get("pinned_only", False),
            ), "get_announcements"

        case "send_notification":
            return send_notification(
                recipient_id=tool_input["recipient_id"],
                message=tool_input["message"],
                channel=tool_input.get("channel", "slack"),
                subject=tool_input.get("subject", ""),
                priority=tool_input.get("priority", "normal"),
            ), "send_notification"

        case "get_workload_summary":
            return get_workload_summary(), "get_workload_summary"

        case "get_leave_overview":
            return get_leave_overview(), "get_leave_overview"

        case "search_knowledge_base":
            return search_knowledge_base(
                query=tool_input["query"],
                category=tool_input.get("category"),
            ), "search_knowledge_base"

        case "set_user_preference":
            if tool_input["key"] not in PREFERENCE_LABELS:
                raise ValueError(f"key must be one of {list(PREFERENCE_LABELS)}")
            return set_preference(user_key, tool_input["key"], tool_input["value"]), "set_user_preference"

        case "get_user_preferences":
            return get_preferences(user_key), "get_user_preferences"

        case _:
            raise ValueError(f"Unknown tool: '{tool_name}'")
