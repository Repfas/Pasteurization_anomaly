{{
    config(
        materialized='table',
        tags=['fact_process_safety_indicator']
    )
}}

SELECT
    cityHash64(s.batch_id, toDateTime(s.event_time)) AS sk_id,
    s.batch_id AS batch_id,
    toYYYYMMDD(toDateTime(s.event_time)) AS time_sk_id,
    toDateTime(s.event_time) AS event_time,
    formatDateTime(toDateTime(s.event_time), '%Y%m') AS period,
    cityHash64(upper(s.state)) AS process_state_sk_id,
    s.T AS temperature,
    s.Q_in AS inlet_flow_rate,
    s.Q_out AS outlet_flow_rate,
    s.P AS pressure,
    s.dTdt AS rate_temperature_change,
    toUInt8(ifNull(
        upper(s.state) = 'HOLD' AND s.T < dsp.min_value,
        0
    )) AS is_below_temperature_limit,
    toUInt8(ifNull(
        upper(s.state) = 'DISCHARGE' AND s.T > dsp.max_value,
        0
    )) AS is_above_cooling_limit,
    toUInt8(count() OVER w = 10 AND max(s.T) OVER w = min(s.T) OVER w) AS is_temperature_frozen,
    now64() AS job_insertdate,
    now64() AS job_updatedate
FROM {{ source('l1_raw', 'raw_pasteurization_process_sensor') }} s
LEFT JOIN {{ ref('dim_standardization_process') }} dsp
    ON dsp.sk_id = cityHash64('TEMPERATURE', upper(s.state))
WINDOW w AS (
    PARTITION BY s.batch_id ORDER BY toDateTime(s.event_time)
    ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
)
