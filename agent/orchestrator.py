"""
Agent Orchestrator — Ollama (local Llama) edition.

Ollama exposes an OpenAI-compatible endpoint:
  POST http://localhost:11434/v1/chat/completions

Tool calling format is OpenAI-style:
  - tools: list of {type: "function", function: {name, description, parameters}}
  - response: message.tool_calls[].function.{name, arguments}

Flow:
  1. Build messages (system + history + user turn)
  2. POST to Ollama /v1/chat/completions with tool definitions
  3. If finish_reason == "tool_calls" → execute tool → send result back → get final answer
  4. If finish_reason == "stop"       → return text directly
  5. Append exchange to session memory
"""

import json
import httpx
import logging
from agent.tools import TOOL_SCHEMAS_OPENAI, execute_tool
from agent.session import get_history, append_turn
from agent.memory import build_user_context_snippet
from config import OLLAMA_BASE_URL, MODEL, MAX_TOKENS, SYSTEM_PROMPT

logger = logging.getLogger(__name__)

CHAT_URL = f"{OLLAMA_BASE_URL}/v1/chat/completions"


async def _call_ollama(messages: list[dict], tools: list[dict]) -> dict:
    """Single POST to Ollama's OpenAI-compatible chat endpoint."""
    payload = {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "messages": messages,
        "tools": tools,
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=120) as client:  # local models can be slow
        resp = await client.post(CHAT_URL, json=payload)

    if resp.status_code != 200:
        logger.error("Ollama error %s: %s", resp.status_code, resp.text)
        raise RuntimeError(f"Ollama returned {resp.status_code}: {resp.text[:300]}")

    return resp.json()


async def run_agent(
    question: str,
    session_id: str,
    user_key: str,
) -> tuple[str, str, dict | None]:
    """
    Runs one turn of the agent against a local Llama model via Ollama.

    Returns:
        (answer_text, action_taken, action_result)
    """
    history = get_history(session_id)

    # Tell the model its own user_key so it can pass it correctly to
    # set_user_preference / get_user_preferences, and remind it of anything
    # already known about this user.
    system_prompt = f"{SYSTEM_PROMPT}\n\nCurrent user_key for preference tools: {user_key}"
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

    # ------------------------------------------------------------------ #
    # Call 1: Ollama decides whether to call a tool or answer directly    #
    # ------------------------------------------------------------------ #
    data = await _call_ollama(messages, TOOL_SCHEMAS_OPENAI)

    choice = data["choices"][0]
    finish_reason = choice.get("finish_reason")
    message = choice["message"]

    # ------------------------------------------------------------------ #
    # Tool-use branch                                                      #
    # ------------------------------------------------------------------ #
    if finish_reason == "tool_calls" and message.get("tool_calls"):
        tool_call = message["tool_calls"][0]          # handle first tool call
        fn = tool_call["function"]
        tool_name = fn["name"]
        tool_call_id = tool_call["id"]

        # arguments arrives as a JSON string from Ollama
        try:
            tool_input = json.loads(fn["arguments"])
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Ollama returned malformed tool arguments: {e}")

        logger.info("Tool called: %s | input: %s", tool_name, tool_input)

        action_result, action_taken = execute_tool(tool_name, tool_input)

        # Append assistant's tool-call turn + tool result, then ask for summary
        messages.append(message)                      # assistant's tool_calls turn
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "name": tool_name,
            "content": json.dumps(action_result),
        })

        # ------------------------------------------------------------------ #
        # Call 2: Ollama wraps the tool result in natural language            #
        # ------------------------------------------------------------------ #
        followup = await _call_ollama(messages, TOOL_SCHEMAS_OPENAI)
        followup_message = followup["choices"][0]["message"]
        final_answer = (followup_message.get("content") or "").strip()

    # ------------------------------------------------------------------ #
    # Direct answer branch (no tool needed)                               #
    # ------------------------------------------------------------------ #
    else:
        final_answer = (message.get("content") or "").strip()

    if not final_answer:
        final_answer = "I wasn't able to generate a response. Please try rephrasing your question."

    append_turn(session_id, question, final_answer)
    return final_answer, action_taken, action_result
