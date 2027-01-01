"""Tests for the MCP server. A client asks it, and nothing is downloaded."""

import asyncio

import pytest
from fastmcp import Client
from match_predictor import games as soccer
from nba_predictor import games as nba

from sports_server import server


def ask(name, **arguments):
    """Call one tool the way an AI app would."""

    async def call():
        async with Client(server.mcp) as client:
            return (await client.call_tool(name, arguments)).data

    return asyncio.run(call())


def test_every_tool_says_which_sport_it_is_for():
    async def tools():
        async with Client(server.mcp) as client:
            return await client.list_tools()

    found = {tool.name: tool.description for tool in asyncio.run(tools())}
    assert {
        "soccer_recent_games",
        "soccer_season_record",
        "nba_recent_games",
        "nba_season_record",
        "nba_rest_days",
        "nba_missing_players",
    } <= set(found)
    for name, description in found.items():
        sport = {"soccer": "Premier League", "nba": "NBA"}[name.split("_")[0]]
        assert sport in description


@pytest.mark.parametrize("sport, module", [("soccer", soccer), ("nba", nba)])
def test_each_sport_looks_in_its_own_games(monkeypatch, sport, module):
    monkeypatch.setattr(module, "all_games", lambda team: {"status": "error", "message": f"{sport} {team}"})
    for tool in ("recent_games", "season_record"):
        assert ask(f"{sport}_{tool}", team="United")["message"] == f"{sport} United"
