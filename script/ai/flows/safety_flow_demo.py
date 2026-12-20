"""Learning version of the safety branch: real batches, report written by Gemini.

Run from the project root: python script/ai/flows/safety_flow_demo.py
"""
import json
import logging
from typing import TypedDict

from google import genai
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from ai.chat import MODEL
from framework.connection import get_client

# measurements sent to Gemini, each next to its typical (median) value
MEASUREMENTS = [
    "hold_temp_min_c", "hold_temp_mean_c", "hold_duration_second", "longest_below_limit_second",
    "discharge_temp_c", "heatup_rate", "pressure_max", "flow_in_mean", "flow_out_mean",
    "longest_frozen_second",
]

# names an operator understands, sent to Gemini instead of column names
LABELS = {
    "hold_temp_min_c": "suhu hold terendah (C)",
    "hold_temp_mean_c": "suhu hold rata-rata (C)",
    "hold_duration_second": "lama hold (detik)",
    "longest_below_limit_second": "lama suhu di bawah batas (detik)",
    "discharge_temp_c": "suhu keluar/discharge (C)",
    "heatup_rate": "laju pemanasan",
    "pressure_max": "tekanan tertinggi",
    "flow_in_mean": "aliran masuk",
    "flow_out_mean": "aliran keluar",
    "longest_frozen_second": "lama sensor suhu macet (detik)",
}

REPORT_INSTRUCTION = """Kamu menulis laporan singkat batch pasteurisasi HTST yang ditahan, untuk tim Produksi dan Engineer.
Tulis dalam bahasa Indonesia sehari-hari, tanpa istilah data atau machine learning dan tanpa nama kolom.
Pakai hanya fakta dari input. Jangan mengarang angka, satuan, atau penyebab.
Batas resmi: suhu hold minimal 71,5 C, hold minimal 15 detik, suhu discharge maksimal 10 C.
Format, maksimal 8 baris:
1. Apa yang terjadi (satu kalimat).
2. Semua angka di nilai_yang_menonjol: "nilai batch ini (biasanya nilai tipikal)". Jangan menambah angka lain.
   Kalau daftarnya kosong, tulis bahwa tidak ada satu angka yang menonjol, yang tidak biasa adalah kombinasinya.
3. Yang perlu dicek (saran pengecekan, bukan kesimpulan penyebab).
Jangan memutuskan nasib batch, itu tugas manusia."""


# keep one client alive: a temporary one is closed before the request is sent
client = genai.Client()


# STATE: the folder that travels from step to step
class State(TypedDict, total=False):
    batch: dict
    report: str
    decision: str  # what the human answered
    result: str


# FACTS: plain code, no AI
def heating_failed(batch: dict) -> bool:
    return batch["longest_below_limit_second"] >= 5 or batch["hold_duration_second"] < 15


def cooling_failed(batch: dict) -> bool:
    return batch["discharge_temp_c"] > 10


# only values worth reading: broke a limit, or outside what 90% of batches show
def notable_values(batch: dict) -> dict:
    notable = {}
    for name in MEASUREMENTS:
        value, usual = round(batch[name], 2), batch["usual"][name]
        # a tiny difference (1.502 vs 1.5) is noise, even when the usual range is very narrow
        clearly_different = abs(value - usual["median"]) > 0.01 * abs(usual["median"])
        broke = (name == "discharge_temp_c" and cooling_failed(batch)) or (
            name in ("hold_temp_min_c", "longest_below_limit_second", "hold_duration_second")
            and heating_failed(batch)
        )
        if broke or (clearly_different and (value < usual["low"] or value > usual["high"])):
            notable[LABELS[name]] = {"batch_ini": value, "biasanya": usual["median"]}
    return notable


# NODES: one function per step; each returns only what it adds to the state
def write_report(state: State):
    batch = state["batch"]
    # plain code finds the reasons (the facts); Gemini only words them
    reasons = []
    if batch["longest_below_limit_second"] >= 5:
        reasons.append(f"suhu hold di bawah 71,5 C selama {batch['longest_below_limit_second']} detik")
    if batch["hold_duration_second"] < 15:
        reasons.append(f"durasi hold hanya {batch['hold_duration_second']} detik")
    if batch["discharge_temp_c"] > 10:
        reasons.append(f"suhu discharge {batch['discharge_temp_c']:.1f} C (batas 10 C)")
    if batch["is_sensor_fault"]:
        reasons.append("ada sensor yang macet")
    if batch["is_anomaly"]:
        reasons.append("polanya tidak biasa dibanding batch lain")
    plain = f"Batch {batch['batch_id']} ditahan: " + "; ".join(reasons) + "."

    facts = {
        "batch_id": batch["batch_id"],
        "alasan_ditahan": reasons,
        "nilai_yang_menonjol": notable_values(batch),
    }
    try:
        answer = client.interactions.create(
            model=MODEL,
            input=json.dumps(facts, default=str),
            system_instruction=REPORT_INSTRUCTION,
        )
        # the facts from code stay on top, so a wording mistake is easy to spot
        return {"report": f"{plain}\n\n{answer.output_text}"}
    except Exception:
        logging.exception("Gemini report failed, using the plain one")
        return {"report": plain}


