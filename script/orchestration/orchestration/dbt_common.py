import os

from dagster import AssetExecutionContext, AssetSelection, define_asset_job
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets

from framework import config  # noqa: F401  (importing it fills os.environ)

dbt_project = DbtProject(project_dir=os.environ["DBT_PROJECT_PATH"])
dbt_project.prepare_if_dev()  # builds manifest.json when running dagster dev


def dbt_table(table: str):
    """Return the asset and the job of one dbt model."""

    # the op is named dbt_<table> so it does not clash with the job name
    @dbt_assets(manifest=dbt_project.manifest_path, select=table, name=f"dbt_{table}")
    def table_asset(context: AssetExecutionContext, dbt: DbtCliResource):
        yield from dbt.cli(["build"], context=context).stream()

    job = define_asset_job(table, selection=AssetSelection.assets(table_asset))
    return table_asset, job
