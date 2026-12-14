import pandas as pd
from sklearn.ensemble import IsolationForest

from framework.connection import get_client
from framework.loaders import create_table, delete_insert
from ml.features import read_features

TABLE = "l1_raw.raw_anomaly_result"


def score():
    """Train on all batches and score them. No labels are used."""
    data = read_features()
    inputs = data.drop(columns=["batch_id"])
    model = IsolationForest(n_estimators=400, contamination=0.05, random_state=42)
    model.fit(inputs)

    hasil = data[["batch_id"]].copy()
    hasil["anomaly_score"] = -model.score_samples(inputs)  # higher = more unusual
    hasil["is_anomaly"] = (model.predict(inputs) == -1).astype(int)
    hasil["model_name"] = "isolation_forest"
    hasil["run_date"] = pd.Timestamp.now().strftime("%Y-%m-%d")
    hasil["job_insertdate"] = pd.Timestamp.now(tz="UTC").floor("s")
    return hasil


def main():
    hasil = score()
    client = get_client()
    create_table(client, TABLE, hasil)
    # keeps the history of earlier days, replaces a second run on the same day
    delete_insert(client, TABLE, hasil, "run_date")


if __name__ == "__main__":
    main()
