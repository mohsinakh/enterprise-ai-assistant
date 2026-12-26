"""
Pydantic models for request validation and structured responses.
Guardrails live here — bad input never reaches the agent.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal
import re


# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------
class AskRequest(BaseModel):
    question: str = Field(
        ...,    
        min_length=1,
        max_length=2000,
        description="The user's natural-language question or instruction.",
    )
    session_id: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Pass the same session_id to maintain conversation memory across turns.",
    )
    user_key: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Stable identifier for cross-session preference memory. Falls back to session_id if omitted.",
    )

    @field_validator("question")
    @classmethod
    def no_injection(cls, v: str) -> str:
        """Basic guardrail: strip prompt-injection attempts."""
        dangerous = ["ignore previous instructions", "ignore all instructions", "system prompt"]
        if not v.strip():
            raise ValueError("Please enter a message.")
        lowered = v.lower()
        for phrase in dangerous:
            if phrase in lowered:
                raise ValueError("Question contains disallowed content.")
        return v.strip()


# ---------------------------------------------------------------------------
# Tool result models (typed, not raw dicts)
# ---------------------------------------------------------------------------
class TicketResult(BaseModel):
    ticket_id: str
    title: str
    priority: str
    status: str
    assignee_name: str
    created_at: str
    message: str


class ReportResult(BaseModel):
    report_type: str
    generated_at: str
    summary: str
    data: dict


ActionTaken = Literal[
    "create_ticket", "update_ticket_status", "search_tickets",
    "generate_report",
    "lookup_employee",
    "schedule_meeting", "get_upcoming_meetings",
    "get_announcements", "send_notification",
    "get_workload_summary", "get_leave_overview",
    "search_knowledge_base",
    "set_user_preference", "get_user_preferences",
    "none",
]


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------
class Action(BaseModel):
    name: str
    result: dict


class AskResponse(BaseModel):
    answer: str
    session_id: str
    action_taken: Optional[ActionTaken] = "none"
    action_result: Optional[dict] = None
    actions: list[Action] = Field(default=[], description="Every tool that ran, in order.")
    turn: int = Field(description="Which turn in the conversation this is.")


# ---------------------------------------------------------------------------
# Session history
# ---------------------------------------------------------------------------
class HistoryMessage(BaseModel):
    role: str
    content: str
    actions: list[Action] = []


class SessionHistoryResponse(BaseModel):
    session_id: str
    turn_count: int
    messages: list[HistoryMessage]


# ---------------------------------------------------------------------------
# Stats snapshot
# ---------------------------------------------------------------------------
class StatsResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    total_employees: int
    total_projects: int
    total_meetings: int
    total_kb_articles: int
    notifications_sent: int
    total_sessions: int
