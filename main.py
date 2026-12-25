"""
Enterprise AI Assistant: API and chat page.
Run:  bash run.sh
Chat: http://localhost:8000        API docs: http://localhost:8000/docs
"""

import logging
import secrets
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from config import API_KEY, CORS_ORIGINS, LLM_PROVIDER, MODEL, RATE_LIMIT_PER_MINUTE, today
from models.schemas import (
    AskRequest, AskResponse,
    SessionHistoryResponse, HistoryMessage, StatsResponse,
)
from agent.orchestrator import LLMError, run_agent
from agent.session      import (
    get_or_create_session, get_turn_count,
    clear_session, get_transcript, list_sessions,
)
from agent.memory import get_preferences, clear_preferences
from data import store
from data.mock_data import (
    TICKETS, EMPLOYEES, PROJECTS, MEETINGS,
    KB_ARTICLES, NOTIFICATION_LOG, get_ticket_stats,
)
from services.ticket_service       import search_tickets
from services.meeting_service      import get_upcoming_meetings
from services.knowledge_service    import search_knowledge_base, list_kb_categories
from services.notification_service import get_notification_log

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s | %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger("assistant")

VERSION = "3.0.0"
STATIC = Path(__file__).with_name("static")


# ── Access ────────────────────────────────────────────────────────────────
def require_key(request: Request) -> None:
    """Checks the shared API key. Without API_KEY in the settings the API is open."""
    if not API_KEY:
        return
    given = request.headers.get("x-api-key") or request.headers.get("authorization", "").removeprefix("Bearer ")
    if not secrets.compare_digest(given.encode(), API_KEY.encode()):
        raise HTTPException(status_code=401, detail="A valid access key is needed.")


_recent: dict[str, deque] = defaultdict(deque)


def limit_rate(request: Request) -> None:
    """At most RATE_LIMIT_PER_MINUTE questions per client address in any 60 seconds."""
    if RATE_LIMIT_PER_MINUTE <= 0:
        return
    now = time.monotonic()
    for client in [c for c, seen in _recent.items() if now - seen[-1] > 60]:
        del _recent[client]
    seen = _recent[request.client.host if request.client else "unknown"]
    while seen and now - seen[0] > 60:
        seen.popleft()
    if len(seen) >= RATE_LIMIT_PER_MINUTE:
        wait = int(60 - (now - seen[0])) + 1
        raise HTTPException(429, f"Too many questions. Try again in {wait} seconds.", {"Retry-After": str(wait)})
    seen.append(now)


# ── App ───────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Enterprise AI Assistant",
    description=(
        "Internal assistant that answers questions and gets things done through 14 tools: "
        "tickets, reports, meetings, people, company news and the knowledge base.\n\n"
        "Pass the same `session_id` across `/ask` calls to continue a conversation. "
        "Pass a stable `user_key` to keep a person's preferences between conversations."
    ),
    version=VERSION,
    contact={"name": "Mohsin Abbas Khan", "url": "https://mohsinkhan.online"},
    license_info={"name": "MIT"},
)
if CORS_ORIGINS:
    app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])

if not API_KEY:
    logger.warning("API_KEY is not set: anyone who can reach this server can use it.")


@app.middleware("http")
async def log_and_protect(request: Request, call_next):
    """One log line and an ID per request, and safe browser headers."""
    request_id = uuid.uuid4().hex[:12]
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error, request %s", request_id)
        response = JSONResponse({"detail": f"Something went wrong. Reference: {request_id}"}, 500)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if not request.url.path.startswith(("/docs", "/redoc")):   # those load scripts from a CDN
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    if request.url.path not in ("/health", "/ready"):
        logger.info("%s %s %s %.0fms %s", request.method, request.url.path, response.status_code,
                    (time.perf_counter() - start) * 1000, request_id)
    return response


# ============================================================================
# AI — core
# ============================================================================
@app.post("/ask", response_model=AskResponse, summary="Ask the AI assistant", tags=["AI"],
          dependencies=[Depends(require_key), Depends(limit_rate)])
async def ask(body: AskRequest):
    """
    Send any natural-language question or command.

    **What the assistant can do:**
    - 🎫 Create, update, and search tickets
    - 📊 Generate reports (ticket status, project health, sprint velocity, team overview)
    - 📅 Schedule meetings and check upcoming calendar
    - 👤 Look up employees
    - 📢 Fetch company announcements
    - 🔔 Send notifications via Slack/email/SMS
    - 📚 Search the internal knowledge base
    - 📈 Workload analytics and leave overview
    - 🧠 Remember your name, role, and preferences across sessions

    **Multi-turn memory:** pass the same `session_id` to continue a conversation.
    **Preference memory:** pass a stable `user_key` to recall saved preferences.
    """
    session_id = get_or_create_session(body.session_id)
    user_key   = body.user_key or session_id

    try:
        reply = await run_agent(question=body.question, session_id=session_id, user_key=user_key)
    except LLMError as e:
        headers = {"Retry-After": str(e.retry_after)} if e.retry_after else None
        raise HTTPException(status_code=e.status, detail=str(e), headers=headers)

    return AskResponse(
        answer=reply.answer,
        session_id=session_id,
        action_taken=reply.action_taken,      # type: ignore[arg-type]
        action_result=reply.action_result,
        actions=reply.actions,                # type: ignore[arg-type]
        turn=get_turn_count(session_id),
    )


