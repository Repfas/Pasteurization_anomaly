{{
    config(
        materialized='table',
        tags=['dim_unit']
    )
}}

SELECT
    distinct
    cityHash64(UPPER(assumeNotNull(unit))) as sk_id,
    UPPER(assumeNotNull(unit)) as unit_symbol,
    CASE UPPER(assumeNotNull(unit))
        WHEN 'C' THEN 'Celsius'
        WHEN 'SECOND' THEN 'Second'
        ELSE NULL
    END as unit_name,
    now64() as job_insertdate,
    now64() as job_updatedate
FROM {{ source('l1_raw', 'raw_standardization_parameter') }}
WHERE unit IS NOT NULL AND unit != ''
