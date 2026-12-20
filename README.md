# Pasteurization Anomaly Detection

Anomaly detection and an AI assistant ("Prof. Moo") for High Temperature Short Time (HTST) milk pasteurization, built end to end: data pipeline, machine learning, LLM chat and web app.

## The problem

HTST pasteurization is a Critical Control Point (CCP): milk must reach at least 72 °C for at least 15 seconds. Checking sensor readings by hand is slow, and unusual patterns across several readings are easy to miss. QA and Production need to know which batches to hold, and why.

## What it does

- **Rules** for hard limits: heating (CCP), cooling, pH and frozen sensors
- **Isolation Forest** models for batches that look unusual
- **Chat assistant** that answers questions in plain language (English or Indonesian) from the batch data
- **Hold workflow** (prototype, LangGraph): a held batch waits for a human decision before it moves on

The idea behind it: **rules and models detect, the AI explains, people decide.**

## Architecture

```mermaid
flowchart LR
    CSV[Sensor CSV] --> L1[l1_raw]
    subgraph Pipeline["Dagster + dbt on ClickHouse"]
        L1 --> L2[l2_master / l2_measurement]
        L2 --> ML[Isolation Forest]
        L2 --> L3[l3_mart: safety, quality, efficiency]
        ML --> L3
    end
    Web[Next.js web] --> API[FastAPI] --> Loop[Tool calling loop]
    Loop <--> Gemini
    Loop -- read-only SQL --> L3
    Loop -- chat log --> LOG[app_log]
```

| Layer | Tools |
|---|---|
| Warehouse | ClickHouse |
| Transformation | dbt (with data contracts) |
| Orchestration | Dagster |
| Machine learning | scikit-learn Isolation Forest |
| AI | Google Gemini, tool calling, no agent framework for the chat |
| Workflow | LangGraph |
| Web | Next.js, FastAPI |
| Run | Docker Compose |

## How the assistant stays safe and accurate

- Gemini only writes SQL. Our code runs it with a **read-only user** that can only read `l3_mart`.
- A **semantic dictionary** (one YAML per data mart) tells the model what each column means and which rules apply.
- Every chat is logged with its SQL, errors, tokens and duration. The assistant cannot read that log.
- A **golden test** of 13 questions checks the SQL the model writes and that it really runs. Last measured score: **12/13**.

## Findings

Cooling failures were first counted as CCP violations. Splitting them showed that out of about 1,100 batches, **20** broke the heating CCP and **25** only failed cooling. The two need different actions: pasteurize again, or cool again.

## Run it

Requirements: Docker Desktop and Python 3.12.

1. Put the data in place (not included in this repository):
   - `data/source/pasteurization_process_sensor.csv`
   - `data/reference/parameter_limit.csv`
2. Copy `script/framework/config.example.py` to `script/framework/config.py` and fill in the values.
3. Create a virtual environment and install the packages:
   ```
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r script/requirements.txt
   ```
4. Start everything:
   ```
   python compose.py up --build
   ```
   The first start runs the whole pipeline and takes a while.

| Address | What |
|---|---|
| http://localhost:3000 | Web app. Accounts: `qa`, `production`, `engineer`, `ppic`, `admin` |
| http://localhost:3001 | Dagster |
| http://localhost:8123/play | ClickHouse |

Golden test:

```
python compose.py exec api python -m ai.eval.run_eval
```

Hold workflow prototype (terminal):

```
python script/ai/flows/safety_flow_demo.py
```

## Project structure

```
script/
  ingestion/      CSV to l1_raw
  dbt/            models and data contracts
  orchestration/  Dagster assets and jobs
  ml/             anomaly scoring
  ai/             chat loop, SQL tool, dictionaries, eval, API, workflow
web/              Next.js app
docker/           files used only inside the containers
docs/             design notes
```

## Limits

- The data is synthetic, and the calendar and anomalies are simulated.
- Quality results are sensor-based warnings, not lab results.
- All web accounts see the same data. Roles are not enforced yet.
- Hold decisions are not stored yet, so there is no losses data.
- Built as a demo, not for production use.

## Dataset

- Source: PM_HACCP_PASTEURIZATION by Azin Moradbeikie, https://zenodo.org/records/17412725 (DOI 10.5281/zenodo.17412725), licensed CC BY 4.0
- Changes made: the data is synthetic to begin with. For this project, a production calendar was assigned to the batches, and artificial anomalies were injected into some batches. These are simulated, not real plant events.
