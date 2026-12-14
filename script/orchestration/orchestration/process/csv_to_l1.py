from dagster import AssetSelection, define_asset_job

# ingestion only: source files to l1
job = define_asset_job("csv_to_l1", selection=AssetSelection.groups("l1_raw"))
