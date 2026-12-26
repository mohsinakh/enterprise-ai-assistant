"""
Mock enterprise data store.
In production each section maps to a real backend:
  EMPLOYEES  → HR system (Workday, BambooHR)
  TICKETS    → Jira / Linear
  PROJECTS   → Jira / Asana
  MEETINGS   → Google Calendar / Outlook
  ANNOUNCEMENTS → Confluence / Notion
  LEAVE      → HR leave-management module
"""

from data import store

# ---------------------------------------------------------------------------
# Employees
# ---------------------------------------------------------------------------
EMPLOYEES: dict[str, dict] = {
    "E001": {"id": "E001", "name": "Priya Sharma",   "dept": "Engineering",  "role": "Backend Engineer",   "email": "priya@acme.com",   "manager": "E002", "location": "Bangalore"},
    "E002": {"id": "E002", "name": "James Nguyen",   "dept": "Product",      "role": "Product Manager",    "email": "james@acme.com",   "manager": None,   "location": "Singapore"},
    "E003": {"id": "E003", "name": "Layla Hassan",   "dept": "QA",           "role": "QA Lead",            "email": "layla@acme.com",   "manager": "E002", "location": "Dubai"},
    "E004": {"id": "E004", "name": "David Kim",      "dept": "DevOps",       "role": "DevOps Engineer",    "email": "david@acme.com",   "manager": "E002", "location": "Seoul"},
    "E005": {"id": "E005", "name": "Ananya Patel",   "dept": "Data Science", "role": "ML Engineer",        "email": "ananya@acme.com",  "manager": "E002", "location": "Mumbai"},
    "E006": {"id": "E006", "name": "Carlos Rivera",  "dept": "Engineering",  "role": "Frontend Engineer",  "email": "carlos@acme.com",  "manager": "E001", "location": "Mexico City"},
    "E007": {"id": "E007", "name": "Sophie Martin",  "dept": "Design",       "role": "UX Designer",        "email": "sophie@acme.com",  "manager": "E002", "location": "Paris"},
}

# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------
TICKETS: dict[str, dict] = {
    "TKT-001": {
        "id": "TKT-001", "title": "Login page 500 error on Safari",
        "status": "open",        "priority": "high",
        "assignee": "E001",      "created_at": "2026-06-20T09:00:00Z",
        "updated_at": "2026-06-20T09:00:00Z",
        "tags": ["bug", "auth"],
        "description": "Users on Safari 17 get a 500 when submitting the login form.",
    },
    "TKT-002": {
        "id": "TKT-002", "title": "Slow dashboard load time",
        "status": "in_progress", "priority": "medium",
        "assignee": "E004",      "created_at": "2026-06-18T14:30:00Z",
        "updated_at": "2026-06-22T10:00:00Z",
        "tags": ["performance"],
        "description": "Dashboard takes 8–12 s to load for enterprise accounts.",
    },
    "TKT-003": {
        "id": "TKT-003", "title": "CSV export missing columns",
        "status": "resolved",    "priority": "low",
        "assignee": "E003",      "created_at": "2026-06-15T11:00:00Z",
        "updated_at": "2026-06-17T16:00:00Z",
        "tags": ["export", "data"],
        "description": "The exported CSV was missing the 'Region' and 'Segment' columns.",
    },
    "TKT-004": {
        "id": "TKT-004", "title": "Dark mode flicker on page load",
        "status": "open",        "priority": "low",
        "assignee": "E006",      "created_at": "2026-06-21T08:00:00Z",
        "updated_at": "2026-06-21T08:00:00Z",
        "tags": ["ui", "bug"],
        "description": "Brief white flash before dark mode activates on reload.",
    },
    "TKT-005": {
        "id": "TKT-005", "title": "ML model accuracy dropped 4%",
        "status": "in_progress", "priority": "high",
        "assignee": "E005",      "created_at": "2026-06-22T13:00:00Z",
        "updated_at": "2026-06-23T09:00:00Z",
        "tags": ["ml", "model", "accuracy"],
        "description": "Recommendation model accuracy dropped from 91% to 87% after last retraining.",
    },
}

# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------
PROJECTS: dict[str, dict] = {
    "PRJ-01": {
        "id": "PRJ-01", "name": "Platform Revamp Q3",
        "status": "active",  "team": ["E001", "E004", "E006"],
        "open_tickets": 4,   "closed_tickets": 12,
        "velocity": 18,
        "deadline": "2026-09-30",
        "budget_used_pct": 42,
        "description": "Full backend and frontend overhaul for the enterprise tier.",
    },
    "PRJ-02": {
        "id": "PRJ-02", "name": "ML Recommendation Engine",
        "status": "active",  "team": ["E005", "E002"],
        "open_tickets": 7,   "closed_tickets": 3,
        "velocity": 11,
        "deadline": "2026-08-15",
        "budget_used_pct": 68,
        "description": "Personalised product recommendations using collaborative filtering.",
    },
    "PRJ-03": {
        "id": "PRJ-03", "name": "Mobile App v2.0",
        "status": "planning", "team": ["E006", "E007"],
        "open_tickets": 0,   "closed_tickets": 0,
        "velocity": 0,
        "deadline": "2026-12-01",
        "budget_used_pct": 5,
        "description": "React Native rebuild of the iOS and Android apps.",
    },
}

# ---------------------------------------------------------------------------
# Meetings
# ---------------------------------------------------------------------------
MEETINGS: dict[str, dict] = {
    "MTG-001": {
        "id": "MTG-001", "title": "Weekly Engineering Standup",
        "date": "2026-06-24", "time": "10:00",
        "duration_min": 30,   "organiser": "E001",
        "attendees": ["E001", "E004", "E006"],
        "location": "Google Meet", "recurrence": "weekly",
        "agenda": "Sprint progress, blockers, deployments.",
    },
    "MTG-002": {
        "id": "MTG-002", "title": "Q3 Roadmap Review",
        "date": "2026-06-25", "time": "14:00",
        "duration_min": 60,   "organiser": "E002",
        "attendees": ["E001", "E002", "E003", "E004", "E005", "E006", "E007"],
        "location": "Conf Room A", "recurrence": "monthly",
        "agenda": "Review Q3 milestones, adjust timelines, budget check.",
    },
    "MTG-003": {
        "id": "MTG-003", "title": "ML Model Review",
        "date": "2026-06-26", "time": "11:30",
        "duration_min": 45,   "organiser": "E005",
        "attendees": ["E002", "E005"],
        "location": "Zoom", "recurrence": "biweekly",
        "agenda": "Accuracy regression analysis, retraining strategy.",
    },
}

# ---------------------------------------------------------------------------
# Announcements
# ---------------------------------------------------------------------------
ANNOUNCEMENTS: list[dict] = [
    {
        "id": "ANN-001", "title": "Office closure – 27 June 2026",
        "body": "All offices will be closed on 27 June for the regional public holiday. WFH is permitted.",
        "author": "HR Team", "date": "2026-06-20", "category": "hr", "pinned": True,
    },
    {
        "id": "ANN-002", "title": "New expense policy effective 1 July",
        "body": "The travel expense cap has been raised to $300/night for Tier-1 cities. Updated policy doc in Confluence.",
        "author": "Finance", "date": "2026-06-18", "category": "finance", "pinned": False,
    },
    {
        "id": "ANN-003", "title": "Security patch deployment – 28 June 02:00 UTC",
        "body": "A critical security patch will be applied to all production servers. Expect ~10 min downtime.",
        "author": "E004",   "date": "2026-06-23", "category": "engineering", "pinned": True,
    },
    {
        "id": "ANN-004", "title": "Hackathon 2026 — registrations open",
        "body": "The annual internal hackathon runs 15–16 August. Teams of 2–4. Register by 31 July.",
        "author": "E002",   "date": "2026-06-22", "category": "culture", "pinned": False,
    },
]

