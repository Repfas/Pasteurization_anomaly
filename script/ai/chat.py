import json
import time
from datetime import date
from pathlib import Path

from google import genai

from ai import chat_log
from ai.tools import run_sql
from framework import config  # noqa: F401  (importing it fills os.environ)

MODEL = "gemini-3.1-flash-lite"
MAX_TOOL_ROUNDS = 8

AI_DIR = Path(__file__).parent
# one data dictionary per dmart, all sent on every request
SEMANTIC_FILES = [
    "efficiency_monitoring_dmart.yml",
    "process_safety_dmart.yml",
    "product_quality_dmart.yml",
]

TOOLS = [run_sql.DECLARATION]
FUNCTIONS = {"run_sql": run_sql.run_sql}


# fixed rules + data dictionary, sent on every request
def build_system_instruction() -> str:
    rules = (AI_DIR / "prompts" / "system_instruction.md").read_text(encoding="utf-8")
    dictionary = [(AI_DIR / "semantic" / name).read_text(encoding="utf-8") for name in SEMANTIC_FILES]
    return "\n".join([rules.replace("{today}", date.today().isoformat()), *dictionary])


def new_trace(question) -> dict:
    return {
        "question": question,
        "sql_queries": [],
        "errors": [],
        "answer": "",
        "model": MODEL,
        "api_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "duration_ms": 0,
    }


# one question: run the loop, then save what happened, even if it failed.
# The eval passes its own trace (to read the SQL) and log=False (to keep the log clean).
def ask(client, question, previous_id=None, trace=None, log=True):
    trace = trace if trace is not None else new_trace(question)
    started = time.perf_counter()
    try:
        answer, previous_id = run_loop(client, question, previous_id, trace)
        trace["answer"] = answer or ""
        return answer, previous_id
    except Exception as e:
        trace["errors"].append(str(e)[:500])
        raise
    finally:
        trace["duration_ms"] = int((time.perf_counter() - started) * 1000)
        if log:
            chat_log.save(trace)


# the loop: keep running tools until Gemini answers with text
def run_loop(client, question, previous_id, trace):
    user_input = question
    system_instruction = build_system_instruction()

    for _ in range(MAX_TOOL_ROUNDS):
        history = {"previous_interaction_id": previous_id} if previous_id else {}
        interaction = client.interactions.create(
            model=MODEL,
            input=user_input,
            tools=TOOLS,
            system_instruction=system_instruction,
            **history,
        )
        previous_id = interaction.id

        trace["api_calls"] += 1
        if usage := interaction.usage:
            trace["input_tokens"] += usage.total_input_tokens or 0
            # thinking tokens are billed as output
            trace["output_tokens"] += (usage.total_output_tokens or 0) + (usage.total_thought_tokens or 0)

        calls = [step for step in interaction.steps if step.type == "function_call"]
        if not calls:
            return interaction.output_text, previous_id

        user_input = []
        for call in calls:
            print(f"  [tool] {call.name}: {call.arguments.get('sql')}")
            result = FUNCTIONS[call.name](**call.arguments)
            trace["sql_queries"].append(call.arguments.get("sql", ""))
            if "error" in result:
                trace["errors"].append(result["error"])
            text = json.dumps(result, default=str)  # default=str handles dates
            print(f"  [result] {text[:300]}")
            user_input.append(
                {
                    "type": "function_result",
                    "name": call.name,
                    "call_id": call.id,
                    "result": [{"type": "text", "text": text}],
                }
            )

    # start a fresh conversation: the last tool calls were never answered
    return "Maaf, gue belum berhasil ngambil datanya. Coba tanya dengan cara lain.", None


def main():
    client = genai.Client()  # reads GEMINI_API_KEY from os.environ
    previous_id = None

    while True:
        question = input("\nkamu: ").strip()
        if question.lower() in ("", "exit", "quit"):
            break

        answer, previous_id = ask(client, question, previous_id)
        print(f"\ngemini: {answer}")


if __name__ == "__main__":
    main()
