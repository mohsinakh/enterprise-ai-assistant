"""
Meeting Service — mock calendar/scheduling system.
Production swap: replace with Google Calendar API / Microsoft Graph (Outlook).
"""

from datetime import datetime

from config import today
from data.mock_data import MEETINGS, EMPLOYEES, next_meeting_id, resolve_employee
from data.store import save_record


def schedule_meeting(
    title: str,
    date: str,
    time: str,
    duration_min: int = 30,
    attendee_ids: list[str] | None = None,
    location: str = "Google Meet",
    agenda: str = "",
    organiser_id: str | None = None,
) -> dict:
    """
    Schedules a new meeting. Validates date (YYYY-MM-DD) and time (HH:MM) format.
    """
    try:
        datetime.strptime(date, "%Y-%m-%d")
        datetime.strptime(time, "%H:%M")
    except ValueError:
        return {
            "error": (
                f"Invalid date/time. Expected date='YYYY-MM-DD' and time='HH:MM' (24h), "
                f"got date='{date}', time='{time}'."
            )
        }

    attendee_ids = attendee_ids or []
    valid_attendees, not_invited = [], []
    for ref in attendee_ids:
        employee_id, problem = resolve_employee(ref)
        if problem:
            not_invited.append(problem)
        elif employee_id not in valid_attendees:
            valid_attendees.append(employee_id)
    organiser_id = resolve_employee(organiser_id)[0] if organiser_id else None

    meeting_id = next_meeting_id()
    meeting = {
        "id": meeting_id,
        "title": title,
        "date": date,
        "time": time,
        "duration_min": duration_min,
        "organiser": organiser_id,
        "attendees": valid_attendees,
        "location": location,
        "recurrence": "none",
        "agenda": agenda,
    }
    MEETINGS[meeting_id] = meeting
    save_record("meeting", meeting)

    organiser_name = EMPLOYEES[organiser_id]["name"] if organiser_id else "you"
    return {
        "meeting_id": meeting_id,
        "title": title,
        "date": date,
        "time": time,
        "duration_min": duration_min,
        "attendees": valid_attendees,
        "attendee_names": [EMPLOYEES[a]["name"] for a in valid_attendees],
        "not_invited": not_invited,
        "invitations_sent": False,
        "location": location,
        "message": f"Meeting '{title}' scheduled for {date} at {time}, organised by {organiser_name}. "
                   "The attendees have NOT been told: the user must tell them.",
    }


def get_upcoming_meetings(employee_id: str | None = None) -> dict:
    """Returns meetings from today on, optionally only those involving one employee."""
    meetings = [m for m in MEETINGS.values() if m["date"] >= today().isoformat()]
    if employee_id:
        employee_id, problem = resolve_employee(employee_id)
        if problem:
            return {"error": problem, "meetings": [], "count": 0}
        meetings = [
            m for m in meetings
            if employee_id in m["attendees"] or m["organiser"] == employee_id
        ]
    meetings = sorted(meetings, key=lambda m: (m["date"], m["time"]))
    return {"meetings": meetings, "count": len(meetings)}
