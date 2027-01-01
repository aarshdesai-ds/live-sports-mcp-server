"""Each NBA team's top scorers, from ESPN."""

import httpx
from cachetools.func import ttl_cache
from nba_predictor.games import all_games
from nba_predictor.injuries import AVERAGES_PARAMS, AVERAGES_URL

from sports_server.utils.config import config as app_config

TOP = 3


@ttl_cache(ttl=app_config["espn"]["cache_seconds"])
def load_scorers():
    """Get every NBA player's team and average points this season.

    Returns:
        A list of dicts, best scorers first, with the name, team, games
        played and average points.

    Raises:
        httpx.HTTPError: If ESPN can't be reached.
    """
    response = httpx.get(AVERAGES_URL, params=AVERAGES_PARAMS, timeout=app_config["espn"]["timeout_seconds"])
    response.raise_for_status()
    scorers = []
    for player in response.json()["athletes"]:
        values = {category["name"]: category["values"] for category in player["categories"]}
        scorers.append(
            {
                "name": player["athlete"]["displayName"],
                "team": player["athlete"]["teamName"],
                "games_played": int(values["general"][0]),
                "average_points": round(values["offensive"][0], 1),
            }
        )
    scorers.sort(key=lambda player: player["average_points"], reverse=True)
    return scorers


def top_scorers(team: str) -> dict:
    """Get an NBA team's top three scorers this season.

    Args:
        team: The team's name, such as Boston Celtics or Lakers.

    Returns:
        How many games the team has played, and its top scorers, best
        first, with their games played and average points. Injured
        players are included. If the name isn't clear, an error with the
        names to choose from.
    """
    found = all_games(team)
    if found["status"] == "error":
        return found
    players = [scorer for scorer in load_scorers() if found["team"].endswith(scorer["team"])]
    return {
        "status": "success",
        "team": found["team"],
        "team_games": len(found["games"]),
        "players": players[:TOP],
    }
