# Enterprise AI Assistant

> AI Solutions Engineer – 60-Minute Build Challenge Submission
> **Model: Llama 3.1 (local) via Ollama — no cloud API key required**

---

## Quick Start

```bash
# 1. Install Ollama  →  https://ollama.com
#    macOS:   brew install ollama
#    Linux:   curl -fsSL https://ollama.com/install.sh | sh

# 2. Pull the model and start the server
ollama pull llama3.1
ollama serve          # runs on http://localhost:11434

# 3. Install Python deps (includes pytest for the test suite)
pip install -r requirements.txt

# 4. (Optional) configure via .env
cp .env.example .env
# defaults: OLLAMA_BASE_URL=http://localhost:11434  OLLAMA_MODEL=llama3.1

# 5. Run the API
bash run.sh
# or directly: uvicorn main:app --reload

# 6. Interactive docs
open http://localhost:8000/docs

# 7. Run demo test cases (needs the API + Ollama running)
python test_demo.py

# 8. Run the automated test suite (no Ollama required)
pytest test_services.py test_api.py -v
```

### Recommended models (tool-calling support)
| Model | Pull command | Notes |
|---|---|---|
| `llama3.1` | `ollama pull llama3.1` | Best balance — default |
| `llama3.2` | `ollama pull llama3.2` | Smaller, faster |
| `qwen2.5` | `ollama pull qwen2.5` | Strong tool-calling |
| `mistral-nemo` | `ollama pull mistral-nemo` | Good alternative |

---

## Architecture

```
POST /ask
  │
  ├─ Pydantic validation + guardrail (models/schemas.py)
  │
  ├─ Session Manager → loads conversation history (agent/session.py)
  ├─ Preference Memory → recalls saved facts about the user (agent/memory.py)
  │
  ├─ Agent Orchestrator (agent/orchestrator.py)
  │     │
  │     ├─ Ollama /v1/chat/completions call #1 (OpenAI-compatible format)
  │     │     └─ tools: TOOL_SCHEMAS_OPENAI (agent/tools.py) — 14 tools
  │     │
  │     ├─ [if finish_reason == "tool_calls"] Tool Executor
  │     │     ├─ Tickets    → services/ticket_service.py
  │     │     ├─ Reports    → services/report_service.py
  │     │     ├─ Meetings   → services/meeting_service.py
  │     │     ├─ Company    → services/announcement_service.py, notification_service.py
  │     │     ├─ Analytics  → services/analytics_service.py
  │     │     ├─ Knowledge  → services/knowledge_service.py
  │     │     ├─ People     → data/mock_data.py
  │     │     └─ Preferences→ agent/memory.py
  │     │
  │     └─ [if tool used] Ollama call #2 (natural-language wrap-up)
  │
  └─ AskResponse (answer + action_taken + action_result + session_id + turn)
```

---

## Engineering Improvement: API / Tool Calling (via Ollama)

**Basic approach:** Parse the user's intent from LLM output using regex or `if "create ticket" in response`.

**This implementation:** Llama 3.1 (local, via Ollama) natively decides which tool to invoke and populates structured JSON arguments. Zero brittle string parsing. Fully offline — no cloud API key.

**What changed vs a basic implementation:**
- `TOOL_SCHEMAS_OPENAI` in `agent/tools.py` — 14 OpenAI-compatible function definitions that Ollama understands, across 6 domains (tickets, reports, meetings, company, analytics, knowledge base, preferences).
- Orchestrator checks `finish_reason == "tool_calls"` and parses `message.tool_calls[0].function.arguments` (a JSON string).
- Tool result is sent back as a `role: "tool"` message, then Llama produces a natural-language summary.
- Falls back cleanly to direct text if no tool is needed.
- The orchestrator injects the caller's `user_key` into the system prompt so the model can correctly pass it to `set_user_preference` / `get_user_preferences` without guessing.

**Key format difference from Anthropic-style APIs:**

| Anthropic-style format | Ollama / OpenAI format |
|---|---|
| `stop_reason: "tool_use"` | `finish_reason: "tool_calls"` |
| `content[].type == "tool_use"` | `message.tool_calls[].function` |
| `type: "tool_result"` role=user | `role: "tool"` message |
| Tool args: dict | Tool args: JSON string (must `json.loads`) |

**Known limitation:** the orchestrator only executes the first tool call per turn (`message["tool_calls"][0]`). If the model tries to invoke two tools in one response (e.g. save both `name` and `role` from a single sentence), only the first is executed — the rest is dropped. A multi-tool-call loop would be the natural next improvement.

---

## Business Actions Supported

| Domain | Action | Trigger | Service |
|---|---|---|---|
| Tickets | `create_ticket` | Bug report, feature request, issue | `services/ticket_service.py` |
| Tickets | `update_ticket_status` | Close, reopen, resolve a ticket | `services/ticket_service.py` |
| Tickets | `search_tickets` | Find tickets by keyword/status/priority/tag | `services/ticket_service.py` |
| Reports | `generate_report` | Ticket status, project health, team overview, sprint velocity | `services/report_service.py` |
| People | `lookup_employee` | "Who is …?" / "Find …" | `data/mock_data.py` |
| Meetings | `schedule_meeting` | Book, set up, arrange a meeting | `services/meeting_service.py` |
| Meetings | `get_upcoming_meetings` | Calendar / schedule lookup | `services/meeting_service.py` |
| Company | `get_announcements` | Company news, notices, updates | `services/announcement_service.py` |
| Company | `send_notification` | Alert/ping/notify a colleague (email, Slack, SMS) | `services/notification_service.py` |
| Analytics | `get_workload_summary` | Who's busiest / team capacity | `services/analytics_service.py` |
| Analytics | `get_leave_overview` | Who's on leave / upcoming absences | `services/analytics_service.py` |
| Knowledge | `search_knowledge_base` | IT/HR/finance/engineering policy & runbook lookup | `services/knowledge_service.py` |
| Preferences | `set_user_preference` | "My name is…", "remember that I…" | `agent/memory.py` |
| Preferences | `get_user_preferences` | Recall saved facts about the user | `agent/memory.py` |

