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


def _column_type(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        base = "Bool"
    elif pd.api.types.is_integer_dtype(series):
        base = "Int64"
    elif pd.api.types.is_float_dtype(series):
        base = "Float64"
    elif pd.api.types.is_datetime64_any_dtype(series):
        base = "DateTime('UTC')"
    else:
        base = "String"
    return f"Nullable({base})" if series.isna().any() else base


def create_table(
    client: Client, table: str, df: pd.DataFrame, order_by: list[str] | None = None
) -> None:
    """Create the database and table from the DataFrame types, if not there yet.

    order_by: sorting key of the table. Leave empty for raw tables.
    """
    _check_table(table)
    order_by = order_by or []
    for name in [*df.columns, *order_by]:
        if not _COLUMN_PATTERN.match(name):
            raise ValueError(f"Invalid column name: {name}")

    if "." in table:
        client.command(f"CREATE DATABASE IF NOT EXISTS {table.split('.')[0]}")

    columns = ", ".join(f"{name} {_column_type(df[name])}" for name in df.columns)
    client.command(
        f"CREATE TABLE IF NOT EXISTS {table} ({columns}) "
        f"ENGINE = MergeTree ORDER BY "
        f"{'(' + ', '.join(order_by) + ')' if order_by else 'tuple()'}"
    )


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
