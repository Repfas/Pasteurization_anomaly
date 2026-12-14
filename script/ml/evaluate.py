import os 
import pandas as pd 
from ml.anomaly_scoring import extract, transform

hasil = transform(extract())  # score only, nothing is saved

os_kunci_jawaban = os.environ["EVALUATION_DIR"] + "/anomaly_labels.csv"
kunci_jawaban = pd.read_csv(os_kunci_jawaban)

tebakan = hasil["is_anomaly"] == 1 
asli = hasil["batch_id"].isin(kunci_jawaban["batch_id"])    # kata kunci jawaban

kunci_jawaban["ketangkep"] = kunci_jawaban["batch_id"].isin(hasil.loc[tebakan, "batch_id"])
print(kunci_jawaban.groupby("anomaly_type")["ketangkep"].agg(["sum", "count"]))

tp = (tebakan & asli).sum()     # ditebak aneh, memang rusak
fp = (tebakan & ~asli).sum()    # ditebak aneh, ternyata normal
fn = (~tebakan & asli).sum()    # rusak tapi lolos

print("TP", tp, "FP", fp, "FN", fn)
print("precision", round(tp / (tp + fp), 2))
print("recall", round(tp / (tp + fn), 2))