from dagster import Definitions
from dagster_dbt import DbtCliResource

from orchestration.dbt_common import dbt_project
from orchestration.process import csv_to_l1, process_pasteurization
from orchestration.tables.l1_raw import (
    raw_pasteurization_process_sensor,
    raw_standardization_parameter,
)
from orchestration.tables.l2_master import (
    dim_process_state,
    dim_standardization_process,
    dim_time,
    dim_unit,
)
from orchestration.tables.l2_measurement import (
    fact_anomaly_result,
    fact_process_indicator,
    fact_process_safety_indicator,
    fact_product_quality_indicator,
)
from orchestration.tables.l3_mart import (
    efficiency_monitoring_dmart,
    process_safety_dmart,
    product_quality_dmart,
)

# add a new table file here
TABLES = [
    raw_pasteurization_process_sensor,
    raw_standardization_parameter,
    dim_process_state,
    dim_standardization_process,
    dim_time,
    dim_unit,
    fact_process_indicator,
    fact_process_safety_indicator,
    fact_product_quality_indicator,
    fact_anomaly_result,
    efficiency_monitoring_dmart,
    process_safety_dmart,
    product_quality_dmart,
]

defs = Definitions(
    assets=[table.table_asset for table in TABLES],
    jobs=[
        *[table.job for table in TABLES],
        csv_to_l1.job,
        process_pasteurization.job,
    ],
    schedules=[process_pasteurization.schedule],
    resources={"dbt": DbtCliResource(project_dir=dbt_project)},
)
