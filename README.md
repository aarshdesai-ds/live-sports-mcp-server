# Live Sports MCP Server: Premier League and NBA Facts for Any AI App

An MCP server that gives AI apps **nine live tools** for the Premier League and the NBA: results, form, upcoming games, injuries, rest and top scorers. The tools come from two separate prediction projects and are shared here without copying their code. It includes a **chat agent** that knows nothing about either sport except what the server tells it. Built with FastMCP and Google ADK.

*This is an independent learning project. It is not affiliated with the Premier League, the NBA or ESPN.*

---

## At a Glance

| | Result |
|---|---|
| Tools | **9**: 3 for the Premier League and 6 for the NBA |
| Code copied from the two source projects | **None**. They are imported |
| API keys the server needs | **None**. Only the chat agent needs one |
| A question its tools couldn't answer | The agent **said so** instead of guessing |
| The same question after one new tool | **All 5 teams right**, plus one marked as doubtful |
| 24 tool calls at once | **6.4 seconds** |
| Automated tests | **13 passing**, with 0 calls to a real model |

---

## Table of Contents

- [At a Glance](#at-a-glance)
- [Overview](#overview)
- [Design Questions](#design-questions)
- [How It Works](#how-it-works)
- [Key Design Decisions and Findings](#key-design-decisions-and-findings)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [How to Run](#how-to-run)
- [Use It in Another AI App](#use-it-in-another-ai-app)
- [Testing](#testing)
- [Known Limitations](#known-limitations)
- [Ideas for Extension](#ideas-for-extension)
- [Related Projects](#related-projects)
- [Data Source](#data-source)

---

## Overview

A language model's knowledge of sports is always out of date. It doesn't know last night's score or who is injured tonight. The two prediction projects already had tools for this, but only their own agents could use them.

This server makes those tools available through the **Model Context Protocol (MCP)**, so any app that supports it can use them:

```
                     ┌── the two predictors (import them directly)
 soccer + NBA tools ─┤
                     └── this MCP server ──┬── the chat agent in this repository
                                           └── any other AI app that supports MCP
```

---

## Design Questions

- How can several AI apps share the same tools without copying them?
- What happens when two projects have tools with the same name?
- Will an agent admit that its tools can't answer a question?
- How do you keep answers fresh when a server stays open for days?

---

## How It Works

### The tools

| Tool | What it returns | Code |
|---|---|---|
| `soccer_recent_games(team)` | A Premier League team's last five games, with expected goals (xG) | [`match_predictor/games.py`](https://github.com/aarshdesai-ds/premier-league-debate-agents/blob/main/src/match_predictor/games.py) |
| `soccer_season_record(team)` | Its record and average xG, at home and away | [`match_predictor/games.py`](https://github.com/aarshdesai-ds/premier-league-debate-agents/blob/main/src/match_predictor/games.py) |
| `soccer_next_games()` | The next games that haven't started | [`server.py`](src/sports_server/server.py), [`match_predictor/games.py`](https://github.com/aarshdesai-ds/premier-league-debate-agents/blob/main/src/match_predictor/games.py) |
| `nba_recent_games(team)` | An NBA team's last ten games | [`nba_predictor/games.py`](https://github.com/aarshdesai-ds/nba-specialist-agents/blob/main/src/nba_predictor/games.py) |
| `nba_season_record(team)` | Its record and average margin, at home and away | [`nba_predictor/games.py`](https://github.com/aarshdesai-ds/nba-specialist-agents/blob/main/src/nba_predictor/games.py) |
| `nba_rest_days(team)` | Its days off before the next game, and its games in the last 7 days | [`nba_predictor/games.py`](https://github.com/aarshdesai-ds/nba-specialist-agents/blob/main/src/nba_predictor/games.py) |
| `nba_missing_players(team)` | Injured and resting players, top scorers first | [`nba_predictor/injuries.py`](https://github.com/aarshdesai-ds/nba-specialist-agents/blob/main/src/nba_predictor/injuries.py) |
| `nba_top_scorers(team)` | Its three best scorers, whether or not they are injured | [`scorers.py`](src/sports_server/scorers.py) |
| `nba_next_games()` | The games on the next game day that haven't started | [`server.py`](src/sports_server/server.py), [`nba_predictor/games.py`](https://github.com/aarshdesai-ds/nba-specialist-agents/blob/main/src/nba_predictor/games.py) |

**An AI app that connects to this server sees only each tool's name, description, inputs and answers, not its code.** To read how a tool works, follow its link in the Code column. Six of the nine tools are written in two other repositories, and the two `next_games` tools use their code too:

- **Soccer tools:** [premier-league-debate-agents](https://github.com/aarshdesai-ds/premier-league-debate-agents)
- **NBA tools:** [nba-specialist-agents](https://github.com/aarshdesai-ds/nba-specialist-agents), except `nba_top_scorers`, which is written here

If a team's name isn't clear, the answer is an error with the names to choose from, so the model can correct itself.

### The chat agent

`sports_agent` starts the server itself and talks to it over stdio. It has no other tools. Its rules are to always look things up, to say when its tools can't answer, to give the time zone with every game time, and to describe the evidence **without predicting a percentage**. That is the predictors' job.

---

## Key Design Decisions and Findings

**Import the tools, don't copy them.** Each function is added with one line, such as `mcp.tool(nba.rest_days, name="nba_rest_days")`. A fix in one of the source projects reaches the server without any change here.

**Every name starts with its sport.** Both projects have `recent_games` and `season_record`. Without the prefixes, a model couldn't tell them apart. A test fails if a tool's name or description doesn't say which sport it is for.

**The agent admitted what it didn't know.** It was asked which of the night's NBA teams were missing their top scorer. At the time, the tools listed only *missing* players, so nothing showed who a team's best scorer was. The agent answered that it could not say "without guessing". A predictor in the NBA project, with the same gap, had stated a wrong top scorer as fact.

**One small tool closed the gap.** After `nba_top_scorers` was added, the agent named all five teams correctly. It listed a sixth separately, because that player was only doubtful. The prompt did not change.

**The new tool lives here on purpose.** Adding it to the NBA project would have changed what the predictors see in the middle of their test.

**The data expires after 10 minutes.** The source projects first remembered each download until the program closed. That is fine for a script, but a server left open overnight would have kept giving yesterday's results.

**A long list is cut before the model sees it.** The NBA had 236 games left in the month. `nba_next_games` returns only the next game day.

---

## Project Structure

```
live-sports-mcp-server/
│
├── README.md
├── .github/workflows/ci.yml     # GitHub runs ruff and the offline tests on every push
├── pyproject.toml               # Package settings: name, dependencies, pytest and ruff config
├── config.yaml                  # Model, temperature, MCP and ESPN timeouts, scorer cache time
├── .env                         # Not committed: the Gemini API key, for the chat agent only
│
├── src/sports_server/            # The installable package: import sports_server
│   ├── server.py                # The MCP server: adds all nine tools
│   ├── scorers.py               # Each NBA team's top scorers
│   ├── agents/chat/agent.py     # The chat agent
│   └── utils/config.py          # Reads config.yaml
│
└── tests/                       # 13 offline tests in 4 files
```

| Part | Lines (rounded) |
|---|---|
| Application | 150 |
| Tests | 140 |

---

## Requirements

Python 3.11 or newer (developed on 3.13), and the two source projects:

- [premier-league-debate-agents](https://github.com/aarshdesai-ds/premier-league-debate-agents), which installs the `match_predictor` package
- [nba-specialist-agents](https://github.com/aarshdesai-ds/nba-specialist-agents), which installs the `nba_predictor` package

They are not on PyPI, so they have to be installed from their own folders. The other packages are listed in `pyproject.toml`:

```
fastmcp
google-adk
httpx
cachetools
```

The chat agent also needs a Gemini API key. The server does not.

---

## How to Run

1. Clone all three repositories next to each other, and create one virtual environment:
   ```powershell
   git clone https://github.com/aarshdesai-ds/premier-league-debate-agents.git
   git clone https://github.com/aarshdesai-ds/nba-specialist-agents.git
   git clone https://github.com/aarshdesai-ds/live-sports-mcp-server.git
   python -m venv venv
   venv\Scripts\activate
   ```

2. Install them in this order:
   ```powershell
   python -m pip install -e ./premier-league-debate-agents
   python -m pip install -e ./nba-specialist-agents
   python -m pip install -e "./live-sports-mcp-server[dev]"
   ```

3. Go to the server's folder, list its tools and call one:
   ```powershell
   cd live-sports-mcp-server
   fastmcp list src/sports_server/server.py
   fastmcp call src/sports_server/server.py nba_season_record team=celtics
   ```

4. To use the chat agent, create a `.env` file in this folder:
   ```
   GOOGLE_API_KEY=your-key-here
   ```
   Then start it:
   ```powershell
   adk run src/sports_server/agents/chat
   ```

Some questions to try:

- Who's playing in the NBA tonight?
- Which of those teams are missing their top scorer?
- How have Arsenal done at home this season?

---

## Use It in Another AI App

The server speaks MCP over stdio, so an app needs only the command that starts it. For Claude Code:

```powershell
claude mcp add sports --scope user -- C:\full\path\to\venv\Scripts\python.exe -m sports_server.server
```

Use the full path to the Python in your virtual environment, because that is where the three packages are installed. Other apps need the same command and arguments in their own settings.

---

## Testing

**13 tests pass in about five seconds**, with no downloads, no real model calls and no API key.

| Area | Tests |
|---|---|
| Server, asked through an MCP client | 5 |
| Top scorers | 2 |
| Chat agent, including one against the real server | 2 |
| Settings read from `config.yaml` | 4 |

```powershell
python -m pytest -m "not llm"
```

`-m "not llm"` skips any test marked `llm`, which would call Gemini. None are marked yet, so today it runs all 13.

Before pushing, the same checks GitHub runs:

```powershell
ruff check .
ruff format --check .
```

**CI:** every push to `main` and every pull request runs these checks on GitHub (`.github/workflows/ci.yml`). It also checks out `premier-league-debate-agents` and `nba-specialist-agents` and installs them first, so a change in either repository that breaks the server turns this CI red. `GOOGLE_API_KEY` comes from the repository secret, never from a file.

**The tests were tested too.** 5 bugs were planted one at a time in copies of the code, and the first 9 tests caught all 5. These rounds were run by hand and are not part of the repository.

---

## Known Limitations

- **The chat agent has been checked by hand on a few questions only.** There is no scored test set.
- **The server runs on your own computer**, over stdio. It has no web address and no sign-in.
- **Injuries, rest and top scorers are for the NBA only.** There is no source for them in the soccer project.
- **Upcoming NBA games cover the current month only.**
- **Long streaks are cut short**, because the recent games tools show five or ten games.
- **ESPN's API is not documented** and can change without notice.

---

## Ideas for Extension

### 1. A scored test set for the chat agent
Write questions with known answers, including some that the tools can't answer.

### 2. Run it as a web service
Use MCP's HTTP transport, with sign-in and a limit on requests.

### 3. Let it predict
Add each predictor as a tool, once their scores show which version is better.

### 4. More leagues
The soccer data source covers other leagues too.

---

## Related Projects

- [Premier League Debate Agents](https://github.com/aarshdesai-ds/premier-league-debate-agents): two agents argue for a side, and a judge predicts.
- [NBA Specialist Agents](https://github.com/aarshdesai-ds/nba-specialist-agents): form, injury and rest specialists report to a judge.

---

## Data Source

- **Premier League:** [football-data.co.uk](https://www.football-data.co.uk)
- **NBA:** ESPN's public web API, which is undocumented and needs no key

See each website for its terms of use.
