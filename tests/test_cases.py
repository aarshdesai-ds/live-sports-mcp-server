"""Tests for the labelled questions, so a typo in a label can't go unnoticed."""

import asyncio
import json

from evals.run_cases import CASES_FILE
from fastmcp import Client

from sports_server import server

CASES = [json.loads(line) for line in CASES_FILE.read_text(encoding="utf-8").split("\n") if line]
NO_TEAM = {"soccer_next_games", "nba_next_games"}


def test_there_are_fifty_different_questions():
    assert len(CASES) == 50
    assert len({case["id"] for case in CASES}) == 50
    assert len({case["question"] for case in CASES}) == 50


def test_the_labels_use_every_real_tool():
    async def names():
        async with Client(server.mcp) as client:
            return {tool.name for tool in await client.list_tools()}

    calls = [call for case in CASES for call in case["calls"]]
    assert {call["tool"] for call in calls} == asyncio.run(names())
    for call in calls:
        assert (call["team"] is None) == (call["tool"] in NO_TEAM)


def test_every_question_can_be_scored():
    for case in CASES:
        assert case["action"] in {"answer", "ask", "refuse", "limit"}
        for fact in case["facts"]:
            assert {"tool": fact["tool"], "team": fact["team"]} in case["calls"], case["id"]
        if case["action"] == "answer":
            assert case["calls"] and case["facts"], case["id"]
        else:
            assert case["read"] and not case["facts"], case["id"]
