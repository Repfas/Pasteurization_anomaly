import pandas as pd
from sklearn.ensemble import IsolationForest

from framework.connection import get_client
from framework.etl import run_etl
from framework.loaders import delete_insert

TABLE = "l2_measurement.fact_anomaly_result"
MODEL_NAME = "isolation_forest"

# 1 row = 1 batch scored on 1 run date
TABLE_DDL = f"""
create table if not exists {TABLE} (
    sk_id          UInt64,
    batch_id       Int64,
    time_sk_id     UInt32,
    anomaly_score  Float64,
    is_anomaly     UInt8,
    model_name     String,
    job_insertdate DateTime64(3),
    job_updatedate DateTime64(3)
)
engine = MergeTree
order by tuple()
"""

QUALITY_SQL = """
select
    fpqi.batch_id as batch_id,
    avg(fpqi.pH)           as ph_mean_hold,
    min(fpqi.pH)           as ph_min_hold,
    max(fpqi.pH)           as ph_max_hold,
    avg(fpqi.conductivity) as conductivity_mean_hold,
    max(fpqi.conductivity) as conductivity_max_hold,
    avg(fpqi.viscosity)    as viscosity_mean_hold,
    avg(fpqi.turbidity)    as turbidity_mean_hold
from l2_measurement.fact_product_quality_indicator fpqi
left join l2_master.dim_process_state dps
    on fpqi.process_state_sk_id = dps.sk_id
where dps.state_name = 'HOLD'
group by fpqi.batch_id
"""

SAFETY_SQL = """
with sensor as (
    select
        fpsi.batch_id,
        fpsi.event_time,
        dps.state_name,
        fpsi.temperature,
        fpsi.inlet_flow_rate,
        fpsi.outlet_flow_rate,
        fpsi.pressure,
        fpsi.rate_temperature_change
    from l2_measurement.fact_process_safety_indicator fpsi
    left join l2_master.dim_process_state dps
        on dps.sk_id = fpsi.process_state_sk_id
),

all_stage as (
    select batch_id, max(pressure) as pressure_max
    from sensor
    group by batch_id
),

hold as (
    select
        batch_id,
        min(temperature)  as hold_temp_min_c,
        avg(temperature)  as hold_temp_mean_c,
        count(event_time) as hold_duration_second
    from sensor
    where state_name = 'HOLD'
    group by batch_id
),

fill as (
    select batch_id, avg(inlet_flow_rate) as flow_in_mean
    from sensor
    where state_name = 'FILL'
    group by batch_id
),

heatup as (
    select batch_id, avg(rate_temperature_change) as heatup_rate
    from sensor
    where state_name = 'HEATUP'
    group by batch_id
),

discharge as (
    select
        batch_id,
        max(temperature)                as discharge_temp_max,
        argMax(temperature, event_time) as discharge_temp_end,
        avg(outlet_flow_rate)           as flow_out_mean
    from sensor
    where state_name = 'DISCHARGE'
    group by batch_id
)

select
    a.batch_id as batch_id,
    h.hold_temp_min_c,
    h.hold_temp_mean_c,
    h.hold_duration_second,
    d.discharge_temp_max,
    d.discharge_temp_end,
    hu.heatup_rate,
    a.pressure_max,
    f.flow_in_mean,
    d.flow_out_mean
from all_stage a
left join hold h on h.batch_id = a.batch_id
left join fill f on f.batch_id = a.batch_id
left join heatup hu on hu.batch_id = a.batch_id
left join discharge d on d.batch_id = a.batch_id
ORDER BY a.batch_id
"""


def extract():
    """One row per batch: safety and quality features side by side."""
    client = get_client()
    safety = client.query_df(SAFETY_SQL)
    quality = client.query_df(QUALITY_SQL)
    return safety.merge(quality, on="batch_id", how="left")

def transform(data):
    """Train Isolation Forest on all batches and score them. No labels are used."""
    inputs = data.drop(columns=["batch_id"])
    model = IsolationForest(n_estimators=400, contamination=0.05, random_state=42)
    model.fit(inputs)

    run_date = pd.Timestamp.now()
    now = pd.Timestamp.now(tz="UTC").floor("s")

    hasil = data[["batch_id"]].copy()
    hasil.insert(0, "sk_id", surrogate_keys(data["batch_id"].tolist(), run_date))
    hasil["time_sk_id"] = int(run_date.strftime("%Y%m%d"))
    hasil["anomaly_score"] = -model.score_samples(inputs)  # higher = more unusual
    hasil["is_anomaly"] = (model.predict(inputs) == -1).astype(int)
    hasil["model_name"] = MODEL_NAME
    hasil["job_insertdate"] = now
    hasil["job_updatedate"] = now
    return hasil


def surrogate_keys(batch_ids, run_date):
    """cityHash64(batch_id, model_name, run_date), computed by ClickHouse."""
    result = get_client().query(
        "select arrayMap(b -> cityHash64(toInt64(b), %(model)s, %(run)s), %(batches)s)",
        parameters={
            "model": MODEL_NAME,
            "run": run_date.strftime("%Y-%m-%d"),
            "batches": batch_ids,
        },
    )
    return pd.array(result.result_rows[0][0], dtype="uint64")


def load(hasil):
    """Load the scored result to database."""
    client = get_client()
    client.command("create database if not exists l2_measurement")
    client.command(TABLE_DDL)
    # keeps the history of earlier days, replaces a second run on the same day
    delete_insert(client, TABLE, hasil, "time_sk_id")


def main():
    run_etl("fact_anomaly_result", extract, transform, load)


if __name__ == "__main__":
    main()