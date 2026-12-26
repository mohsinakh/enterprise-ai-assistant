"""
Orchestrator tests with a scripted LLM (no provider needed).
Run: pytest test_orchestrator.py -v
"""

import asyncio
import json

import httpx
import pytest

from agent import orchestrator
from agent.memory import clear_preferences, get_preferences, set_preference
from agent.session import append_turn, clear_session, get_history


def call(name, args, call_id="c1"):
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": args}}


def reply(content=None, tool_calls=None):
    message = {"role": "assistant", "content": content}
    if tool_calls:
        message["tool_calls"] = tool_calls
    return httpx.Response(200, json={"choices": [{"message": message}]})


@pytest.fixture
def llm(monkeypatch):
    """Plays back scripted responses and records the requests and waits."""
    script, sent, waits = [], [], []
    clear_session("orch-session")

    def handler(request):
        sent.append(json.loads(request.content))
        return script.pop(0)

    async def no_sleep(seconds):
        waits.append(seconds)

    real_client = httpx.AsyncClient
    monkeypatch.setattr(orchestrator.httpx, "AsyncClient",
                        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(orchestrator.asyncio, "sleep", no_sleep)
    return script, sent, waits


def ask(question="hello", user_key="orch-user"):
    return asyncio.run(orchestrator.run_agent(question, "orch-session", user_key))


def test_direct_answer(llm):
    llm[0].append(reply("Hi."))
    assert ask() == ("Hi.", "none", None, [])


def test_every_tool_call_in_one_reply_is_run_and_answered(llm):
    script, sent, _ = llm
    clear_preferences("orch-user")
    script += [
        reply(tool_calls=[
            call("set_user_preference", '{"key":"name","value":"Mo"}', "a"),
            call("set_user_preference", '{"key":"role","value":"Engineer"}', "b"),
        ]),
        reply("Saved."),
    ]
    assert ask()[0] == "Saved."
    assert get_preferences("orch-user") == {"name": "Mo", "role": "Engineer"}
    assert [m["tool_call_id"] for m in sent[1]["messages"] if m["role"] == "tool"] == ["a", "b"]


def test_tools_can_be_chained(llm):
    llm[0].extend([
        reply(tool_calls=[call("lookup_employee", '{"query":"David"}')]),
        reply(tool_calls=[call("get_workload_summary", "{}")]),
        reply("Done."),
    ])
    result = ask()
    assert (result.answer, result.action_taken) == ("Done.", "get_workload_summary")
    assert [a["name"] for a in result.actions] == ["lookup_employee", "get_workload_summary"]


@pytest.mark.parametrize("bad", [
    call("create_ticket", '{"title":"x"}'), call("create_ticket", "{not json"),
    call("create_ticket", "[1]"), call("no_such_tool", "{}"),
    call("set_user_preference", '{"key":"problem","value":"prod is down"}'),
])
def test_bad_tool_call_goes_back_to_the_model(llm, bad):
    script, sent, _ = llm
    script += [reply(tool_calls=[bad]), reply("Which one?")]
    assert ask() == ("Which one?", "none", None, [])
    assert "error" in json.loads(sent[1]["messages"][-1]["content"])


def test_null_arguments_are_treated_as_left_out(llm):
    llm[0].extend([reply(tool_calls=[call("get_announcements", '{"category":null}')]), reply("News.")])
    assert "error" not in ask()[2]


def test_endless_tool_calls_stop(llm):
    script, sent, _ = llm
    script += [reply(tool_calls=[call("get_workload_summary", "{}")])] * orchestrator.MAX_TOOL_ROUNDS
    script.append(reply("Enough."))
    assert ask()[0] == "Enough."
    assert "tools" not in sent[-1]


def test_rate_limit_waits_as_asked_then_succeeds(llm):
    script, _, waits = llm
    script += [httpx.Response(429, headers={"retry-after": "7"}), reply("Hi.")]
    assert ask()[0] == "Hi."
    assert waits == [7.0]


def test_long_rate_limit_is_reported_at_once(llm):
    script, _, waits = llm
    script.append(httpx.Response(429, headers={"retry-after": "3600"}, text="organization org_123"))
    with pytest.raises(orchestrator.LLMError, match="60 minutes") as e:
        ask()
    assert waits == []
    assert (e.value.status, e.value.retry_after) == (503, 3600)
    assert "org_123" not in str(e.value)


def test_unreachable_model_is_explained(monkeypatch):
    def refuse(*args, **kw):
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(httpx.AsyncClient, "post", refuse)
    with pytest.raises(orchestrator.LLMError, match="cannot be reached"):
        ask()


def test_only_recent_history_is_sent(llm):
    script, sent, _ = llm
    clear_session("orch-session")
    for n in range(30):
        append_turn("orch-session", f"q{n}", f"a{n}")
    script.append(reply("Hi."))
    ask("latest")
    contents = [m["content"] for m in sent[0]["messages"][1:]]
    assert len(contents) == orchestrator.HISTORY_LIMIT + 1
    assert contents[-3:] == ["q29", "a29", "latest"]
    assert "2026-06-23" in sent[0]["messages"][0]["content"]


def test_meeting_belongs_to_the_user_who_asked(llm):
    script, _, _ = llm
    booking = call("schedule_meeting", '{"title":"Sync","date":"2026-07-03","time":"09:00"}')
    for name, organiser in [("Ananya Patel", "organised by Ananya Patel"), ("Visitor", "organised by you")]:
        set_preference("orch-user", "name", name)
        script += [reply(tool_calls=[booking]), reply("Booked.")]
        assert organiser in ask().action_result["message"]
    clear_preferences("orch-user")


def test_calendar_question_with_an_unknown_name_still_answers(llm):
    llm[0].extend([reply(tool_calls=[call("get_upcoming_meetings", '{"employee_id":"Visitor"}')]), reply("Here.")])
    result = ask().action_result
    assert result["count"] > 0 and "'Visitor' not found" in result["note"]


def test_failure_after_a_change_reports_the_change(llm):
    script, _, _ = llm
    script += [reply(tool_calls=[call("create_ticket", '{"title":"Down","description":"x"}')]),
               httpx.Response(429, headers={"retry-after": "3600"})]
    result = ask("prod is down")
    assert result.action_result["ticket_id"] in result.answer and "60 minutes" in result.answer
    assert get_history("orch-session")[-1]["content"] == result.answer


def test_tool_call_refused_by_the_provider_is_asked_again(llm):
    script, _, _ = llm
    script += [httpx.Response(400, json={"error": {"code": "tool_use_failed"}}), reply("Hi.")]
    assert ask().answer == "Hi."


def test_arguments_are_brought_into_their_declared_types(llm):
    script, _, _ = llm
    script += [reply(tool_calls=[call("create_ticket", '{"title":404,"description":"x","priority":"High","tags":"web, bug"}')]), reply("Ok.")]
    ticket = ask().action_result
    assert (ticket["title"], ticket["priority"], ticket["tags"]) == ("404", "high", ["web", "bug"])
    script += [reply(tool_calls=[call("schedule_meeting", '{"title":"S","date":"2026-07-02","time":"10:00","duration_min":"45","attendee_ids":"James"}')]), reply("Ok.")]
    meeting = ask().action_result
    assert (meeting["attendees"], meeting["not_invited"], meeting["duration_min"]) == (["E002"], [], 45)
