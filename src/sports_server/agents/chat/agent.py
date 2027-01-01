"""A chat agent that answers questions about soccer and the NBA."""

import sys

from google.adk.agents import Agent
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from google.genai import types
from mcp import StdioServerParameters

from sports_server.utils.config import config as app_config

MODEL = app_config["llm"]["model"]

CHAT_RULES = """You answer questions about this season's Premier League and NBA teams.

1. Always use your tools. Never answer from memory, because what you
   remember about results, players and injuries is out of date.
2. Use the tools for the right sport. If a question could be about either
   one, ask which sport the person means.
3. If a team's name isn't clear, pick the right one from the tool's list and
   try again. If you can't tell which one they mean, ask.
4. If your tools can't answer something, say so. Don't guess.
5. Say which time zone a game's time is in.

Keep answers short, and include the numbers that matter. If someone asks who
will win, give the evidence for both teams, but don't give a percentage.
"""

sports_tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=["-m", "sports_server.server"],
        ),
        timeout=app_config["mcp"]["timeout_seconds"],
    )
)

root_agent = Agent(
    name = "sports_agent",
    model = MODEL,
    description = "Answers questions about soccer and the NBA.",
    instruction = CHAT_RULES,
    tools = [sports_tools],
    generate_content_config = types.GenerateContentConfig(
        temperature = app_config["llm"]["temperature"]
    ),
)
