{{
    config(
        materialized='table',
        tags=['efficiency_monitoring_dmart']
    )
}}
WITH dtime AS (
    SELECT
        sk_id,
        date AS production_date
    FROM {{ ref('dim_time') }}
), state_process AS (
    SELECT
        sk_id,
        state_name
    FROM {{ ref('dim_process_state') }}
), idle_state AS (
    SELECT
        batch_id,
        count(event_time) AS idle_duration_second
    FROM {{ ref('fact_process_indicator') }} fpi
    LEFT JOIN state_process sp
        ON fpi.process_state_sk_id = sp.sk_id
    WHERE sp.state_name = 'IDLE'
    GROUP BY batch_id
), fill_state AS (
    SELECT
        batch_id,
        count(event_time) AS fill_duration_second
    FROM {{ ref('fact_process_indicator') }} fpi
    LEFT JOIN state_process sp
        ON fpi.process_state_sk_id = sp.sk_id
    WHERE sp.state_name = 'FILL'
    GROUP BY batch_id
), heat_up_state AS (
    SELECT
        batch_id,
        count(event_time) AS heatup_duration_second
    FROM {{ ref('fact_process_indicator') }} fpi
    LEFT JOIN state_process sp
        ON fpi.process_state_sk_id = sp.sk_id
    WHERE sp.state_name = 'HEATUP'
    GROUP BY batch_id
), hold_state AS (
    SELECT
        batch_id,
        count(event_time) AS hold_duration_second
    FROM {{ ref('fact_process_indicator') }} fpi
    LEFT JOIN state_process sp
        ON fpi.process_state_sk_id = sp.sk_id
    WHERE sp.state_name = 'HOLD'
    GROUP BY batch_id
), cool_down_state AS (
    SELECT
        batch_id,
        count(event_time) AS cool_duration_second
    FROM {{ ref('fact_process_indicator') }} fpi
    LEFT JOIN state_process sp
        ON fpi.process_state_sk_id = sp.sk_id
    WHERE sp.state_name = 'COOL'
    GROUP BY batch_id
), discharge_state AS (
    SELECT
        batch_id,
        count(event_time) AS discharge_duration_second
    FROM {{ ref('fact_process_indicator') }} fpi
    LEFT JOIN state_process sp
        ON fpi.process_state_sk_id = sp.sk_id
    WHERE sp.state_name = 'DISCHARGE'
    GROUP BY batch_id
), total_duration AS (
    SELECT
        batch_id,
        min(time_sk_id) AS start_time_sk_id,
        min(event_time) AS start_time,
        max(event_time) AS end_time,
        max(elapsed_second) - min(elapsed_second) + 1 AS total_batch_second
    FROM {{ ref('fact_process_indicator') }}
    GROUP BY batch_id
)
SELECT
    cityHash64(td.batch_id) AS sk_id,
    td.batch_id AS batch_id,
    dt.production_date AS production_date,
    formatDateTime(td.start_time, '%Y%m') AS period,
    i.idle_duration_second AS idle_duration_second,
    f.fill_duration_second AS fill_duration_second,
    hu.heatup_duration_second AS heatup_duration_second,
    h.hold_duration_second AS hold_duration_second,
    c.cool_duration_second AS cool_duration_second,
    d.discharge_duration_second AS discharge_duration_second,
    td.total_batch_second AS total_batch_second,
    h.hold_duration_second / td.total_batch_second * 100 AS hold_share_pct,
    td.start_time AS start_time,
    td.end_time AS end_time,
    -- next batch of the same date; NULL for the last one
    dateDiff(
        'second',
        td.end_time,
        leadInFrame(toNullable(td.start_time)) OVER (
            PARTITION BY td.start_time_sk_id ORDER BY td.start_time
            ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING
        )
    ) AS idle_gap_second,
    now64() AS job_insertdate,
    now64() AS job_updatedate
FROM total_duration td
LEFT JOIN dtime dt ON dt.sk_id = td.start_time_sk_id
LEFT JOIN idle_state i ON i.batch_id = td.batch_id
LEFT JOIN fill_state f ON f.batch_id = td.batch_id
LEFT JOIN heat_up_state hu ON hu.batch_id = td.batch_id
LEFT JOIN hold_state h ON h.batch_id = td.batch_id
LEFT JOIN cool_down_state c ON c.batch_id = td.batch_id
LEFT JOIN discharge_state d ON d.batch_id = td.batch_id
