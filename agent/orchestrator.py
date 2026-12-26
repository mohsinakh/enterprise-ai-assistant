"""
Agent Orchestrator.

Works with any provider that has an OpenAI-compatible endpoint (see config.py):
  Ollama : http://localhost:11434/v1/chat/completions
  Groq   : https://api.groq.com/openai/v1/chat/completions

Flow:
  1. Build messages (system + history + user turn)
  2. POST them with the tool definitions
  3. If the model asks for tools → run every one, send the results back, repeat
  4. If the model answers in text → return it
  5. Append the exchange to session memory
"""

import asyncio
import json
import httpx
import logging
import math
import sqlite3
from typing import NamedTuple

from agent.tools import TOOL_SCHEMAS_OPENAI, check_arguments, execute_tool
from agent.session import get_history, append_turn
from agent.memory import build_user_context_snippet
from config import (
    HISTORY_LIMIT, LLM_API_KEY, LLM_BASE_URL, LLM_PROVIDER, MAX_TOKENS, MODEL, SYSTEM_PROMPT, today,
)

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 5      # model calls that may use tools, per question
MAX_RETRIES = 4          # waits for a rate limit, per model call
MAX_RETRY_WAIT = 30.0    # seconds; a longer wait (a daily limit) is reported instead

CHAT_URL = f"{LLM_BASE_URL}/v1/chat/completions"


class LLMError(RuntimeError):
    """The model could not answer. The message is safe to show to the user."""

    def __init__(self, message: str, status: int = 502, retry_after: int | None = None):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after


class AgentReply(NamedTuple):
    answer: str
    action_taken: str            # last tool that ran, or "none"
    action_result: dict | None
    actions: list[dict]          # every tool that ran: {"name", "result"}


def _retry_wait(resp: httpx.Response, attempt: int) -> float:
    """Seconds to wait after a 429: what the provider asks for, else 1, 2, 4, 8."""
    try:
        return max(float(resp.headers["retry-after"]), 0.0)
    except (KeyError, ValueError):
        return float(2 ** attempt)


def _run_tool_call(tool_call: dict, user_key: str) -> tuple[dict, str | None]:
    """Runs one tool call. A bad call becomes an error the model can read and correct."""
    fn = tool_call["function"]
    try:
        tool_input = json.loads(fn.get("arguments") or "{}") or {}
        tool_input = check_arguments(fn["name"], tool_input)
        logger.info("Tool called: %s", fn["name"])
        logger.debug("Tool input: %s", tool_input)   # may hold personal data
        return execute_tool(fn["name"], tool_input, user_key)
    except sqlite3.Error:
        logger.exception("Could not save the result of %s", fn["name"])
        return {"error": "The change could not be saved, so nothing was done."}, None
    except (ValueError, TypeError, AttributeError) as e:
        return {"error": f"Invalid call to {fn['name']}: {e}"}, None


async def _call_llm(messages: list[dict], tools: list[dict]) -> dict:
    """Single POST to the provider's OpenAI-compatible chat endpoint."""
    payload = {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "messages": messages,
        "stream": False,
        "temperature": 0.1,   # facts, not creativity
    }
    if tools:
        payload["tools"] = tools
    if "gpt-oss" in MODEL:
        payload["reasoning_effort"] = "low"   # picking a tool needs little thinking
    headers = {"Authorization": f"Bearer {LLM_API_KEY}"} if LLM_API_KEY else {}
    async with httpx.AsyncClient(timeout=120) as client:  # local models can be slow
        for attempt in range(MAX_RETRIES + 1):
            try:
                resp = await client.post(CHAT_URL, json=payload, headers=headers)
            except httpx.TimeoutException:
                raise LLMError("The language model took too long to answer. Please try again.", 504)
            except httpx.HTTPError as e:
                logger.error("%s unreachable: %s", LLM_PROVIDER, e)
                raise LLMError(f"The language model ({LLM_PROVIDER}) cannot be reached right now.", 503)
            if attempt == MAX_RETRIES:
                break
            if resp.status_code == 400 and "tool_use_failed" in resp.text:
                logger.info("The model wrote an invalid tool call, asking again")
                continue
            if resp.status_code != 429:
                break
            wait = _retry_wait(resp, attempt)
            if wait > MAX_RETRY_WAIT:
                break
            logger.info("Rate limited, retrying in %.1fs", wait)
            await asyncio.sleep(wait)

    if resp.status_code != 200:
        # The provider's text can name the account, so it is logged and never returned.
        logger.error("%s error %s: %s", LLM_PROVIDER, resp.status_code, resp.text[:500])
        if resp.status_code == 429:
            wait = math.ceil(_retry_wait(resp, 0))
            raise LLMError(f"The language model's usage limit is reached. Try again in {_duration(wait)}.", 503, wait)
        if resp.status_code in (401, 403):
            raise LLMError("The language model rejected the server's key. Check the LLM settings.")
        if resp.status_code == 404:
            raise LLMError(f"The model '{MODEL}' is not available from {LLM_PROVIDER}.")
        raise LLMError("The language model could not process this request. Try rephrasing it.")

    return resp.json()


def _describe(actions: list[dict], problem: LLMError) -> str:
    """An answer without the model: what the tools reported, and what went wrong after."""
    done = [a["result"].get("message") or a["result"].get("summary") or a["name"].replace("_", " ") for a in actions]
    return "\n".join(["This part is done:", *(f"- {d}" for d in done), f"I could not continue after that. {problem}"])


def _duration(seconds: int) -> str:
    return f"{seconds} seconds" if seconds < 90 else f"{math.ceil(seconds / 60)} minutes"


async def run_agent(
    question: str,
    session_id: str,
    user_key: str,
) -> AgentReply:
    """
    Runs one turn of the agent.

    Raises LLMError when the model cannot be reached or refuses.
    """
    history = get_history(session_id, limit=HISTORY_LIMIT)

    system_prompt = f"{SYSTEM_PROMPT}- Today's date is {today():%A %Y-%m-%d}.\n"
    known_context = build_user_context_snippet(user_key)
    if known_context:
        system_prompt += f"\n\nKnown about this user:\n{known_context}"

    # OpenAI-style message list: system first, then history, then new user turn
    messages: list[dict] = [
        {"role": "system", "content": system_prompt},
        *history,
        {"role": "user", "content": question},
    ]

    action_taken = "none"
    action_result = None
    final_answer = ""
    actions: list[dict] = []

    for round_no in range(MAX_TOOL_ROUNDS + 1):
        # The last round gets no tools, so the model has to answer.
        tools = TOOL_SCHEMAS_OPENAI if round_no < MAX_TOOL_ROUNDS else []
        try:
            data = await _call_llm(messages, tools)
        except LLMError as e:
            if not actions:
                raise
            # Something was already done. Say so, or a retry would do it twice.
            final_answer = _describe(actions, e)
            break
        message = data["choices"][0]["message"]
        tool_calls = message.get("tool_calls") or []

        if not tool_calls:
            final_answer = (message.get("content") or "").strip()
            break

        # Every tool call needs its own result, or the provider rejects the next request.
        messages.append({
            "role": "assistant",
            "content": message.get("content") or "",
            "tool_calls": tool_calls,
        })
        for tool_call in tool_calls:
            result, action = _run_tool_call(tool_call, user_key)
            if action:
                action_taken, action_result = action, result
                actions.append({"name": action, "result": result})
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": json.dumps(result),
            })

    if not final_answer:
        final_answer = "I wasn't able to generate a response. Please try rephrasing your question."

    append_turn(session_id, question, final_answer, actions)
    return AgentReply(final_answer, action_taken, action_result, actions)
