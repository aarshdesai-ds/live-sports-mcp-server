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
"""

mcp = FastMCP(
    name = "sports",
    instructions = INSTRUCTIONS
)

mcp.tool(soccer.recent_games, name = "soccer_recent_games")
mcp.tool(soccer.season_record, name = "soccer_season_record")
mcp.tool(nba.recent_games, name = "nba_recent_games")
mcp.tool(nba.season_record, name = "nba_season_record")
mcp.tool(nba.rest_days, name = "nba_rest_days")
mcp.tool(injuries.missing_players, name = "nba_missing_players")
mcp.tool(scorers.top_scorers, name = "nba_top_scorers")

@mcp.tool
def soccer_next_games() -> dict:
    """Get the next Premier League games that haven't started yet.

    Returns:
        The games, each with the kickoff time in the UK and both teams.
    """
    return {"status": "success", "games": soccer.upcoming_games()}

@mcp.tool
def nba_next_games() -> dict:
    """Get the NBA games on the next game day that haven't started yet.

    Returns:
        The games, each with the tip-off time and date in New York, and
        both teams.
    """
    games = nba.upcoming_games()
    next_day = [game for game in games if game['date'] == games[0]['date']]
    return {"status": "success", "games": next_day}

if __name__ == "__main__":
    mcp.run(show_banner=False)

