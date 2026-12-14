from orchestration.dbt_common import dbt_table

table_asset, job = dbt_table("fact_process_safety_indicator")