# ---------------------------------------------------------------------------
# Leave records
# ---------------------------------------------------------------------------
LEAVE_RECORDS: list[dict] = [
    {"employee_id": "E003", "from": "2026-06-27", "to": "2026-06-27", "type": "public_holiday", "status": "approved"},
    {"employee_id": "E006", "from": "2026-07-01", "to": "2026-07-05", "type": "annual",          "status": "approved"},
    {"employee_id": "E007", "from": "2026-06-24", "to": "2026-06-25", "type": "sick",            "status": "approved"},
]

# ---------------------------------------------------------------------------
# Sprint history (for velocity calculations)
# ---------------------------------------------------------------------------
SPRINT_HISTORY: dict[str, list[dict]] = {
    "PRJ-01": [
        {"sprint": 1, "planned": 20, "completed": 18},
        {"sprint": 2, "planned": 22, "completed": 19},
        {"sprint": 3, "planned": 20, "completed": 17},
        {"sprint": 4, "planned": 21, "completed": 18},
    ],
    "PRJ-02": [
        {"sprint": 1, "planned": 14, "completed": 11},
        {"sprint": 2, "planned": 13, "completed": 10},
        {"sprint": 3, "planned": 14, "completed": 12},
    ],
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def next_ticket_id() -> str:
    existing = [int(k.split("-")[1]) for k in TICKETS]
    return f"TKT-{(max(existing) + 1):03d}"

def next_meeting_id() -> str:
    existing = [int(k.split("-")[1]) for k in MEETINGS]
    return f"MTG-{(max(existing) + 1):03d}"

def get_ticket_stats() -> dict:
    statuses = [t["status"] for t in TICKETS.values()]
    priorities = [t["priority"] for t in TICKETS.values()]
    return {
        "total":       len(TICKETS),
        "open":        statuses.count("open"),
        "in_progress": statuses.count("in_progress"),
        "resolved":    statuses.count("resolved"),
        "critical":    priorities.count("critical"),
        "high":        priorities.count("high"),
        "medium":      priorities.count("medium"),
        "low":         priorities.count("low"),
    }


# ---------------------------------------------------------------------------
# Knowledge Base articles
# ---------------------------------------------------------------------------
KB_ARTICLES: list[dict] = [
    {
        "id": "KB-001", "title": "How to reset your password",
        "category": "it_support",
        "content": (
            "Go to accounts.acme.com → 'Forgot Password' → enter your work email. "
            "You will receive a reset link within 2 minutes. "
            "If you don't receive it, check your spam folder or contact IT at it@acme.com."
        ),
        "tags": ["password", "login", "account", "access"],
        "updated_at": "2026-05-10",
    },
    {
        "id": "KB-002", "title": "VPN setup guide (Mac & Windows)",
        "category": "it_support",
        "content": (
            "Download the Cisco AnyConnect client from the IT portal (portal.acme.com/vpn). "
            "Connect to vpn.acme.com using your LDAP credentials. "
            "MFA is required — approve the Duo push notification on your phone."
        ),
        "tags": ["vpn", "remote", "cisco", "network", "mfa"],
        "updated_at": "2026-04-22",
    },
    {
        "id": "KB-003", "title": "Expense reimbursement process",
        "category": "finance",
        "content": (
            "Submit receipts via Expensify within 30 days of purchase. "
            "Attach the original receipt (PDF or photo). "
            "Reimbursement is processed in the next payroll cycle (every 15th). "
            "Travel cap: $300/night Tier-1 cities, $180/night others. "
            "Meals: $60/day domestic, $90/day international."
        ),
        "tags": ["expense", "reimbursement", "travel", "finance", "receipt"],
        "updated_at": "2026-06-01",
    },
    {
        "id": "KB-004", "title": "On-call rotation policy",
        "category": "engineering",
        "content": (
            "Engineering on-call runs Monday–Sunday in weekly blocks. "
            "The rotation schedule is in PagerDuty under 'ACME Prod On-Call'. "
            "P1 incidents must be acknowledged within 15 minutes. "
            "Escalation: on-call engineer → team lead → Head of Engineering. "
            "Post-incident review is mandatory for all P1/P2 incidents within 48 hours."
        ),
        "tags": ["on-call", "pagerduty", "incident", "escalation", "sre"],
        "updated_at": "2026-06-10",
    },
    {
        "id": "KB-005", "title": "Requesting access to production systems",
        "category": "it_support",
        "content": (
            "Raise a ticket tagged 'access-request' in the internal ticketing system. "
            "Include: system name, required permission level, business justification. "
            "Approval required from your direct manager + the system owner. "
            "Access is reviewed quarterly — unused access is revoked automatically."
        ),
        "tags": ["access", "production", "permissions", "security", "approval"],
        "updated_at": "2026-03-15",
    },
    {
        "id": "KB-006", "title": "Deployment runbook — backend services",
        "category": "engineering",
        "content": (
            "1. Merge PR to main after 2 approvals. "
            "2. CI pipeline runs tests + builds Docker image (auto). "
            "3. Staging deploy triggers automatically on merge. "
            "4. Smoke test staging at staging.acme.com/health. "
            "5. Raise prod deploy request in #deployments Slack channel. "
            "6. Production deploy runs via GitHub Actions workflow 'deploy-prod'. "
            "7. Monitor error rates on Datadog for 15 minutes post-deploy."
        ),
        "tags": ["deploy", "deployment", "ci", "cd", "runbook", "production", "docker"],
        "updated_at": "2026-06-15",
    },
    {
        "id": "KB-007", "title": "Annual leave and time-off policy",
        "category": "hr",
        "content": (
            "Full-time employees receive 20 days annual leave per year. "
            "Leave must be approved by your manager at least 5 days in advance. "
            "Submit requests via the HR portal (hr.acme.com). "
            "Unused leave up to 5 days can be carried over to the next year. "
            "Sick leave is separate — up to 12 days per year, no approval needed."
        ),
        "tags": ["leave", "annual leave", "time off", "hr", "vacation", "sick"],
        "updated_at": "2026-01-10",
    },
    {
        "id": "KB-008", "title": "Code review guidelines",
        "category": "engineering",
        "content": (
            "All PRs require at least 2 approvals before merge. "
            "Reviewers should respond within 1 business day. "
            "Focus on: correctness, security, test coverage, readability. "
            "Use inline comments for specific line feedback. "
            "Avoid approving PRs with failing CI checks. "
            "Large PRs (>400 lines) should be split into smaller chunks."
        ),
        "tags": ["code review", "pr", "pull request", "github", "review"],
        "updated_at": "2026-05-20",
    },
]

# ---------------------------------------------------------------------------
# Notification log (mock sent notifications)
# ---------------------------------------------------------------------------
NOTIFICATION_LOG: list[dict] = []


def next_notification_id() -> str:
    return f"NOTIF-{len(NOTIFICATION_LOG) + 1:03d}"


# ---------------------------------------------------------------------------
# People, by ID, email or name
# ---------------------------------------------------------------------------
def find_employees(ref: str) -> list[dict]:
    """Everyone an ID, email or name can mean. A name may be shortened to its first three letters or more."""
    ref = " ".join(str(ref).lower().split())
    if not ref:
        return []
    people = list(EMPLOYEES.values())
    exact = [e for e in people if ref in (e["id"].lower(), e["email"].lower(), e["name"].lower())]
    if exact:
        return exact

    def fits(part: str, name: list[str]) -> bool:
        return part in name or (len(part) >= 3 and any(word.startswith(part) for word in name))

    return [e for e in people if all(fits(part, e["name"].lower().split()) for part in ref.split())]


def resolve_employee(ref: str) -> tuple[str | None, str | None]:
    """(employee ID, None), or (None, why it could not be resolved)."""
    found = find_employees(ref)
    if len(found) == 1:
        return found[0]["id"], None
    if found:
        return None, f"'{ref}' matches several employees: {', '.join(e['name'] for e in found)}."
    return None, f"Employee '{ref}' not found."


# ---------------------------------------------------------------------------
# Changes saved by earlier runs go on top of the demo data
# ---------------------------------------------------------------------------
TICKETS.update({r["id"]: r for r in store.load_records("ticket")})
MEETINGS.update({r["id"]: r for r in store.load_records("meeting")})
NOTIFICATION_LOG.extend(store.load_records("notification"))
