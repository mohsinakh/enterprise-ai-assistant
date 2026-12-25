"""
Analytics Service — workload, velocity, and leave insights derived from mock data.
Production swap: pull from a data warehouse / BI layer.
"""

from config import today as current_date
from data.mock_data import EMPLOYEES, TICKETS, LEAVE_RECORDS, SPRINT_HISTORY, PROJECTS


def get_workload_summary() -> dict:
    """Per-employee open ticket count, ranked busiest first."""
    counts = {eid: 0 for eid in EMPLOYEES}
    for t in TICKETS.values():
        if t["status"] in ("open", "in_progress") and t["assignee"] in counts:
            counts[t["assignee"]] += 1

    workload = [
        {
            "employee_id": eid,
            "name": EMPLOYEES[eid]["name"],
            "dept": EMPLOYEES[eid]["dept"],
            "open_tickets": count,
        }
        for eid, count in counts.items()
    ]
    workload.sort(key=lambda w: w["open_tickets"], reverse=True)

    busiest = workload[0] if workload and workload[0]["open_tickets"] > 0 else None
    summary = (
        f"{busiest['name']} ({busiest['dept']}) has the most open tickets: {busiest['open_tickets']}."
        if busiest else "No one currently has open tickets."
    )
    return {"workload": workload, "summary": summary}


def get_sprint_velocity(project_id: str | None = None) -> dict:
    """Average velocity and trend per project, from recent sprint history."""
    if project_id:
        project_ids = [project_id] if project_id in SPRINT_HISTORY else []
    else:
        project_ids = list(SPRINT_HISTORY.keys())

    projects = []
    for pid in project_ids:
        sprints = SPRINT_HISTORY[pid]
        completed = [s["completed"] for s in sprints]
        avg_velocity = round(sum(completed) / len(completed), 1)

        mid = max(len(completed) // 2, 1)
        first_half_avg = sum(completed[:mid]) / mid
        second_half = completed[mid:] or completed[:mid]
        second_half_avg = sum(second_half) / len(second_half)

        if second_half_avg > first_half_avg * 1.05:
            trend = "improving"
        elif second_half_avg < first_half_avg * 0.95:
            trend = "declining"
        else:
            trend = "stable"

        projects.append({
            "project_id": pid,
            "project_name": PROJECTS.get(pid, {}).get("name", pid),
            "sprints": sprints,
            "avg_velocity": avg_velocity,
            "trend": trend,
        })

    return {"projects": projects}


def get_leave_overview() -> dict:
    """Who is on leave today and who has upcoming leave."""
    today = current_date().isoformat()
    on_leave_today, upcoming_leave = [], []

    for rec in LEAVE_RECORDS:
        emp = EMPLOYEES.get(rec["employee_id"], {})
        entry = {**rec, "name": emp.get("name", "Unknown")}
        if rec["from"] <= today <= rec["to"]:
            on_leave_today.append(entry)
        elif rec["from"] > today:
            upcoming_leave.append(entry)

    summary = (
        f"{len(on_leave_today)} employee(s) on leave today; "
        f"{len(upcoming_leave)} upcoming leave record(s)."
    )
    return {
        "on_leave_today": on_leave_today,
        "upcoming_leave": upcoming_leave,
        "summary": summary,
    }
