{{
    config(
    materialized='table',
    tags=['dim_time']
    )
}}

with date_range as (
    select
        toDate(min(toDateTime(event_time))) as start_date,
        toDate(max(toDateTime(event_time))) as end_date
    from {{ source('l1_raw', 'raw_pasteurization_process_sensor') }}
),
calendar as (
    select
        arrayJoin(
            arrayMap(
                i -> addDays(start_date, i),
                range(toUInt32(dateDiff('day', start_date, end_date)) + 1)
            )
        ) as date
    from date_range
)
select
    toYYYYMMDD(date) as sk_id,
    date,
    formatDateTime(date, '%Y%m') as period,
    toYear(date) as year,
    toMonth(date) as month,
    dateName('month', date) as month_name,
    dateName('weekday', date) as day_of_week,
    toUInt8(toDayOfWeek(date) in (6, 7)) as is_weekend,
    now64() as job_insertdate,
    now64() as job_updatedate
from calendar
