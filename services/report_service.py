"""
Report Service — generates structured business reports from mock data.
Production swap: pull from data warehouse / BI layer.
"""

from datetime import datetime, timezone
from data.mock_data import TICKETS, EMPLOYEES, PROJECTS, SPRINT_HISTORY, get_ticket_stats


def generate_ticket_report() -> dict:
    """Ticket status summary report."""
    stats = get_ticket_stats()
    open_tickets = [
        {
            "id": t["id"],
            "title": t["title"],
            "priority": t["priority"],
            "assignee": EMPLOYEES.get(t["assignee"], {}).get("name", "Unknown"),
        }
        for t in TICKETS.values()
        if t["status"] in ("open", "in_progress")
    ]
    return {
        "report_type": "ticket_status",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": (
            f"There are currently {stats['open']} open and {stats['in_progress']} in-progress tickets "
            f"out of {stats['total']} total. {stats['resolved']} have been resolved."
        ),
        "data": {
            "stats": stats,
            "open_tickets": open_tickets,
        },
    }


def generate_project_report(project_id: str | None = None) -> dict:
    """Project health report (all or specific)."""
    projects = (
        [PROJECTS[project_id]] if project_id and project_id in PROJECTS
        else list(PROJECTS.values())
    )

    summaries = []
    for p in projects:
        total = p["open_tickets"] + p["closed_tickets"]
        pct = round(p["closed_tickets"] / total * 100) if total else 0
        summaries.append({
            "id": p["id"],
            "project": p["name"],
            "status": p["status"],
            "completion_pct": pct,
            "velocity": p["velocity"],
            "deadline": p["deadline"],
            "budget_used_pct": p["budget_used_pct"],
            # High budget burn with low completion signals a project worth flagging.
            "at_risk": p["budget_used_pct"] >= 60 and pct < 50,
        })

    overall = (
        f"Tracking {len(projects)} active project(s). "
        + "; ".join(f"{s['project']}: {s['completion_pct']}% done" for s in summaries)
        + "."
    )

    return {
        "report_type": "project_health",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": overall,
        "data": {"projects": summaries},
    }


def generate_team_report() -> dict:
    """Team overview report."""
    depts: dict[str, list] = {}
    for emp in EMPLOYEES.values():
        depts.setdefault(emp["dept"], []).append(emp["name"])

    return {
        "report_type": "team_overview",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": f"The organisation has {len(EMPLOYEES)} employees across {len(depts)} departments.",
        "data": {"headcount_by_dept": {k: len(v) for k, v in depts.items()}, "departments": depts},
    }


def generate_sprint_velocity_report(project_id: str | None = None) -> dict:
    """Sprint-by-sprint velocity and trend, per project."""
    project_ids = (
        [project_id] if project_id and project_id in SPRINT_HISTORY
        else list(SPRINT_HISTORY.keys())
    )

    data = {}
    for pid in project_ids:
        sprints = SPRINT_HISTORY[pid]
        completed = [s["completed"] for s in sprints]
        avg_velocity = round(sum(completed) / len(completed), 1)
        data[pid] = {
            "project_name": PROJECTS.get(pid, {}).get("name", pid),
            "sprints": sprints,
            "avg_velocity": avg_velocity,
        }

    summary = (
        "; ".join(f"{d['project_name']}: avg velocity {d['avg_velocity']}" for d in data.values())
        or "No sprint history available."
    )

    return {
        "report_type": "sprint_velocity",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "data": data,
    }


REPORT_DISPATCH = {
    "ticket_status": generate_ticket_report,
    "project_health": generate_project_report,
    "team_overview": generate_team_report,
    "sprint_velocity": generate_sprint_velocity_report,
}


def generate_report(report_type: str, project_id: str | None = None) -> dict:
    """Main entry point. Falls back to ticket report if type unknown."""
    fn = REPORT_DISPATCH.get(report_type, generate_ticket_report)
    if report_type in ("project_health", "sprint_velocity") and project_id:
        return fn(project_id)  # type: ignore[call-arg]
    return fn()
