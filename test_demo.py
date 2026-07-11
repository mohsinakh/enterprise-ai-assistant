"""
Demo test script — covers all 14 tools end-to-end.
Run AFTER:  ollama serve  +  bash run.sh

Each test shows the question, waits for the response, and prints action_taken + answer.
"""

import httpx, json, sys, time

BASE    = "http://localhost:8000"
TIMEOUT = httpx.Timeout(timeout=180.0)
session_id = None   # shared across tests for memory demo


def ask(question: str, use_session: bool = True, user_key: str = "demo-user") -> dict:
    global session_id
    payload: dict = {"question": question, "user_key": user_key}
    if use_session and session_id:
        payload["session_id"] = session_id
    try:
        resp = httpx.post(f"{BASE}/ask", json=payload, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        session_id = data["session_id"]
        return data
    except httpx.ReadTimeout:
        print("  [TIMEOUT] Ollama is taking too long. Try: OLLAMA_MODEL=llama3.2 make run")
        sys.exit(1)
    except httpx.ConnectError:
        print("  [ERROR] Cannot reach http://localhost:8000 — is the server running?")
        sys.exit(1)


def show(label: str, data: dict):
    print(f"\n{'─'*60}")
    print(f"  {label}")
    print(f"  Action : {data.get('action_taken')}")
    print(f"  Turn   : {data.get('turn')}  |  Session: {data.get('session_id','')[:8]}…")
    print(f"  Answer : {data.get('answer', '')[:300]}")
    if data.get("action_result"):
        snippet = json.dumps(data["action_result"])[:200]
        print(f"  Result : {snippet}…" if len(snippet) >= 200 else f"  Result : {snippet}")


def direct(label: str, url: str):
    """Call a non-AI REST endpoint directly."""
    resp = httpx.get(f"{BASE}{url}", timeout=10)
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
     ask("My name is Mohsin and I'm an ML Engineer in the Data Science team. Please remember this."))
time.sleep(1)

# ── 2. Knowledge base ─────────────────────────────────────────────────
show("2. Search knowledge base (how to reset password)",
     ask("How do I reset my company password?"))
time.sleep(1)

# ── 3. Report — ticket status ─────────────────────────────────────────
show("3. Generate ticket status report",
     ask("Give me today's ticket status report"))
time.sleep(1)

# ── 4. Report — project health ────────────────────────────────────────
show("4. Project health report",
     ask("Show me the project health report"))
time.sleep(1)

# ── 5. Report — sprint velocity ───────────────────────────────────────
show("5. Sprint velocity for PRJ-01",
     ask("What is the sprint velocity trend for PRJ-01?"))
time.sleep(1)

# ── 6. Ticket search ─────────────────────────────────────────────────
show("6. Search tickets tagged 'ml'",
     ask("Find all tickets tagged with ml"))
time.sleep(1)

# ── 7. Ambiguous query — should ask for clarification ────────────────
show("7. Ambiguous bug report (should ask clarifying question)",
     ask("something is broken in prod"))
time.sleep(1)

# ── 8. Follow-up — ticket creation ───────────────────────────────────
show("8. Follow-up with details → creates ticket",
     ask("The recommendations API returns 503 errors for 30% of requests. Started at 14:00 UTC. Critical priority."))
time.sleep(1)

# ── 9. Update ticket status ───────────────────────────────────────────
show("9. Update TKT-002 to resolved",
     ask("Mark TKT-002 as resolved — the dashboard slowness was fixed in last night's deploy"))
time.sleep(1)

# ── 10. Employee lookup ───────────────────────────────────────────────
show("10. Look up Ananya Patel",
     ask("Who is Ananya Patel and who does she report to?"))
time.sleep(1)

# ── 11. Schedule meeting ──────────────────────────────────────────────
show("11. Schedule a meeting",
     ask("Schedule a 45-minute ML model review with Ananya and James on 2026-07-02 at 11:00. Agenda: accuracy regression."))
time.sleep(1)

# ── 12. Upcoming meetings ─────────────────────────────────────────────
show("12. Check upcoming meetings",
     ask("What meetings are coming up this week?"))
time.sleep(1)

# ── 13. Announcements ────────────────────────────────────────────────
show("13. Pinned company announcements",
     ask("Show me any pinned company announcements"))
time.sleep(1)

# ── 14. Send notification ────────────────────────────────────────────
show("14. Send Slack notification to David Kim",
     ask("Send a Slack message to David Kim saying the production patch has been deployed successfully"))
time.sleep(1)

# ── 15. Workload summary ──────────────────────────────────────────────
show("15. Workload summary — who is busiest?",
     ask("Who has the most open tickets right now?"))
time.sleep(1)

# ── 16. Leave overview ────────────────────────────────────────────────
show("16. Leave overview",
     ask("Who is on leave today or coming up soon?"))

# ── Direct REST endpoints (no AI) ────────────────────────────────────
direct("REST: List high-priority tickets",       "/tickets?priority=high")
direct("REST: Get ticket TKT-001",               "/tickets/TKT-001")
direct("REST: Search KB for 'vpn'",              "/kb/search?q=vpn")
direct("REST: Notification log",                 "/notifications")
direct("REST: System stats",                     "/stats")
direct("REST: User preferences",                 "/preferences/demo-user")

print(f"\n{'='*60}")
print("  Demo complete.")
print("="*60)
