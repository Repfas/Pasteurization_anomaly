{{
    config(
        materialized='table',
        tags=['fact_product_quality_indicator']
    )
}}

SELECT
    cityHash64(s.batch_id, toDateTime(s.event_time)) AS sk_id,
    s.batch_id AS batch_id,
    toYYYYMMDD(toDateTime(s.event_time)) AS time_sk_id,
    toDateTime(s.event_time) AS event_time,
    formatDateTime(toDateTime(s.event_time), '%Y%m') AS period,
    cityHash64(upper(s.state)) AS process_state_sk_id,
    s.pH AS pH,
    s.Kappa AS conductivity,
    s.Mu AS viscosity,
    s.Tau AS turbidity,
    toUInt8(ifNull(
        upper(s.state) = 'HOLD' AND (s.pH < dsp.min_value OR s.pH > dsp.max_value),
        0
    )) AS is_ph_out_of_limit,
    toUInt8(count() OVER w = 10 AND max(s.pH) OVER w = min(s.pH) OVER w) AS is_ph_frozen,
    toUInt8(count() OVER w = 10 AND max(s.Kappa) OVER w = min(s.Kappa) OVER w) AS is_conductivity_frozen,
    toUInt8(count() OVER w = 10 AND max(s.Mu) OVER w = min(s.Mu) OVER w) AS is_viscosity_frozen,
    now64() AS job_insertdate,
    now64() AS job_updatedate
FROM {{ source('l1_raw', 'raw_pasteurization_process_sensor') }} s
LEFT JOIN {{ ref('dim_standardization_process') }} dsp
    ON dsp.sk_id = cityHash64('PH', upper(s.state))
WINDOW w AS (
    PARTITION BY s.batch_id ORDER BY toDateTime(s.event_time)
    ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
)
