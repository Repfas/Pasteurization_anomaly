"""Tool: run a read-only SELECT on the ClickHouse l3_mart tables.

The guard here gives Gemini a clear error message. The real protection is the
read-only database user, which only has SELECT on l3_mart.
"""

import re

from framework.connection import get_client

MAX_ROWS = 50

# the "name card": the only thing Gemini sees about the function
DECLARATION = {
    "type": "function",
    "name": "run_sql",
    "description": (
        "Run one ClickHouse SELECT query on the l3_mart tables and return the rows. "
        f"At most {MAX_ROWS} rows are returned, so aggregate when possible."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "sql": {"type": "string", "description": "A single ClickHouse SELECT query. Always write l3_mart.<table>."},
        },
        "required": ["sql"],
    },
}


def check_sql(query: str):
    """Return the reason the query is rejected, or None if it may run."""
    if not re.match(r"(?i)(select|with)\b", query):
        return "Only SELECT queries are allowed."
    if ";" in query:
        return "Only one query at a time."
    if re.search(r"(?i)\b(l1_raw|l2_master|l2_measurement|system|information_schema)\s*\.", query):
        return "Only l3_mart tables are allowed."
    if "l3_mart." not in query.lower():
        return "Write the table as l3_mart.<table>."
    return None


def run_sql(sql: str) -> dict:
    query = sql.strip().rstrip(";").strip()

    reason = check_sql(query)
    if reason:
        return {"error": reason}

    try:
        result = get_client(readonly=True).query(query)
    except Exception as e:
        return {"error": str(e)[:500]}  # sent back so Gemini can fix its query

    rows = [dict(zip(result.column_names, row)) for row in result.result_rows[:MAX_ROWS]]
    return {"rows": rows, "truncated": len(result.result_rows) > MAX_ROWS}