# what a human may decide: a broken limit can never be declared safe
def options_for(batch: dict) -> list[str]:
    if heating_failed(batch):
        return ["reprocess", "buang"]  # pasteurize again, or discard
    if cooling_failed(batch):
        return ["dinginkan", "buang"]  # heated enough, only cooling fell short
    return ["aman", "tidak"]  # frozen sensor or unusual pattern: a human checks


def human_check(state: State):
    # the graph STOPS here until someone sends an answer
    options = options_for(state["batch"])
    decision = interrupt({"report": state["report"], "options": options})
    if decision not in options:  # guard here too, a web page may call this later
        raise ValueError(f"decision must be one of {options}, got {decision!r}")
    return {"decision": decision}


def release(state: State):
    return {"result": "lanjut ke cek quality"}


def reprocess(state: State):
    return {"result": "dipasteurisasi ulang, lalu dicek lagi"}


def recool(state: State):
    return {"result": "didinginkan ulang, lalu dicek lagi"}


def losses(state: State):
    return {"result": "dicatat sebagai losses"}


# BRANCHES: plain code decides, not the AI
def check_safety(state: State):
    batch = state["batch"]
    unsafe = any(batch[flag] for flag in ("is_ccp_violation", "is_cooling_violation", "is_anomaly", "is_sensor_fault"))
    return "write_report" if unsafe else "release"


NEXT_STEP = {
    "aman": "release",
    "reprocess": "reprocess",
    "dinginkan": "recool",
    "tidak": "losses",
    "buang": "losses",
}


def after_human(state: State):
    return NEXT_STEP[state["decision"]]


# GRAPH: connect the steps
builder = StateGraph(State)
for node in (write_report, human_check, release, reprocess, recool, losses):
    builder.add_node(node.__name__, node)
builder.add_conditional_edges(START, check_safety, ["write_report", "release"])
builder.add_edge("write_report", "human_check")
builder.add_conditional_edges("human_check", after_human, ["release", "reprocess", "recool", "losses"])
builder.add_edge("release", END)
builder.add_edge("reprocess", END)
builder.add_edge("recool", END)
builder.add_edge("losses", END)

# the checkpointer remembers where each batch stopped
graph = builder.compile(checkpointer=InMemorySaver())


# one safe batch, one heating violation, one cooling-only violation, one only unusual
def load_batches():
    columns = ", ".join(["batch_id", *MEASUREMENTS, "is_ccp_violation", "is_cooling_violation", "is_anomaly", "is_sensor_fault"])
    conditions = [
        "is_ccp_violation = 0 AND is_cooling_violation = 0 AND is_anomaly = 0 AND is_sensor_fault = 0",
        "is_ccp_violation = 1",
        "is_ccp_violation = 0 AND is_cooling_violation = 1",
        "is_ccp_violation = 0 AND is_cooling_violation = 0 AND is_anomaly = 1",
    ]
    db = get_client(readonly=True)

    # per measurement: median, and the range that holds 90% of the batches
    stats = ", ".join(
        f"round(quantileExact({q})({name}), 2) AS {name}__{label}"
        for name in MEASUREMENTS
        for label, q in (("low", 0.05), ("median", 0.5), ("high", 0.95))
    )
    row = next(db.query(f"SELECT {stats} FROM l3_mart.process_safety_dmart").named_results())
    usual = {name: {k: row[f"{name}__{k}"] for k in ("low", "median", "high")} for name in MEASUREMENTS}

    batches = []
    for condition in conditions:
        query = f"SELECT {columns} FROM l3_mart.process_safety_dmart WHERE {condition} ORDER BY batch_id LIMIT 1"
        batches += [{**found, "usual": usual} for found in db.query(query).named_results()]
    return batches


if __name__ == "__main__":
    for batch in load_batches():
        config = {"configurable": {"thread_id": str(batch["batch_id"])}}  # one memory per batch
        state = graph.invoke({"batch": batch}, config)

        if "__interrupt__" in state:  # the graph is waiting for a human
            request = state["__interrupt__"][0].value
            print(request["report"])
            answer = ""
            while answer not in request["options"]:  # ask again on a typo
                choices = "/".join(request["options"])
                answer = input(f"Keputusan Produksi/Engineer ({choices}): ").strip().lower()
            state = graph.invoke(Command(resume=answer), config)  # continue where it stopped

        print(f"Batch {batch['batch_id']}: {state['result']}\n")
