"""
Enterprise AI Assistant — FastAPI entrypoint v2.0
Run:  bash run.sh
Docs: http://localhost:8000/docs
"""

import logging, sys, os
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from models.schemas import (
    AskRequest, AskResponse,
    SessionHistoryResponse, HistoryMessage, StatsResponse,
)
from agent.orchestrator import run_agent
from agent.session      import (
    get_or_create_session, get_turn_count,
    clear_session, get_history, list_sessions,
)
from agent.memory import get_preferences, clear_preferences
from data.mock_data import (
    TICKETS, EMPLOYEES, PROJECTS, MEETINGS,
    KB_ARTICLES, NOTIFICATION_LOG, get_ticket_stats,
)
from services.ticket_service       import search_tickets
from services.knowledge_service    import search_knowledge_base, list_kb_categories
from services.notification_service import get_notification_log

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Enterprise AI Assistant",
    description=(
        "AI-powered internal assistant backed by **Llama 3.1 (local via Ollama)**.\n\n"
        "**14 tools** across 6 domains: tickets, reports, meetings, people, company info, and knowledge base.\n\n"
        "Pass the same `session_id` across `/ask` calls to maintain conversation memory. "
        "Pass a stable `user_key` to enable cross-session preference memory."
    ),
    version="2.0.0",
    contact={"name": "Mohsin Abbas Khan", "url": "https://mohsinkhan.online"},
    license_info={"name": "MIT"},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled error: %s", exc, exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


# ============================================================================
# AI — core
# ============================================================================
@app.post("/ask", response_model=AskResponse, summary="Ask the AI assistant", tags=["AI"])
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
    user_key   = body.user_key or session_id   # fall back to session_id as user key

    try:
        answer, action_taken, action_result = await run_agent(
            question=body.question,
            session_id=session_id,
            user_key=user_key,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return AskResponse(
        answer=answer,
        session_id=session_id,
        action_taken=action_taken,      # type: ignore[arg-type]
        action_result=action_result,
        turn=get_turn_count(session_id),
    )


# ============================================================================
# TICKETS
# ============================================================================
@app.get("/tickets", summary="List / filter tickets", tags=["Tickets"])
async def list_tickets(
    status:   str | None = Query(None, description="open | in_progress | resolved | closed"),
    priority: str | None = Query(None, description="low | medium | high | critical"),
    tag:      str | None = Query(None, description="e.g. bug, ml, auth"),
    keyword:  str | None = Query(None, description="Search in title and description"),
):
    """Direct ticket query — no AI involved, instant response."""
    return search_tickets(keyword=keyword or "", status=status, priority=priority, tag=tag)


@app.get("/tickets/{ticket_id}", summary="Get ticket by ID", tags=["Tickets"])
async def get_ticket(ticket_id: str):
    tid = ticket_id.upper()
    if tid not in TICKETS:
        raise HTTPException(status_code=404, detail=f"Ticket {tid} not found.")
    t = TICKETS[tid]
    return {**t, "assignee_name": EMPLOYEES.get(t["assignee"], {}).get("name", "Unknown")}


# ============================================================================
# KNOWLEDGE BASE
# ============================================================================
@app.get("/kb/search", summary="Search knowledge base", tags=["Knowledge Base"])
async def kb_search(
    q:        str           = Query(..., description="Search query"),
    category: str | None   = Query(None, description="it_support | finance | engineering | hr"),
):
    """Search KB articles directly (same engine as the AI tool)."""
    return search_knowledge_base(query=q, category=category)


@app.get("/kb/categories", summary="List KB categories", tags=["Knowledge Base"])
async def kb_categories():
    return list_kb_categories()


@app.get("/kb/{article_id}", summary="Get KB article by ID", tags=["Knowledge Base"])
async def get_kb_article(article_id: str):
    from services.knowledge_service import get_kb_article
    result = get_kb_article(article_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


# ============================================================================
# NOTIFICATIONS
# ============================================================================
@app.get("/notifications", summary="Notification log", tags=["Notifications"])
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
    summary="Get conversation history",
    tags=["Sessions"],
)
async def session_history(session_id: str):
    history = get_history(session_id)
    if not history:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found or empty.")
    return SessionHistoryResponse(
        session_id=session_id,
        turn_count=get_turn_count(session_id),
        messages=[HistoryMessage(**m) for m in history],
    )


@app.delete("/sessions/{session_id}", summary="Clear session memory", tags=["Sessions"])
async def delete_session(session_id: str):
    clear_session(session_id)
    return {"message": f"Session '{session_id}' cleared."}


@app.get("/sessions", summary="List active sessions", tags=["Sessions"])
async def list_active_sessions():
    sessions = list_sessions()
    return {"sessions": sessions, "count": len(sessions)}


# ============================================================================
# USER PREFERENCES
# ============================================================================
@app.get("/preferences/{user_key}", summary="Get user preferences", tags=["Preferences"])
async def user_preferences(user_key: str):
    prefs = get_preferences(user_key)
    if not prefs:
        raise HTTPException(status_code=404, detail=f"No preferences found for user '{user_key}'.")
    return {"user_key": user_key, "preferences": prefs}


@app.delete("/preferences/{user_key}", summary="Clear user preferences", tags=["Preferences"])
async def clear_user_preferences(user_key: str):
    clear_preferences(user_key)
    return {"message": f"Preferences cleared for '{user_key}'."}


# ============================================================================
# STATS
# ============================================================================
@app.get("/stats", response_model=StatsResponse, summary="System snapshot", tags=["Stats"])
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
# HEALTH
# ============================================================================
@app.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok", "version": "2.0.0", "model": os.getenv("OLLAMA_MODEL", "llama3.1")}
