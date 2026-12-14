import os
from pathlib import Path

import pandas as pd

from framework.connection import get_client
from framework.etl import run_etl
from framework.loaders import create_table, truncate_insert

TABLE = "l1_raw.raw_pasteurization_process_sensor"
FILE_NAME = "pasteurization_process_sensor.csv"


def extract() -> pd.DataFrame:
    return pd.read_csv(Path(os.environ["SOURCE_DIR"]) / FILE_NAME)


def transform(df: pd.DataFrame) -> pd.DataFrame:
    df["job_insertdate"] = pd.Timestamp.now().floor("s").tz_localize("UTC")
    return df


def load(df: pd.DataFrame) -> None:
    client = get_client()
    create_table(client, TABLE, df)
    truncate_insert(client, TABLE, df)


def main() -> None:
    run_etl(TABLE, extract, transform, load)


if __name__ == "__main__":
    main()
