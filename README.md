# Pasteurization Anomaly Detection

Anomaly detection for the High Temperature Short Time (HTST) milk pasteurization process, built as an end-to-end data engineering and AI project.

> Work in progress. See `docs/project_design.md` for the design.

## Overview
- Monitors every batch from start to discharge on three focus areas: process safety, product quality indicators, and process efficiency
- Flags suspect batches with standard limits (rules) and an anomaly detection model
- Quality results are sensor-based indicators, not lab results

## Architecture
Dagster-orchestrated medallion architecture on ClickHouse: raw (l1), silver (l2), gold (l3), with dbt for transformation.

## Dataset
- Source: PM_HACCP_PASTEURIZATION by Azin Moradbeikie, https://zenodo.org/records/17412725 (DOI 10.5281/zenodo.17412725), licensed CC BY 4.0
- Changes made: the data is synthetic to begin with. For this project, a production calendar was assigned to the batches, and artificial anomalies were injected into some batches. The anomalies and the calendar are simulated, not real plant events
- Standard limits: see `reference/parameter_limit.csv` (each row lists its source)

## Setup
To be written.

## Project structure
To be written.
