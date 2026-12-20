"""Save one row per question to app_log.chat_trace.

Written by our own code with the admin user. The SQL from Gemini runs as the
read-only user, which has no grant on app_log, so the AI cannot read or write it.
"""

from framework.connection import get_client
from framework.logger import get_logger

log = get_logger(__name__)

TABLE = "app_log.chat_trace"
TABLE_DDL = f"""
CREATE TABLE IF NOT EXISTS {TABLE}
(
    logged_at     DateTime64(3) DEFAULT now64(3),
    question      String,
    sql_queries   Array(String),
    errors        Array(String),
    answer        String,
    model         String,
    api_calls     UInt8,
    input_tokens  UInt32,
    output_tokens UInt32,
    duration_ms   UInt32
)
ENGINE = MergeTree
ORDER BY logged_at
"""


def save(trace: dict) -> None:
    """A failed log must never break the chat, so errors are only reported."""
    try:
        client = get_client()
        client.command("CREATE DATABASE IF NOT EXISTS app_log")
        client.command(TABLE_DDL)
        client.insert(TABLE, [list(trace.values())], column_names=list(trace.keys()))
    except Exception as e:
        log.warning("Chat log not saved: %s", e)
