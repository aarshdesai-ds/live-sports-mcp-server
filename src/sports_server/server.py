"""An MCP server with live soccer and NBA tools."""

from fastmcp import FastMCP
from match_predictor import games as soccer
from nba_predictor import games as nba
from nba_predictor import injuries

from sports_server import scorers

INSTRUCTIONS = """Live facts about Premier League and NBA teams this season.

Tools that start with soccer_ are for the Premier League, and tools that
start with nba_ are for the NBA. If a team's name isn't clear, the answer
lists the names to choose from: pick the right one and try again.

The code is public: https://github.com/aarshdesai-ds/live-sports-mcp-server
Its README links to the code behind each tool.
"""
SOCCER_RECENT = """Get a Premier League team's last five games.

Each game has the date, opponent, venue, goals, result and expected goals
(xg), which measure how good the chances were. Oldest game first.
Source: football-data.co.uk.
"""

SOCCER_RECORD = """Get a Premier League team's record this season, at home and away.

Gives games, wins, draws, losses and average expected goals (xg) for and
against. Source: football-data.co.uk.
"""

NBA_RECENT = """Get an NBA team's last ten games.

Each game has the date, opponent, venue, points and result, oldest first.
Only ten games are shown, so a winning or losing streak may be longer.
Source: ESPN.
"""

NBA_RECORD = """Get an NBA team's record this season, at home and away.

Gives games, wins, losses and average margin, which is points scored
minus points allowed per game. Source: ESPN.
"""

NBA_REST = """Get how rested an NBA team is for its next game.

Gives the next game, the full days off before it, and the games played in
the 7 days before it. 0 days off means two nights in a row. Only looks at
games in the current month. Source: ESPN.
"""

NBA_MISSING = """Get an NBA team's injured and resting players.

Gives each player's status, a note, games played, and average minutes and
points, top scorers first. Day-To-Day means the player may still play. If
a player has missed most of the season, the team's record already shows
it. Source: ESPN.
"""

NBA_SCORERS = """Get an NBA team's top three scorers this season.

Ranked by average points per game, with games played. Includes injured
players, so check nba_missing_players to see who is out. Source: ESPN.
"""

mcp = FastMCP(name="sports", instructions=INSTRUCTIONS)

mcp.tool(soccer.recent_games, name="soccer_recent_games", description=SOCCER_RECENT)
mcp.tool(soccer.season_record, name="soccer_season_record", description=SOCCER_RECORD)
mcp.tool(nba.recent_games, name="nba_recent_games", description=NBA_RECENT)
mcp.tool(nba.season_record, name="nba_season_record", description=NBA_RECORD)
mcp.tool(nba.rest_days, name="nba_rest_days", description=NBA_REST)
mcp.tool(injuries.missing_players, name="nba_missing_players", description=NBA_MISSING)
mcp.tool(scorers.top_scorers, name="nba_top_scorers", description=NBA_SCORERS)


@mcp.tool
def soccer_next_games() -> dict:
    """Get the next Premier League games that haven't started yet.

    Kickoff times are in UK time. Source: football-data.co.uk.

    Returns:
        The games, each with the kickoff time in the UK and both teams.
    """
    return {"status": "success", "games": soccer.upcoming_games()}


@mcp.tool
def nba_next_games() -> dict:
    """Get the NBA games on the next game day that haven't started yet.

    Tip-off times are in New York time. Only looks at games in the
    current month. Source: ESPN.

    Returns:
        The games, each with the tip-off time and date in New York, and
        both teams.
    """
    games = nba.upcoming_games()
    next_day = [game for game in games if game["date"] == games[0]["date"]]
    return {"status": "success", "games": next_day}


if __name__ == "__main__":
    mcp.run(show_banner=False)
