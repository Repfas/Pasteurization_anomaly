"""Ask every golden question in a fresh conversation and score the SQL Gemini wrote.

Run: python -m ai.eval.run_eval
Questions are not saved to app_log.chat_trace, so the real log stays clean.
"""

from pathlib import Path

import yaml
from google import genai

from ai.chat import ask, new_trace

GOLDEN_FILE = Path(__file__).parent / "golden_questions.yml"


def check(expect: dict, sql_queries: list) -> list:
    """Return what went wrong, empty list = pass."""
    sql = " ".join(sql_queries).lower()
    problems = []

    if expect.get("no_query") and sql_queries:
        problems.append("ran SQL but should not have")
    for text in expect.get("sql_contains", []):
        if text.lower() not in sql:
            problems.append(f"SQL missing: {text}")
    for text in expect.get("sql_not_contains", []):
        if text.lower() in sql:
            problems.append(f"SQL should not contain: {text}")
    return problems


def main():
    cases = yaml.safe_load(GOLDEN_FILE.read_text(encoding="utf-8"))["cases"]
    client = genai.Client()

    passed = 0
    for case in cases:
        trace = new_trace(case["question"])
        try:
            ask(client, case["question"], previous_id=None, trace=trace, log=False)
            problems = check(case["expect"], trace["sql_queries"])
            # right-looking SQL is not enough: at least one query must really run
            if trace["sql_queries"] and len(trace["errors"]) >= len(trace["sql_queries"]):
                problems.append(f"no query succeeded: {trace['errors'][-1][:150]}")
        except Exception as e:
            problems = [f"error: {str(e)[:200]}"]

        passed += not problems
        print(f"{'PASS' if not problems else 'FAIL'}  {case['id']}")
        for problem in problems:
            print(f"      - {problem}")
        if problems:
            for sql in trace["sql_queries"]:
                print(f"      sql: {' '.join(sql.split())}")

    print(f"\nScore: {passed}/{len(cases)}")


if __name__ == "__main__":
    main()
