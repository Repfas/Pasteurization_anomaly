{{
    config(
        materialized='table',
        tags=['product_quality_dmart']
    )
}}
WITH dtime AS (
    select
        sk_id,
        date AS production_date,
        period
    from {{ ref('dim_time') }}
), state_process AS (
    SELECT
        sk_id,
        state_name
    FROM {{ ref('dim_process_state') }}
), anomaly_score AS (
    SELECT
        batch_id,
        anomaly_quality_score,
        is_anomaly_quality
    FROM {{ source('l2_measurement', 'fact_anomaly_result') }}
), flag_second AS (
    -- all stages; is_ph_out_of_limit is only set during HOLD already
    SELECT
        batch_id,
        min(time_sk_id)             AS batch_time_sk_id,
        sum(is_ph_out_of_limit)     AS ph_out_of_limit_second,
        sum(is_ph_frozen)           AS ph_frozen_second,
        sum(is_conductivity_frozen) AS conductivity_frozen_second,
        sum(is_viscosity_frozen)    AS viscosity_frozen_second
    FROM {{ ref('fact_product_quality_indicator') }}
    GROUP BY batch_id
), another_measurement AS (
    SELECT
        batch_id,
        avg(pH)           AS ph_mean,
        min(pH)           AS ph_min,
        max(pH)           AS ph_max,
        avg(conductivity) AS conductivity_mean,
        max(conductivity) AS conductivity_max,
        avg(viscosity)    AS viscosity_mean,
        avg(turbidity)    AS turbidity_mean
    FROM {{ ref('fact_product_quality_indicator') }} fpq
    LEFT JOIN state_process sp
        ON fpq.process_state_sk_id = sp.sk_id
    WHERE sp.state_name = 'HOLD'
    GROUP BY batch_id
)
SELECT
    cityHash64(fs.batch_id) AS sk_id,
    fs.batch_id AS batch_id,
    dt.production_date AS production_date,
    dt.period AS period,
    am.ph_mean AS ph_mean,
    am.ph_min AS ph_min,
    am.ph_max AS ph_max,
    am.conductivity_mean AS conductivity_mean,
    am.conductivity_max AS conductivity_max,
    am.viscosity_mean AS viscosity_mean,
    am.turbidity_mean AS turbidity_mean,
    fs.ph_out_of_limit_second AS ph_out_of_limit_second,
    fs.ph_frozen_second AS ph_frozen_second,
    fs.conductivity_frozen_second AS conductivity_frozen_second,
    fs.viscosity_frozen_second AS viscosity_frozen_second,
    a.anomaly_quality_score AS anomaly_score,
    a.is_anomaly_quality AS is_anomaly,
    toUInt8(fs.ph_out_of_limit_second > 0 OR a.is_anomaly_quality = 1) AS is_suspect,
    now64() AS job_insertdate,
    now64() AS job_updatedate
FROM flag_second fs
LEFT JOIN dtime dt ON dt.sk_id = fs.batch_time_sk_id
LEFT JOIN another_measurement am ON am.batch_id = fs.batch_id
LEFT JOIN anomaly_score a ON a.batch_id = fs.batch_id
