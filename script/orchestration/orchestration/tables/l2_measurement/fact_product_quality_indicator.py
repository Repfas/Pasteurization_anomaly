from orchestration.dbt_common import dbt_table

table_asset, job = dbt_table("fact_product_quality_indicator")
