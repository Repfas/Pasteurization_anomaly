{{
    config(
        materialized='table',
        tags=['process_safety_dmart']
    )
}}
WITH dtime AS (
    SELECT
        sk_id,
        date AS production_date,
        period
    FROM {{ ref('dim_time') }}
), state_process AS (
    SELECT
        sk_id,
        state_name
    FROM {{ ref('dim_process_state') }}
), anomaly_score AS (
    SELECT
        batch_id,
        anomaly_safety_score,
        is_anomaly_safety
    FROM {{ source('l2_measurement', 'fact_anomaly_result') }}
), discharge_limit AS (
    SELECT max_value
    FROM {{ ref('dim_standardization_process') }}
    WHERE parameter = 'TEMPERATURE' AND state_name = 'DISCHARGE'
), sensor AS (
    SELECT
        fps.batch_id AS batch_id,
        fps.time_sk_id AS time_sk_id,
        fps.event_time AS event_time,
        sp.state_name AS state_name,
        fps.temperature AS temperature,
        fps.inlet_flow_rate AS inlet_flow_rate,
        fps.outlet_flow_rate AS outlet_flow_rate,
        fps.pressure AS pressure,
        fps.rate_temperature_change AS rate_temperature_change,
        fps.is_below_temperature_limit AS is_below_temperature_limit,
        fps.is_temperature_frozen AS is_temperature_frozen
    FROM {{ ref('fact_process_safety_indicator') }} fps
    LEFT JOIN state_process sp
        ON fps.process_state_sk_id = sp.sk_id
), all_stage AS (
    SELECT
        batch_id,
        min(time_sk_id) AS batch_time_sk_id,
        max(pressure)   AS pressure_max
    FROM sensor
    GROUP BY batch_id
), hold_state AS (
    SELECT
        batch_id,
        min(temperature)  AS hold_temp_min_c,
        avg(temperature)  AS hold_temp_mean_c,
        count(event_time) AS hold_duration_second
    FROM sensor
    WHERE state_name = 'HOLD'
    GROUP BY batch_id
), fill_state AS (
    SELECT
        batch_id,
        avg(inlet_flow_rate) AS flow_in_mean
    FROM sensor
    WHERE state_name = 'FILL'
    GROUP BY batch_id
), heat_up_state AS (
    SELECT
        batch_id,
        avg(rate_temperature_change) AS heatup_rate
    FROM sensor
    WHERE state_name = 'HEATUP'
    GROUP BY batch_id
), discharge_state AS (
    SELECT
        batch_id,
        max(temperature)      AS discharge_temp_c,
        avg(outlet_flow_rate) AS flow_out_mean
    FROM sensor
    WHERE state_name = 'DISCHARGE'
    GROUP BY batch_id
), run_group AS (
    -- gaps and islands: the group number only moves on a row where the flag is off,
    -- so consecutive flagged rows share one group
    SELECT
        batch_id,
        is_below_temperature_limit,
        is_temperature_frozen,
        countIf(is_below_temperature_limit = 0) OVER w AS below_group,
        countIf(is_temperature_frozen = 0) OVER w AS frozen_group
    FROM sensor
    WINDOW w AS (
        PARTITION BY batch_id ORDER BY event_time
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )
), below_run AS (
    SELECT
        batch_id,
        max(run_second) AS longest_below_limit_second
    FROM (
        SELECT batch_id, below_group, countIf(is_below_temperature_limit = 1) AS run_second
        FROM run_group
        GROUP BY batch_id, below_group
    )
    GROUP BY batch_id
), frozen_run AS (
    SELECT
        batch_id,
        max(run_second) AS longest_frozen_second
    FROM (
        SELECT batch_id, frozen_group, countIf(is_temperature_frozen = 1) AS run_second
        FROM run_group
        GROUP BY batch_id, frozen_group
    )
    GROUP BY batch_id
), quality_frozen AS (
    SELECT
        batch_id,
        sum(is_ph_frozen + is_conductivity_frozen + is_viscosity_frozen) AS quality_frozen_second
    FROM {{ ref('fact_product_quality_indicator') }}
    GROUP BY batch_id
)
SELECT
    cityHash64(s.batch_id) AS sk_id,
    s.batch_id AS batch_id,
    dt.production_date AS production_date,
    dt.period AS period,
    h.hold_temp_min_c AS hold_temp_min_c,
    h.hold_temp_mean_c AS hold_temp_mean_c,
    h.hold_duration_second AS hold_duration_second,
    br.longest_below_limit_second AS longest_below_limit_second,
    d.discharge_temp_c AS discharge_temp_c,
    hu.heatup_rate AS heatup_rate,
    s.pressure_max AS pressure_max,
    f.flow_in_mean AS flow_in_mean,
    d.flow_out_mean AS flow_out_mean,
    fr.longest_frozen_second AS longest_frozen_second,
    a.anomaly_safety_score AS anomaly_score,
    a.is_anomaly_safety AS is_anomaly,
    toUInt8(ifNull(
        br.longest_below_limit_second >= 5
        OR h.hold_duration_second < 15,
        0
    )) AS is_ccp_violation,
    -- cooling is tracked on its own: the heating (CCP) can be fine while cooling falls short
    toUInt8(ifNull(d.discharge_temp_c > dl.max_value, 0)) AS is_cooling_violation,
    toUInt8(fr.longest_frozen_second >= 10 OR qf.quality_frozen_second > 0) AS is_sensor_fault,
    now64() AS job_insertdate,
    now64() AS job_updatedate
FROM all_stage s
CROSS JOIN discharge_limit dl
LEFT JOIN dtime dt ON dt.sk_id = s.batch_time_sk_id
LEFT JOIN hold_state h ON h.batch_id = s.batch_id
LEFT JOIN fill_state f ON f.batch_id = s.batch_id
LEFT JOIN heat_up_state hu ON hu.batch_id = s.batch_id
LEFT JOIN discharge_state d ON d.batch_id = s.batch_id
LEFT JOIN below_run br ON br.batch_id = s.batch_id
LEFT JOIN frozen_run fr ON fr.batch_id = s.batch_id
LEFT JOIN quality_frozen qf ON qf.batch_id = s.batch_id
LEFT JOIN anomaly_score a ON a.batch_id = s.batch_id
