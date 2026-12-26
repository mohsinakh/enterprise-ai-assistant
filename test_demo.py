"""
Live demo: 16 questions that use all 14 tools, checked against a running server.

  bash run.sh          in one terminal
  make demo            in another

Each question says which tool should run. The script exits with 1 when one is missed.
Set API_KEY when the server needs a key. On Groq's free tier the run takes a few
minutes, because the assistant waits for the per-minute token limit.
"""

import json
import os
import sys
import time
import uuid

import httpx

BASE    = os.getenv("BASE_URL", "http://localhost:8000")
TIMEOUT = httpx.Timeout(timeout=180.0)
HEADERS = {"X-API-Key": os.getenv("API_KEY", "")}
USER    = f"demo-{uuid.uuid4().hex[:8]}"
session_id = None   # shared across tests for memory demo


passed, failed = 0, []


def ask(question: str) -> dict:
    global session_id
    started = time.perf_counter()
    try:
        resp = httpx.post(f"{BASE}/ask", timeout=TIMEOUT, headers=HEADERS,
                          json={"question": question, "user_key": USER, "session_id": session_id})
    except httpx.ConnectError:
        sys.exit(f"  Cannot reach {BASE}. Is the server running?")
    data = resp.json()
    if resp.status_code != 200:
        data = {"answer": f"HTTP {resp.status_code}: {data.get('detail')}", "failed": True}
    session_id = data.get("session_id", session_id)
    return {**data, "seconds": time.perf_counter() - started}


def show(label: str, data: dict, expect: str | None):
    """Passes when the expected tool ran without an error, or no tool ran if none is expected."""
    global passed
    actions = data.get("actions", [])
    ok = not data.get("failed") and "wasn't able to generate" not in data["answer"] and (
        any(a["name"] == expect and "error" not in a["result"] for a in actions) if expect else not actions)
    if ok:
        passed += 1
    else:
        failed.append(label)
    print(f"\n{'─'*60}")
    print(f"  {'PASS' if ok else 'FAIL'}  {label}  ({data['seconds']:.1f}s)")
    print(f"  Tools  : {', '.join(a['name'] for a in actions) or 'none'}")
    print(f"  Answer : {data['answer'][:400]}")


def direct(label: str, url: str):
    """Call a non-AI REST endpoint directly."""
    resp = httpx.get(f"{BASE}{url}", timeout=10, headers=HEADERS)
    print(f"\n{'─'*60}")
    print(f"  {label}  [GET {url}]")
    print(f"  Status : {resp.status_code}")
    snippet = json.dumps(resp.json())[:300]
    print(f"  Body   : {snippet}")


print("\n" + "="*60)
print("  Enterprise AI Assistant — Full Demo")
print("="*60)

# ── 1. Remember user preference ───────────────────────────────────────
show("1. Set user preference (my name is Mohsin, I'm an ML Engineer)",
     ask("My name is Mohsin and I'm an ML Engineer in the Data Science team. Please remember this."), expect="set_user_preference")

# ── 2. Knowledge base ─────────────────────────────────────────────────
show("2. Search knowledge base (how to reset password)",
     ask("How do I reset my company password?"), expect="search_knowledge_base")

# ── 3. Report — ticket status ─────────────────────────────────────────
show("3. Generate ticket status report",
     ask("Give me today's ticket status report"), expect="generate_report")

# ── 4. Report — project health ────────────────────────────────────────
show("4. Project health report",
     ask("Show me the project health report"), expect="generate_report")

# ── 5. Report — sprint velocity ───────────────────────────────────────
show("5. Sprint velocity for PRJ-01",
     ask("What is the sprint velocity trend for PRJ-01?"), expect="generate_report")

# ── 6. Ticket search ─────────────────────────────────────────────────
show("6. Search tickets tagged 'ml'",
     ask("Find all tickets tagged with ml"), expect="search_tickets")

# ── 7. Ambiguous query — should ask for clarification ────────────────
show("7. Ambiguous bug report (should ask clarifying question)",
     ask("something is broken in prod"), expect=None)

# ── 8. Follow-up — ticket creation ───────────────────────────────────
show("8. Follow-up with details → creates ticket",
     ask("The recommendations API returns 503 errors for 30% of requests. Started at 14:00 UTC. Critical priority."), expect="create_ticket")

# ── 9. Update ticket status ───────────────────────────────────────────
show("9. Update TKT-002 to resolved",
     ask("Mark TKT-002 as resolved — the dashboard slowness was fixed in last night's deploy"), expect="update_ticket_status")

# ── 10. Employee lookup ───────────────────────────────────────────────
show("10. Look up Ananya Patel",
     ask("Who is Ananya Patel and who does she report to?"), expect="lookup_employee")

# ── 11. Schedule meeting ──────────────────────────────────────────────
show("11. Schedule a meeting",
     ask("Schedule a 45-minute ML model review with Ananya and James on 2026-07-02 at 11:00. Agenda: accuracy regression."), expect="schedule_meeting")

# ── 12. Upcoming meetings ─────────────────────────────────────────────
show("12. Check upcoming meetings",
     ask("What meetings are coming up this week?"), expect="get_upcoming_meetings")

# ── 13. Announcements ────────────────────────────────────────────────
show("13. Pinned company announcements",
     ask("Show me any pinned company announcements"), expect="get_announcements")

# ── 14. Send notification ────────────────────────────────────────────
show("14. Send Slack notification to David Kim",
     ask("Send a Slack message to David Kim saying the production patch has been deployed successfully"), expect="send_notification")

# ── 15. Workload summary ──────────────────────────────────────────────
show("15. Workload summary — who is busiest?",
     ask("Who has the most open tickets right now?"), expect="get_workload_summary")

# ── 16. Leave overview ────────────────────────────────────────────────
show("16. Leave overview",
     ask("Who is on leave today or coming up soon?"), expect="get_leave_overview")

# ── Direct REST endpoints (no AI) ────────────────────────────────────
direct("REST: List high-priority tickets",       "/tickets?priority=high")
direct("REST: Get ticket TKT-001",               "/tickets/TKT-001")
direct("REST: Search KB for 'vpn'",              "/kb/search?q=vpn")
direct("REST: Notification log",                 "/notifications")
direct("REST: System stats",                     "/stats")
direct("REST: User preferences",                 f"/preferences/{USER}")

print(f"\n{'='*60}")
print(f"  {passed} of {passed + len(failed)} passed." + (f" Failed: {'; '.join(failed)}" if failed else ""))
print("="*60)
sys.exit(bool(failed))
