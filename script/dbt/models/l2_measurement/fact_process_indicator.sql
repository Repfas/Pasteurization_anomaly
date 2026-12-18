{{
    config(
        materialized='table',
        tags=['fact_process_indicator']
    )
}}

WITH min_elapsed_second AS (
    SELECT
        batch_id,
        min(timestamp) AS min_elapsed_second
    FROM {{ source('l1_raw', 'raw_pasteurization_process_sensor') }}
    GROUP BY batch_id
)
SELECT
    cityHash64(s.batch_id, toDateTime(s.event_time)) AS sk_id,
    s.batch_id AS batch_id,
    toYYYYMMDD(toDateTime(s.event_time)) AS time_sk_id,
    toDateTime(s.event_time) AS event_time,
    formatDateTime(toDateTime(s.event_time), '%Y%m') AS period,
    cityHash64(upper(s.state)) AS process_state_sk_id,
    s.timestamp - mes.min_elapsed_second AS elapsed_second,
    s.Q_in AS inlet_flow_rate,
    now64() AS job_insertdate,
    now64() AS job_updatedate
FROM {{ source('l1_raw', 'raw_pasteurization_process_sensor') }} s
LEFT JOIN min_elapsed_second mes
    ON s.batch_id = mes.batch_id
