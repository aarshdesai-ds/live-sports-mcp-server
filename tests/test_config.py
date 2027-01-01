"""config.yaml holds the model settings and the timeouts; the code reads them from there."""

from sports_server import scorers
from sports_server.agents.chat.agent import MODEL, root_agent, sports_tools
from sports_server.utils.config import CONFIG_PATH, config, load_config


def test_config_file_is_at_the_project_root():
    assert CONFIG_PATH.name == "config.yaml"
    assert (CONFIG_PATH.parent / "pyproject.toml").exists()
    assert load_config() == config


def test_values_are_the_ones_the_code_used_before():
    assert config == {
        "llm": {"model": "gemini-3.8-flash", "temperature": 0},
        "mcp": {"timeout_seconds": 30},
        "espn": {"timeout_seconds": 20, "cache_seconds": 600},
    }


def test_the_code_uses_the_config():
    assert MODEL == root_agent.model == config["llm"]["model"]
    assert root_agent.generate_content_config.temperature == config["llm"]["temperature"]
    assert sports_tools._connection_params.timeout == config["mcp"]["timeout_seconds"]
    assert scorers.load_scorers.cache.ttl == config["espn"]["cache_seconds"]


def test_the_top_scorers_count_matches_the_tool_description():
    # The model reads "top three scorers": the count stays in the code.
    assert scorers.TOP == 3
    assert "top three scorers" in scorers.top_scorers.__doc__
