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
        "nba_top_scorers",
        "soccer_next_games",
        "nba_next_games",
    } == set(found)
    for name, description in found.items():
        sport = {"soccer": "Premier League", "nba": "NBA"}[name.split("_")[0]]
        assert sport in description


@pytest.mark.parametrize("sport, module", [("soccer", soccer), ("nba", nba)])
def test_each_sport_looks_in_its_own_games(monkeypatch, sport, module):
    monkeypatch.setattr(module, "all_games", lambda team: {"status": "error", "message": f"{sport} {team}"})
    for tool in ("recent_games", "season_record"):
        assert ask(f"{sport}_{tool}", team="United")["message"] == f"{sport} United"


def test_the_next_nba_games_are_from_one_day(monkeypatch):
    days = ["2027-01-05", "2027-01-05", "2027-01-06"]
    monkeypatch.setattr(nba, "upcoming_games", lambda: [{"date": day} for day in days])
    assert ask("nba_next_games") == {"status": "success", "games": [{"date": "2027-01-05"}] * 2}
    monkeypatch.setattr(nba, "upcoming_games", list)
    assert ask("nba_next_games") == {"status": "success", "games": []}


def test_every_next_soccer_game_is_given(monkeypatch):
    games = [{"kickoff": "2027-01-05T15:00:00+00:00"}, {"kickoff": "2027-01-06T15:00:00+00:00"}]
    monkeypatch.setattr(soccer, "upcoming_games", lambda: games)
    assert ask("soccer_next_games") == {"status": "success", "games": games}
