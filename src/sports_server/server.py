"""An MCP server with live soccer and NBA tools."""

from fastmcp import FastMCP

from match_predictor import games as soccer
from nba_predictor import games as nba
from nba_predictor import injuries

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

if __name__ == "__main__":
    mcp.run(show_banner=False)

