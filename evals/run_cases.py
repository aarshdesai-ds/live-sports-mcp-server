"""Ask the chat agent every labelled question and save what it did."""

import asyncio
import json
import time
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from sports_server.agents.chat.agent import root_agent, sports_tools

APP_NAME = "sports_server"
USER_ID = "evals"
PROJECT_DIR = Path(__file__).resolve().parents[1]
AT_ONCE = 4
CASES_FILE = PROJECT_DIR / "evals" / "cases.jsonl"
RESULTS_FILE = PROJECT_DIR / "evals" / "results" / "new_descriptions.jsonl"


async def ask(question):
    """Ask the chat agent one question, in a new conversation.

    A failure is reported, not raised, so one question can't stop a run.

    Args:
        question: The question, exactly as it is in the cases file.

    Returns:
        A dict with the "answer" or None, the "calls" as a list of dicts
        with the "tool" and its "result", the "error" or None, "tokens"
        and "seconds".
    """
    runner = InMemoryRunner(agent=root_agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(app_name=APP_NAME, user_id=USER_ID)
    message = types.Content(role="user", parts=[types.Part(text=question)])
    calls = []
    answer = None
    error = None
    tokens = 0
    start = time.perf_counter()
    try:
        async for event in runner.run_async(user_id=USER_ID, session_id=session.id, new_message=message):
            if event.usage_metadata:
                tokens += event.usage_metadata.total_token_count or 0
            if event.error_code:
                error = f"{event.error_code}: {event.error_message}"
            for call in event.get_function_responses():
                calls.append(
                    {"tool": call.name, "result": call.response.get("structuredContent") or call.response}
                )
            if event.is_final_response() and event.content and event.content.parts:
                pieces = "".join(part.text for part in event.content.parts if part.text and not part.thought)
                if pieces:
                    answer = pieces
    except Exception as e:
        error = error or f"{type(e).__name__}: {e}"
    if answer is None and not error:
        error = "No answer"
    return {
        "answer": answer,
        "calls": calls,
        "error": error,
        "tokens": tokens,
        "seconds": round(time.perf_counter() - start, 1),
    }


async def run_cases(cases, path):
    """Ask every question that has no saved result yet.

    A failed question is not saved, so running this again fills in what
    is missing.

    Args:
        cases: The questions, as dicts from the cases file.
        path: The file to save to, with one result on each line.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.strip():
                saved = json.loads(line)
                done.add(saved["id"])

    limit = asyncio.Semaphore(AT_ONCE)

    async def ask_one(case):
        async with limit:
            result = await ask(case["question"])
            if result["error"]:
                print(case["id"], "FAILED", result["error"])
                return
            saved = {"id": case["id"], **result}
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(saved, ensure_ascii=False) + "\n")
            print(case["id"], [call["tool"] for call in result["calls"]], result["seconds"])

    waiting = [ask_one(case) for case in cases if case["id"] not in done]
    await asyncio.gather(*waiting)


async def main():
    """Ask every question that has no saved result yet."""
    lines = CASES_FILE.read_text(encoding="utf-8").split("\n")
    cases = [json.loads(line) for line in lines if line.strip()]
    await run_cases(cases, RESULTS_FILE)
    await sports_tools.close()


if __name__ == "__main__":
    load_dotenv(PROJECT_DIR / ".env")
    asyncio.run(main())
