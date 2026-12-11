import os

import clickhouse_connect
from clickhouse_connect.driver.client import Client

from framework import config  # noqa: F401  (importing it fills os.environ)
from framework.logger import get_logger

log = get_logger(__name__)


def _env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing setting: {name} (see framework/config.py)")
    return value


def get_client(readonly: bool = False) -> Client:
    """Return a ClickHouse client.

    readonly=False: full access user, for the pipeline (ingestion, ML scoring).
    readonly=True: read-only user, for the app and the chatbox.
    """
    prefix = "CLICKHOUSE_READONLY" if readonly else "CLICKHOUSE"
    try:
        client = clickhouse_connect.get_client(
            host=_env("CLICKHOUSE_HOST"),
            port=int(_env("CLICKHOUSE_PORT")),
            username=_env(f"{prefix}_USER"),
            password=_env(f"{prefix}_PASSWORD"),
        )
        log.info("ClickHouse connection established (readonly=%s).", readonly)
        return client
    except Exception as e:
        log.error("Error creating ClickHouse connection: %s", e)
        raise
