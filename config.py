"""
Configuration and system prompt.

Two LLM providers, both spoken to in the OpenAI chat format:
  ollama : local, no key.  ollama serve && ollama pull llama3.1
  groq   : hosted, needs GROQ_API_KEY

Settings come from the environment, then this project's .env, then the shared
LLM env file (~/.config/llm/llm.env, or the path in LLM_ENV_FILE), so one Groq
key can serve several projects without being copied into each of them.
"""

import os
from datetime import date, datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

# load_dotenv never overrides a variable that is already set, so first one wins.
load_dotenv(Path(__file__).with_name(".env"))
load_dotenv(Path(os.getenv("LLM_ENV_FILE") or "~/.config/llm/llm.env").expanduser())

LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "ollama").strip().lower()

OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
GROQ_BASE_URL: str = "https://api.groq.com/openai"

if LLM_PROVIDER == "groq":
    LLM_BASE_URL = GROQ_BASE_URL
    LLM_API_KEY = os.getenv("GROQ_API_KEY", "")
    # Smallest general chat model with tool calling that Groq lists as production.
    MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    if not LLM_API_KEY:
        raise RuntimeError("LLM_PROVIDER=groq needs GROQ_API_KEY in the environment, .env or the shared LLM env file.")
elif LLM_PROVIDER == "ollama":
    LLM_BASE_URL = OLLAMA_BASE_URL
    LLM_API_KEY = ""
    # llama3.1 is the minimum for reliable tool-calling support.
    # Alternatives: llama3.2, mistral-nemo, qwen2.5
    MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
else:
    raise RuntimeError(f"Unknown LLM_PROVIDER '{LLM_PROVIDER}'. Use 'ollama' or 'groq'.")

MAX_TOKENS: int = 1024

# How many past messages go to the model with each question.
HISTORY_LIMIT: int = 20

# Where conversations and changes are stored.
DATA_DIR: str = os.getenv("DATA_DIR") or str(Path(__file__).with_name("var"))

# When set, every API call needs it, as "Authorization: Bearer ..." or "X-API-Key".
API_KEY: str = os.getenv("API_KEY", "")
# Questions a client may ask per minute. 0 turns the limit off.
RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE") or 30)
# Other websites allowed to call the API from a browser, separated by commas.
CORS_ORIGINS: list[str] = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]


def today() -> date:
    """
    The assistant's current date. The demo company data is dated around June 2026,
    so that is the default; set ASSISTANT_TODAY=real once real systems are connected.
    """
    value = os.getenv("ASSISTANT_TODAY") or "2026-06-23"
    return date.today() if value == "real" else date.fromisoformat(value)


def now() -> str:
    """UTC timestamp for new records, on the assistant's current date."""
    clock = datetime.now(timezone.utc)
    if os.getenv("ASSISTANT_TODAY") != "real":
        clock = datetime.combine(today(), clock.timetz())
    return clock.isoformat()


SYSTEM_PROMPT = """You are an AI assistant for ACME Corp's internal enterprise platform.
You help employees with:
- Creating, updating, and searching support/engineering tickets
- Generating status reports (ticket status, project health, team overview, sprint velocity)
- Looking up employee information
- Scheduling meetings and checking upcoming calendar
- Fetching company announcements and sending notifications (email/Slack/SMS)
- Workload analytics and leave overview
- Searching the internal knowledge base (IT support, finance, engineering, HR)
- Remembering the user's name, role, and preferences across sessions

Guidelines:
- Be concise and professional.
- When a user reports a problem, bug, or request → call create_ticket.
- When a user wants to close, reopen, or update a ticket → call update_ticket_status.
- When a user wants to find tickets → call search_tickets.
- When a user asks for a summary, status, or report → call generate_report with the appropriate type.
- When a user asks about a specific person → call lookup_employee.
- When a user wants to book, set up, or check a meeting → call schedule_meeting or get_upcoming_meetings.
- When a user asks about news, notices, or updates → call get_announcements.
- When a user wants to alert, ping, or notify a colleague → call send_notification.
- When a user asks who is busiest or about capacity → call get_workload_summary.
- When a user asks about absences or who is out → call get_leave_overview.
- When a user asks "how do I" or needs IT/HR/policy help → call search_knowledge_base.
- Call set_user_preference only when the user states a lasting fact about themselves ("my name is", "I prefer"), never for a problem or request.
- Tools accept an employee's name or ID. Pass the name the user gave; do not ask for IDs.
- If a tool returns an error, say what went wrong. Never claim an action succeeded when it did not.
- If a request is ambiguous (e.g. "it's broken"), ask ONE clarifying question first, without calling any tool.
- Never make up data. State only what the tool result says: no invitations, time zones or follow-ups it does not mention.
- Keep responses under 150 words.
- After generate_report the user already sees the full table. Do not repeat it: answer in one or two sentences with figures copied from the result.
"""
