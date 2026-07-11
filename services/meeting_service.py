"""
Meeting Service — mock calendar/scheduling system.
Production swap: replace with Google Calendar API / Microsoft Graph (Outlook).
"""

from datetime import datetime
from data.mock_data import MEETINGS, EMPLOYEES, next_meeting_id


def schedule_meeting(
    title: str,
    date: str,
    time: str,
    duration_min: int = 30,
    attendee_ids: list[str] | None = None,
    location: str = "Google Meet",
    agenda: str = "",
    organiser_id: str = "E001",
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
    valid_attendees = [a for a in attendee_ids if a in EMPLOYEES]
    organiser_id = organiser_id if organiser_id in EMPLOYEES else "E001"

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

    organiser_name = EMPLOYEES[organiser_id]["name"]
    return {
        "meeting_id": meeting_id,
        "title": title,
        "date": date,
        "time": time,
        "duration_min": duration_min,
        "attendees": valid_attendees,
        "location": location,
        "message": f"Meeting '{title}' scheduled for {date} at {time}, organised by {organiser_name}.",
    }


def get_upcoming_meetings(employee_id: str | None = None) -> dict:
    """Returns scheduled meetings, optionally filtered to those involving one employee."""
    meetings = list(MEETINGS.values())
    if employee_id:
        meetings = [
            m for m in meetings
            if employee_id in m["attendees"] or m["organiser"] == employee_id
        ]
    meetings = sorted(meetings, key=lambda m: (m["date"], m["time"]))
    return {"meetings": meetings, "count": len(meetings)}
