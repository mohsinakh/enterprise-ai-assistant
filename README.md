# Enterprise AI Assistant

An internal assistant that gets things done from plain language. It files tickets, books meetings, messages colleagues, runs reports and answers policy questions, using 14 tools that the language model picks from.

Runs on a small hosted model through [Groq](https://console.groq.com/docs/models) (`openai/gpt-oss-20b`) or fully offline through [Ollama](https://ollama.com).

![A short demo: filing a ticket and booking a meeting in the chat](docs/demo.gif)

> The company behind it, ACME, is demo data. Connecting real systems is described in [Connect your own systems](#connect-your-own-systems).

## Quick start

```bash
git clone https://github.com/mohsinakh/enterprise-ai-assistant.git
cd enterprise-ai-assistant
make install
cp .env.example .env      # then add your GROQ_API_KEY
make run
```

Open <http://localhost:8000> for the chat, or <http://localhost:8000/docs> for the API.

**Without a cloud key:** set `LLM_PROVIDER=ollama` in `.env`, then run `ollama pull llama3.1` and `ollama serve`. Llama 3.1 8B needs about 5 GB of free memory.

**One key for several projects:** put `GROQ_API_KEY=...` in `~/.config/llm/llm.env`. The assistant reads that file when `.env` has no key.

## What it looks like

| Chat | Phone, dark mode |
|---|---|
| ![Chat with a report and the workspace panel](docs/chat.png) | ![The same chat on a phone](docs/phone.png) |

Each reply shows which tools ran, so it is clear what was looked up and what was changed. The side panel shows open tickets and upcoming meetings, and updates after every action.

## What it can do

| Area | Ask for example |
|---|---|
| Tickets | "The payments page returns 503 errors. Critical." / "Mark TKT-002 as resolved" / "Find tickets tagged ml" |
| Reports | "Show me the project health report" / "Sprint velocity for PRJ-01" |
| Meetings | "Book a 45 minute review with Ananya and James on 2026-07-02 at 11:00" / "What is coming up this week?" |
| People | "Who is Ananya Patel and who does she report to?" / "Who is on leave?" / "Who is busiest?" |
| Company | "Any pinned announcements?" / "Tell David Kim on Slack that the patch is out" |
| Knowledge base | "How do I reset my password?" / "What is the travel cap?" |
| Preferences | "My name is Alex and I'm a DevOps engineer" (remembered in later chats) |

## Deploy

The image runs as a non-root user, reports its health, and keeps its data in the `/data` volume.

```bash
export GROQ_API_KEY=...                     # or put both in .env
export API_KEY=$(openssl rand -hex 24)      # people enter this once in the chat page
docker compose up -d --build
```

It also runs on any host that builds a Dockerfile. Mount a disk at `/data`, set `GROQ_API_KEY` and `API_KEY`, and use `/ready` as the health check. `PORT` is respected.

| Setting | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | `groq` or `ollama` |
| `GROQ_API_KEY`, `GROQ_MODEL` | none, `openai/gpt-oss-20b` | Hosted model |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | `http://localhost:11434`, `llama3.1` | Local model |
| `API_KEY` | none (open) | Key that every API call needs |
| `RATE_LIMIT_PER_MINUTE` | `30` | Questions per client address; `0` turns it off |
| `CORS_ORIGINS` | none | Other websites that may call the API |
| `KB_RANKER` (not in the Docker image) | Python | `rust` uses the [Rust search](#rust-search-optional) |
| `DATA_DIR` | `./var` (`/data` in Docker) | Where the SQLite database is kept |
| `ASSISTANT_TODAY` | `2026-06-23` | Date the demo data is built around; `real` uses the clock |

### Know before you go live

- **Access is one shared key.** It keeps outsiders out, but it does not tell colleagues apart: anyone with the key can read every conversation through the API. Put a sign-in proxy in front, and set `user_key` from it, before using it with private data.
- **Run one copy.** Tickets and meetings are cached in memory, so several processes would not see each other's changes. Move `data/store.py` to PostgreSQL to scale out.
- **Behind a proxy,** set `FORWARDED_ALLOW_IPS` to the proxy's address, or the rate limit will see all users as one.
- **Groq's free tier is small.** On the account used for testing, `gpt-oss-20b` allowed 8,000 tokens a minute and 100 requests a day. One question takes about two requests, so that is around 50 questions a day. The assistant waits out short limits and tells the user about long ones.
- **With Groq, messages leave your network.** Use Ollama where they must not.

## How it works

```
Browser or API client
  │  POST /ask
  ▼
main.py            access key, rate limit, validation
  ▼
agent/orchestrator.py ──► Groq or Ollama (OpenAI-style chat with tools)
  │     ▲                      │
  │     └── tool results ◄─────┘   up to 5 rounds, then it must answer
  ▼
services/*         tickets, meetings, reports, people, news, knowledge base
  ▼
data/store.py      SQLite: conversations, preferences, everything changed
```

- **Tools, not text parsing.** The model returns a tool name and JSON arguments (`agent/tools.py`). It can call several tools at once or one after another.
- **Mistakes go back to the model.** A bad or incomplete tool call becomes an error the model reads and corrects, not a failed request.
- **Identity comes from the request.** The model never chooses whose preferences it reads or writes.
- **Names are resolved on the server.** "Ananya" becomes `E005`. Unknown or ambiguous names are reported, not guessed.
- **Provider errors stay in the log.** Users see a plain explanation and a request ID.

## Rust search (optional)

The knowledge base ranking also exists in Rust (`rust/kb-rank-rs`). Python stays the default, and the app runs without Rust.

```bash
make rust                        # needs Rust 1.97 or newer
KB_RANKER=rust bash run.sh
make rust-bench
```

Time per search on an 8 GB M1 MacBook Air, including the cost of passing the articles from Python to Rust:

| Articles | Python | Rust |
|---:|---:|---:|
| 8 (the demo) | 0.03 ms | 0.02 ms |
| 1,000 | 5.5 ms | 2.7 ms |
| 10,000 | 58 ms | 30 ms |
| 100,000 | 615 ms | 336 ms |

Rust is about twice as fast, but it only starts to matter from around 10,000 articles. With the demo data nobody would notice, because a question spends seconds waiting for the language model. Rewriting the rest of the app in Rust would not make it feel faster.

The port was made with [Rust Anything](https://github.com/erkamyaman/rust-anything), which compared it with the Python original on 431 recorded and 147 new inputs and found no difference. CI repeats the comparison on the 186 hand-picked inputs.

## API

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/ask` | Ask in natural language |
| `GET` | `/tickets`, `/tickets/{id}` | List, filter or read tickets |
| `GET` | `/meetings` | Upcoming meetings, optionally for one `employee` |
| `GET` | `/kb/search`, `/kb/categories`, `/kb/{id}` | Knowledge base |
| `GET` | `/notifications` | Messages sent |
| `GET` | `/sessions`, `/sessions/{id}/history` | Conversations |
| `DELETE` | `/sessions/{id}` | Delete a conversation |
| `GET`, `DELETE` | `/preferences/{user_key}` | Read or delete saved preferences |
| `GET` | `/stats` | Counts across all areas |
| `GET` | `/health`, `/ready` | Is the process up; can it serve requests |

```bash
curl localhost:8000/ask -H "X-API-Key: $API_KEY" -H "Content-Type: application/json" \
  -d '{"question": "Show me the project health report"}'
```

The reply holds `answer`, `actions` (every tool that ran, with its result) and `session_id`, which continues the conversation when you send it back.

## Tests

```bash
make test     # no model or network needed
make demo     # 16 live questions against a running server
```

### Results

The live test on Groq with `openai/gpt-oss-20b`, 26 December 2026:

| | First version, pointed at Groq | Now |
|---|---|---|
| Live questions | Stopped with an error at question 3 of 16; question 1 got no answer | 16 of 16 passed |
| Rate limit reached | Request fails | Waits and continues, or says how long to wait |
| Several tools in one question | Only the first one ran | All run |
| Conversations after a restart | Lost | Kept |
| Automated tests | 83 | 128 |
| Ways to use it | API | Chat page and API |

"Passed" means the right tool ran without an error, or that the assistant asked a question when the request was unclear. It does not grade the wording. Small models still phrase things loosely, so report figures are drawn straight from the data and not from the model's text. On the free tier most answers took 3 to 40 seconds, nearly all of it waiting for the token limit.

## Connect your own systems

Each file in `services/` is the only place that knows where its data comes from. Replace the body of a function and keep what it returns:

| File | Possible backend |
|---|---|
| `services/ticket_service.py` | Jira, Linear |
| `services/meeting_service.py` | Google Calendar, Outlook |
| `services/notification_service.py` | Slack, email, SMS (it only records messages today) |
| `services/knowledge_service.py` | Confluence, a search engine |
| `services/announcement_service.py` | Notion, Confluence |
| `data/mock_data.py` | HR system |

Then set `ASSISTANT_TODAY=real`.

## License

[MIT](LICENSE)
