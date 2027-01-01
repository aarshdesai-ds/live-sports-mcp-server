"""Tests for the chat agent's setup. The model is never called."""

import asyncio

from sports_server.agents.chat.agent import root_agent, sports_tools


def test_the_agent_gets_its_tools_from_the_server():
    async def names():
        try:
            return {tool.name for tool in await sports_tools.get_tools()}
        finally:
            await sports_tools.close()

    found = asyncio.run(names())
    assert root_agent.tools == [sports_tools]
    assert len(found) == 9
    assert {"soccer_next_games", "nba_next_games", "nba_missing_players"} <= found


def test_the_agent_has_no_randomness():
    assert root_agent.generate_content_config.temperature == 0