---

## REST API

Besides the AI-driven `POST /ask`, every domain also has a direct, non-AI endpoint for instant, deterministic access:

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/ask` | Natural-language request → AI decides the action |
| `GET` | `/tickets` | List/filter tickets (`status`, `priority`, `tag`, `keyword`) |
| `GET` | `/tickets/{ticket_id}` | Get a single ticket |
| `GET` | `/kb/search` | Search the knowledge base (`q`, `category`) |
| `GET` | `/kb/categories` | List KB categories with article counts |
| `GET` | `/kb/{article_id}` | Get a single KB article |
| `GET` | `/notifications` | Notification log (`recipient_id`, `limit`) |
| `GET` | `/sessions` | List active conversation sessions |
| `GET` | `/sessions/{session_id}/history` | Get a session's message history |
| `DELETE` | `/sessions/{session_id}` | Clear a session's memory |
| `GET` | `/preferences/{user_key}` | Get saved preferences for a user |
| `DELETE` | `/preferences/{user_key}` | Clear saved preferences for a user |
| `GET` | `/stats` | System snapshot (counts across all domains) |
| `GET` | `/health` | Health check |

Full interactive docs at `/docs` once the server is running.

---

## Test Inputs

### Test 1 — Normal business query
```json
POST /ask
{ "question": "Can you give me a ticket status report for today?" }
```
**Expected:** `generate_report` called → ticket stats + open ticket list returned.

### Test 2 — Challenging query (ambiguous)
```json
POST /ask
{ "question": "it's broken" }
```
**Expected:** the assistant asks for clarification (no tool called yet).

```json
POST /ask (same session_id)
{ "question": "The payment gateway times out on mobile checkout. Critical priority." }
```
**Expected:** `create_ticket` called → new ticket ID returned with high priority.

### Test 3 — Cross-session preference memory
```json
POST /ask
{ "question": "My name is Alex and I'm a DevOps engineer, please remember that.", "user_key": "alex" }
```
**Expected:** `set_user_preference` called. A later call with `"user_key": "alex"` — even in a brand-new session — recalls the saved facts.

Automated coverage for all 14 tools lives in `test_services.py` (unit, no Ollama needed) and `test_api.py` (HTTP layer, mocks the agent). `test_demo.py` drives the real, running API end-to-end through Ollama.

---

## Tradeoffs

### Local model vs Cloud API
Running Llama 3.1 locally via Ollama means zero API cost, full data privacy (nothing leaves the machine), and no rate limits. The tradeoff is latency (a local 8B model on CPU can take anywhere from 5 to 60+ seconds per call depending on hardware, vs ~1 second for a cloud model) and weaker tool-calling reliability — smaller open models occasionally malform JSON arguments or skip tools. Mitigation: `json.loads` is wrapped in try/except and the orchestrator has a fallback branch. For production at scale, swapping back to a cloud model is a one-line config change (`OLLAMA_BASE_URL` + `OLLAMA_MODEL`).

### Speed vs Functionality
Two-call pattern (question → tool → answer) adds latency versus returning raw JSON directly. The benefit is a natural-language summary that contextualises the data. For a pure API integration you could skip call 2 and return `action_result` directly — the response model already includes it.

### Simplicity vs Scalability
Session memory and preference memory are both in-process (`dict`). A server restart clears everything, and horizontal scaling would lose cross-instance history. The fix is one line each: swap `_sessions` (agent/session.py) and `_preferences` (agent/memory.py) for a Redis client. The interfaces (`get_history`/`append_turn`, `get_preferences`/`set_preference`) are intentionally thin to make this a drop-in replacement.

### Single tool call per turn
The orchestrator executes only the first tool call it receives per `/ask` request (see Known Limitation above). This keeps the request/response cycle simple and predictable, at the cost of not batching multiple actions from one message.

---

## File Structure

```
enterprise-assistant/
├── main.py                     # FastAPI app + routes
├── config.py                   # Model, system prompt, Ollama settings
├── requirements.txt
├── run.sh                      # Preflight-checks Ollama, then starts uvicorn
├── .env.example
├── Dockerfile / docker-compose.yml
├── Makefile
├── test_demo.py                # End-to-end demo script (needs Ollama running)
├── test_services.py            # Unit tests — service layer, no Ollama required
├── test_api.py                 # HTTP layer tests — mocks the agent
├── agent/
│   ├── orchestrator.py         # LLM call loop + tool dispatch
│   ├── tools.py                # 14 tool schemas + executor
│   ├── session.py              # Conversation memory
│   └── memory.py                # Cross-session user preference memory
├── services/
│   ├── ticket_service.py       # Ticket CRUD + search
│   ├── report_service.py       # Report generators
│   ├── meeting_service.py      # Meeting scheduling + calendar
│   ├── announcement_service.py # Company announcements
│   ├── notification_service.py# Email/Slack/SMS notification log
│   └── analytics_service.py    # Workload, velocity, leave analytics
├── models/
│   └── schemas.py              # Pydantic request/response models + guardrails
└── data/
    └── mock_data.py             # Mock employees, tickets, projects, meetings, KB, leave
```
