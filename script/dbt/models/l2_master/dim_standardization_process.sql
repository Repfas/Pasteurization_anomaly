{{
    config(
        materialized='table',
        tags=['dim_standardization_process']
    )
}}

SELECT
    distinct
    cityHash64(UPPER(parameter), UPPER(state)) as sk_id,
    UPPER(parameter) as parameter,
    UPPER(state) as state_name,
    min_value,
    max_value,
    cityHash64(UPPER(unit)) as unit_sk_id,
    source,
    now64() as job_insertdate,
    now64() as job_updatedate
FROM {{ source('l1_raw', 'raw_standardization_parameter') }}
