"""Tests for the top scorers. Nothing is downloaded."""

import httpx
import pytest

from sports_server import scorers


def athlete(name, team, points):
    return {
        "athlete": {"displayName": name, "teamName": team},
        "categories": [
            {"name": "offensive", "values": [points, 99.0]},
            {"name": "general", "values": [20.0, 30.0]},
        ],
    }


PAGE = {
    "athletes": [
        athlete("Fourth", "Nets", 5.0),
        athlete("Second", "Nets", 15.04),
        athlete("Other", "Hornets", 30.0),
        athlete("Third", "Nets", 10.0),
        athlete("First", "Nets", 25.0),
    ]
}


@pytest.fixture(autouse=True)
def espn(monkeypatch):
    def get(url, **kwargs):
        return httpx.Response(200, json=PAGE, request=httpx.Request("GET", url))

    def all_games(team):
        if team != "brooklyn":
            return {"status": "error", "message": "Unclear.", "teams": []}
        return {"status": "success", "team": "Brooklyn Nets", "games": [{}] * 33}

    monkeypatch.setattr(scorers.httpx, "get", get)
    monkeypatch.setattr(scorers, "all_games", all_games)
    scorers.load_scorers.cache_clear()
    yield
    scorers.load_scorers.cache_clear()


def test_a_teams_three_best_scorers_come_first():
    answer = scorers.top_scorers("brooklyn")
    assert (answer["status"], answer["team"], answer["team_games"]) == ("success", "Brooklyn Nets", 33)
    assert [player["name"] for player in answer["players"]] == ["First", "Second", "Third"]
    assert answer["players"][1] == {
        "name": "Second",
        "team": "Nets",
        "games_played": 20,
        "average_points": 15.0,
    }


def test_an_unclear_team_is_an_error():
    assert scorers.top_scorers("nets")["status"] == "error"
