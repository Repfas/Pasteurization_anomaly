from orchestration.dbt_common import dbt_table

table_asset, job = dbt_table("dim_standardization_process")
