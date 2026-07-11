"""
Ticket Service — mock Jira-like ticket system.
Production swap: replace with jira.JIRA() client or REST call.
"""

from datetime import datetime, timezone
from data.mock_data import TICKETS, EMPLOYEES, next_ticket_id

PRIORITY_MAP = {"critical": "critical", "high": "high", "medium": "medium", "low": "low"}
VALID_STATUSES = {"open", "in_progress", "resolved", "closed"}


def create_ticket(
    title: str,
    description: str,
    priority: str = "medium",
    assignee_id: str | None = None,
    tags: list[str] | None = None,
) -> dict:
    """
    Creates a new support/engineering ticket.
    Returns the created ticket dict.
    """
    priority = PRIORITY_MAP.get(priority.lower(), "medium")
    tags = tags or []

    # Auto-assign to first available employee if not specified
    if not assignee_id or assignee_id not in EMPLOYEES:
        assignee_id = "E001"  # default

    ticket_id = next_ticket_id()
    now = datetime.now(timezone.utc).isoformat()

    ticket = {
        "id": ticket_id,
        "title": title,
        "description": description,
        "status": "open",
        "priority": priority,
        "assignee": assignee_id,
        "tags": tags,
        "created_at": now,
        "updated_at": now,
    }

    # Persist to in-memory store (would be DB write in prod)
    TICKETS[ticket_id] = ticket

    assignee = EMPLOYEES[assignee_id]
    return {
        "ticket_id": ticket_id,
        "title": title,
        "priority": priority,
        "status": "open",
        "tags": tags,
        "assignee_name": assignee["name"],
        "created_at": now,
        "message": f"Ticket {ticket_id} created and assigned to {assignee['name']} ({assignee['email']}).",
    }


def update_ticket_status(ticket_id: str, new_status: str, comment: str = "") -> dict:
    """Updates the status of an existing ticket."""
    tid = ticket_id.upper()
    if tid not in TICKETS:
        return {"error": f"Ticket {tid} not found."}

    if new_status not in VALID_STATUSES:
        return {"error": f"Invalid status '{new_status}'. Must be one of: {sorted(VALID_STATUSES)}"}

    old_status = TICKETS[tid]["status"]
    TICKETS[tid]["status"] = new_status
    TICKETS[tid]["updated_at"] = datetime.now(timezone.utc).isoformat()

    message = f"Ticket {tid} moved from {old_status} to {new_status}."
    if comment:
        message += f" Comment: {comment}"

    return {
        "ticket_id": tid,
        "old_status": old_status,
        "new_status": new_status,
        "message": message,
    }


def search_tickets(
    keyword: str = "",
    status: str | None = None,
    priority: str | None = None,
    assignee_id: str | None = None,
    tag: str | None = None,
) -> dict:
    """Searches and filters tickets by keyword, status, priority, assignee, or tag."""
    kw = keyword.lower().strip()
    results = []

    for t in TICKETS.values():
        if status and t["status"] != status:
            continue
        if priority and t["priority"] != priority:
            continue
        if assignee_id and t["assignee"] != assignee_id:
            continue
        if tag and tag not in t.get("tags", []):
            continue
        if kw and kw not in t["title"].lower() and kw not in t["description"].lower():
            continue
        results.append({**t, "assignee_name": EMPLOYEES.get(t["assignee"], {}).get("name", "Unknown")})

    return {"count": len(results), "tickets": results}


def get_open_tickets() -> list[dict]:
    """Returns all non-resolved tickets with assignee name resolved."""
    result = []
    for t in TICKETS.values():
        if t["status"] != "resolved":
            assignee = EMPLOYEES.get(t["assignee"], {})
            result.append({**t, "assignee_name": assignee.get("name", "Unassigned")})
    return result
