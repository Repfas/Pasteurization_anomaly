from dagster import AssetKey, AssetSelection, asset, define_asset_job

from framework import config  # noqa: F401  (importing it fills os.environ)
from ml import anomaly_scoring as scoring_job


# the model reads the two l2 facts and dim_process_state, so it runs after them
@asset(
    key_prefix="l2_measurement",
    group_name="l2_measurement",
    deps=[
        AssetKey(["l2_master", "dim_process_state"]),
        AssetKey(["l2_measurement", "fact_process_safety_indicator"]),
        AssetKey(["l2_measurement", "fact_product_quality_indicator"]),
    ],
)
def fact_anomaly_result() -> None:
    scoring_job.main()


table_asset = fact_anomaly_result
job = define_asset_job("fact_anomaly_result", selection=AssetSelection.assets(table_asset))
