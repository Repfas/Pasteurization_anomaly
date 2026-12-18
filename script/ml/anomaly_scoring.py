import pandas as pd
from sklearn.ensemble import IsolationForest

from framework.connection import get_client
from framework.etl import run_etl
from framework.loaders import truncate_insert

TABLE = "l2_measurement.fact_anomaly_result"
MODEL_NAME = "isolation_forest"

# 1 row = 1 batch scored on 1 run date
TABLE_DDL = f"""
create table if not exists {TABLE} (
    sk_id                 UInt64,
    batch_id              Int64,
    time_sk_id            UInt32,
    period                String,
    anomaly_safety_score  Float64,
    is_anomaly_safety     UInt8,
    anomaly_quality_score Float64,
    is_anomaly_quality    UInt8,
    model_name            String,
    job_insertdate        DateTime64(3),
    job_updatedate        DateTime64(3)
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
order by fpqi.batch_id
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
    select
        batch_id,
        formatDateTime(min(event_time), '%Y%m') as period,
        max(pressure) as pressure_max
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
    a.period as period,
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
    """One row per batch, safety and quality features kept apart."""
    client = get_client()
    return {
        "safety": client.query_df(SAFETY_SQL),
        "quality": client.query_df(QUALITY_SQL),
    }


def transform(features):
    """Train one Isolation Forest per feature set and score every batch. No labels are used."""
    batch_ids = features["safety"]["batch_id"]
    run_date = pd.Timestamp.now()
    now = pd.Timestamp.now(tz="UTC").floor("ms")  # same precision as now64()

    # sk_id = cityHash64(batch_id, model_name, run_date), computed by ClickHouse
    keys = get_client().query(
        "select arrayMap(b -> cityHash64(toInt64(b), %(model)s, %(run)s), %(batches)s)",
        parameters={
            "model": MODEL_NAME,
            "run": run_date.strftime("%Y-%m-%d"),
            "batches": batch_ids.tolist(),
        },
    )

    hasil = pd.DataFrame({"batch_id": batch_ids})
    hasil.insert(0, "sk_id", pd.array(keys.result_rows[0][0], dtype="uint64"))
    hasil["time_sk_id"] = int(run_date.strftime("%Y%m%d"))
    hasil["period"] = features["safety"]["period"]  # month the batch was produced

    # same steps twice: safety, then quality
    for name, data in features.items():
        inputs = data.drop(columns=["batch_id", "period"], errors="ignore")
        model = IsolationForest(n_estimators=400, contamination=0.05, random_state=42)
        model.fit(inputs)

        score = pd.DataFrame({"batch_id": data["batch_id"]})
        score[f"anomaly_{name}_score"] = -model.score_samples(inputs)  # higher = more unusual
        score[f"is_anomaly_{name}"] = (model.predict(inputs) == -1).astype(int)
        hasil = hasil.merge(score, on="batch_id", how="left")

    hasil = hasil.fillna(0)
    hasil["model_name"] = MODEL_NAME
    hasil["job_insertdate"] = now
    hasil["job_updatedate"] = now
    return hasil


def load(hasil):
    """Load the scored result to database."""
    client = get_client()
    client.command("create database if not exists l2_measurement")
    client.command(TABLE_DDL)
    # every run rescores all batches, so the table keeps the latest run only
    truncate_insert(client, TABLE, hasil)


def main():
    run_etl("fact_anomaly_result", extract, transform, load)


if __name__ == "__main__":
    main()