import re

import pandas as pd
from clickhouse_connect.driver.client import Client

from framework.logger import get_logger

log = get_logger(__name__)

_TABLE_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?$")
_COLUMN_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _check_table(table: str) -> None:
    if not _TABLE_PATTERN.match(table):
        raise ValueError(f"Invalid table name: {table}")


def truncate_insert(client: Client, table: str, df: pd.DataFrame) -> int:
    """Empty the table, then insert every row as is. Returns the row count."""
    _check_table(table)
    client.command(f"TRUNCATE TABLE IF EXISTS {table}")
    client.insert_df(table, df)
    log.info("truncate insert: %s rows into %s", len(df), table)
    return len(df)


def delete_insert(
    client: Client, table: str, df: pd.DataFrame, key_column: str
) -> int:
    """Delete the rows whose key appears in df, then insert df. Returns the row count.

    Example: key_column="time_key" replaces the days that are present in df.
    """
    _check_table(table)
    if not _COLUMN_PATTERN.match(key_column):
        raise ValueError(f"Invalid column name: {key_column}")

    keys = df[key_column].drop_duplicates().tolist()
    if keys:
        client.command(
            f"ALTER TABLE {table} DELETE WHERE has(%(keys)s, {key_column})",
            parameters={"keys": keys},
            settings={"mutations_sync": 1},  # wait until the delete is done
        )
    client.insert_df(table, df)
    log.info("delete insert: %s rows into %s (%s keys)", len(df), table, len(keys))
    return len(df)
