"""Tests for the eval runner. A fake model and fake tools, so nothing is called."""

import asyncio
import json

import pytest
from evals import run_cases as runner
from google.adk.agents import Agent
from google.adk.models import BaseLlm, LlmResponse
from google.genai import types

RECORD = {"status": "success", "team": "Boston Celtics"}


class FakeModel(BaseLlm):
    """Uses both tools once, then answers with what the person asked."""

    async def generate_content_async(self, llm_request, stream=False):
        parts = [part for content in llm_request.contents for part in content.parts]
        asked = [part.text for part in parts if part.text]
        if asked[-1] == "crash":
            raise RuntimeError("the model is down")
        if asked[-1] == "blocked":
            yield LlmResponse(error_code="SAFETY", error_message="not allowed")
            return
        if asked[-1] == "silent":
            answer = [types.Part(text="Let me think", thought=True)]
        elif not any(part.function_response for part in parts):
            answer = [
                types.Part(function_call=types.FunctionCall(name="wrapped", args={})),
                types.Part(function_call=types.FunctionCall(name="plain", args={})),
            ]
        else:
            answer = [
                types.Part(text="You asked: "),
                types.Part(text="a secret thought", thought=True),
                types.Part(text=" + ".join(asked)),
            ]
        yield LlmResponse(
            content=types.Content(role="model", parts=answer),
            usage_metadata=types.GenerateContentResponseUsageMetadata(total_token_count=100),
        )


def wrapped() -> dict:
    """Answer the way an MCP server does."""
    return {"content": [], "structuredContent": RECORD, "isError": False}


def plain() -> dict:
    """Answer the way a crashed tool does."""
    return {"error": "the tool crashed"}


@pytest.fixture
def fake_agent(monkeypatch):
    agent = Agent(name="fake", model=FakeModel(model="fake"), tools=[wrapped, plain])
    monkeypatch.setattr(runner, "root_agent", agent)


def saved_results(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line]


def test_ask_records_the_answer_the_tools_and_the_tokens(fake_agent):
    result = asyncio.run(runner.ask("one"))
    assert result["answer"] == "You asked: one"
    assert {call["tool"]: call["result"] for call in result["calls"]} == {
        "wrapped": RECORD,
        "plain": {"error": "the tool crashed"},
    }
    assert result["error"] is None
    assert result["tokens"] == 200


def test_every_question_starts_a_new_conversation(fake_agent):
    async def two():
        await runner.ask("one")
        return await runner.ask("two")

    assert asyncio.run(two())["answer"] == "You asked: two"


@pytest.mark.parametrize(
    "question, error",
    [
        ("crash", "RuntimeError: the model is down"),
        ("blocked", "SAFETY: not allowed"),
        ("silent", "No answer"),
    ],
)
def test_a_failed_question_is_reported_not_raised(fake_agent, question, error):
    result = asyncio.run(runner.ask(question))
    assert result["answer"] is None
    assert result["error"] == error


def test_a_crash_outside_the_model_is_reported_too(fake_agent, monkeypatch):
    async def broken(self, **arguments):
        raise ConnectionError("the server is gone")
        yield

    monkeypatch.setattr(runner.InMemoryRunner, "run_async", broken)
    result = asyncio.run(runner.ask("one"))
    assert result["answer"] is None
    assert result["error"] == "ConnectionError: the server is gone"


def test_a_rerun_asks_only_what_is_missing(monkeypatch, tmp_path):
    asked = []
    broken = {"b?"}

    async def fake_ask(question):
        asked.append(question)
        error = "down" if question in broken else None
        return {"answer": "Nott’m é", "calls": [], "error": error, "tokens": 1, "seconds": 0.1}

    monkeypatch.setattr(runner, "ask", fake_ask)
    cases = [{"id": name, "question": f"{name}?"} for name in "abc"]
    path = tmp_path / "results" / "run.jsonl"

    asyncio.run(runner.run_cases(cases, path))
    assert sorted(asked) == ["a?", "b?", "c?"]
    assert sorted(result["id"] for result in saved_results(path)) == ["a", "c"]
    assert saved_results(path)[0]["answer"] == "Nott’m é"

    asked.clear()
    broken.clear()
    asyncio.run(runner.run_cases(cases, path))
    assert asked == ["b?"]
    assert sorted(result["id"] for result in saved_results(path)) == ["a", "b", "c"]


def test_only_a_few_questions_run_at_once(monkeypatch, tmp_path):
    running = []
    most = []

    async def fake_ask(question):
        running.append(question)
        most.append(len(running))
        await asyncio.sleep(0.01)
        running.remove(question)
        return {"answer": "ok", "calls": [], "error": None, "tokens": 1, "seconds": 0.1}

    monkeypatch.setattr(runner, "ask", fake_ask)
    cases = [{"id": str(number), "question": str(number)} for number in range(12)]
    asyncio.run(runner.run_cases(cases, tmp_path / "run.jsonl"))
    assert max(most) == runner.AT_ONCE
