{{
    config(
        materialized='table',
        tags=['dim_process_state']
    )
}}
SELECT
    distinct
    cityHash64(UPPER(state)) as sk_id,
    UPPER(state) as state_name,
    toUInt8(CASE UPPER(state)
        WHEN 'IDLE' THEN 1
        WHEN 'FILL' THEN 2
        WHEN 'HEATUP' THEN 3
        WHEN 'HOLD' THEN 4
        WHEN 'COOL' THEN 5
        WHEN 'DISCHARGE' THEN 6
        ELSE 0
    END) AS stage_order,
    now64() as job_insertdate,
    now64() as job_updatedate
FROM {{ source('l1_raw', 'raw_pasteurization_process_sensor') }}