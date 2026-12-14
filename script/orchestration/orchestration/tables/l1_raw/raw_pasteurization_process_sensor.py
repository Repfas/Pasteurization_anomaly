from dagster import AssetSelection, asset, define_asset_job

from framework import config  # noqa: F401  (importing it fills os.environ)
from ingestion import raw_pasteurization_process_sensor as ingestion_job


# key_prefix + function name must match source('l1_raw', <table>) in dbt
@asset(key_prefix="l1_raw", group_name="l1_raw")
def raw_pasteurization_process_sensor() -> None:
    ingestion_job.main()


table_asset = raw_pasteurization_process_sensor
job = define_asset_job("raw_pasteurization_process_sensor", selection=AssetSelection.assets(table_asset))