# ============================================================================
# TICKETS
# ============================================================================
@app.get("/tickets", dependencies=[Depends(require_key)], summary="List / filter tickets", tags=["Tickets"])
async def list_tickets(
    status:   str | None = Query(None, description="open | in_progress | resolved | closed"),
    priority: str | None = Query(None, description="low | medium | high | critical"),
    tag:      str | None = Query(None, description="e.g. bug, ml, auth"),
    keyword:  str | None = Query(None, description="Search in title and description"),
):
    """Direct ticket query — no AI involved, instant response."""
    return search_tickets(keyword=keyword or "", status=status, priority=priority, tag=tag)


@app.get("/tickets/{ticket_id}", dependencies=[Depends(require_key)], summary="Get ticket by ID", tags=["Tickets"])
async def get_ticket(ticket_id: str):
    tid = ticket_id.upper()
    if tid not in TICKETS:
        raise HTTPException(status_code=404, detail=f"Ticket {tid} not found.")
    t = TICKETS[tid]
    return {**t, "assignee_name": EMPLOYEES.get(t["assignee"], {}).get("name", "Unknown")}


# ============================================================================
# MEETINGS
# ============================================================================
@app.get("/meetings", dependencies=[Depends(require_key)], summary="Upcoming meetings", tags=["Meetings"])
async def upcoming_meetings(
    employee: str | None = Query(None, description="Only this person's meetings: name or ID"),
):
    result = get_upcoming_meetings(employee_id=employee)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


# ============================================================================
# KNOWLEDGE BASE
# ============================================================================
@app.get("/kb/search", dependencies=[Depends(require_key)], summary="Search knowledge base", tags=["Knowledge Base"])
async def kb_search(
    q:        str           = Query(..., description="Search query"),
    category: str | None   = Query(None, description="it_support | finance | engineering | hr"),
):
    """Search KB articles directly (same engine as the AI tool)."""
    return search_knowledge_base(query=q, category=category)


@app.get("/kb/categories", dependencies=[Depends(require_key)], summary="List KB categories", tags=["Knowledge Base"])
async def kb_categories():
    return list_kb_categories()


@app.get("/kb/{article_id}", dependencies=[Depends(require_key)], summary="Get KB article by ID", tags=["Knowledge Base"])
async def get_kb_article(article_id: str):
    from services.knowledge_service import get_kb_article
    result = get_kb_article(article_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


# ============================================================================
# NOTIFICATIONS
# ============================================================================
@app.get("/notifications", dependencies=[Depends(require_key)], summary="Notification log", tags=["Notifications"])
async def notification_log(
    recipient_id: str | None = Query(None, description="Filter by employee ID"),
    limit:        int        = Query(20, description="Max results"),
):
    return get_notification_log(recipient_id=recipient_id, limit=limit)


# ============================================================================
# SESSIONS
# ============================================================================
@app.get(
    "/sessions/{session_id}/history",
    response_model=SessionHistoryResponse,
    dependencies=[Depends(require_key)],
    summary="Get conversation history",
    tags=["Sessions"],
)
async def session_history(session_id: str):
    history = get_transcript(session_id)
    if not history:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found or empty.")
    return SessionHistoryResponse(
        session_id=session_id,
        turn_count=get_turn_count(session_id),
        messages=[HistoryMessage(**m) for m in history],
    )


@app.delete("/sessions/{session_id}", dependencies=[Depends(require_key)], summary="Clear session memory", tags=["Sessions"])
async def delete_session(session_id: str):
    clear_session(session_id)
    return {"message": f"Session '{session_id}' cleared."}


@app.get("/sessions", dependencies=[Depends(require_key)], summary="List active sessions", tags=["Sessions"])
async def list_active_sessions():
    sessions = list_sessions()
    return {"sessions": sessions, "count": len(sessions)}


# ============================================================================
# USER PREFERENCES
# ============================================================================
@app.get("/preferences/{user_key}", dependencies=[Depends(require_key)], summary="Get user preferences", tags=["Preferences"])
async def user_preferences(user_key: str):
    prefs = get_preferences(user_key)
    if not prefs:
        raise HTTPException(status_code=404, detail=f"No preferences found for user '{user_key}'.")
    return {"user_key": user_key, "preferences": prefs}


@app.delete("/preferences/{user_key}", dependencies=[Depends(require_key)], summary="Clear user preferences", tags=["Preferences"])
async def clear_user_preferences(user_key: str):
    clear_preferences(user_key)
    return {"message": f"Preferences cleared for '{user_key}'."}


# ============================================================================
# STATS
# ============================================================================
@app.get("/stats", response_model=StatsResponse, dependencies=[Depends(require_key)], summary="System snapshot", tags=["Stats"])
async def stats():
    ts = get_ticket_stats()
    return StatsResponse(
        total_tickets=ts["total"],
        open_tickets=ts["open"] + ts["in_progress"],
        total_employees=len(EMPLOYEES),
        total_projects=len(PROJECTS),
        total_meetings=len(MEETINGS),
        total_kb_articles=len(KB_ARTICLES),
        notifications_sent=len(NOTIFICATION_LOG),
        total_sessions=len(list_sessions()),
    )


# ============================================================================
# HEALTH AND CHAT PAGE (open, so probes and the sign-in screen work)
# ============================================================================
@app.get("/health", include_in_schema=False)
async def health():
    """The process is up."""
    return {
        "status": "ok", "version": VERSION, "provider": LLM_PROVIDER, "model": MODEL,
        "today": today().isoformat(), "key_required": bool(API_KEY),
    }


@app.get("/ready", include_in_schema=False)
async def ready():
    """The process can serve requests: its database works."""
    try:
        store.ping()
    except Exception:
        logger.exception("Database check failed")
        raise HTTPException(status_code=503, detail="The database is not available.")
    return {"status": "ready"}


@app.get("/", include_in_schema=False)
async def chat_page():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
