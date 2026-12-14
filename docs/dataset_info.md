# Dataset Information

## Overview
- **Title:** PM_HACCP_PASTEURIZATION
- **Author:** Azin Moradbeikie
- **Source:** https://zenodo.org/records/17412725
- **DOI:** 10.5281/zenodo.17412725
- **Related paper:** Process Mining of Sensor Data for Predictive Process Monitoring: A HACCP-Guided Pasteurization Study Case (https://www.mdpi.com/2079-8954/13/11/935)
- **License:** CC BY 4.0 (attribution required)
- **Type:** Synthetic (simulated) HTST milk pasteurization sensor data
- **Files:**
  - `synthetic_pasteurization_with_cip_signals1000_big_part1.csv`
  - `synthetic_pasteurization_with_cip_signals1000_big_part2.csv`

## Columns
Meanings are read from the column names and the paper. The dataset page has no data dictionary, so units are not confirmed.

- `timestamp`: running time in seconds (not a calendar date)
- `batch_id`: production batch number
- `state`: process stage (for example Idle, Hold, Cool)
- `T`: temperature (°C)
- `pH`: acidity
- `Kappa`: conductivity (mS/cm)
- `Mu`: viscosity (unit unclear)
- `Tau`: turbidity (NTU)
- `Q_in`: inlet flow rate (L/min)
- `Q_out`: outlet flow rate (L/min)
- `P`: pressure (bar)
- `anomaly`: anomaly flag
- `anomaly_type`: anomaly category
- `note_short_hold`: probably a short holding time flag
- `dTdt`: rate of temperature change
- `ccp_hold_time_ok`: CCP check for holding time (1 = OK)
- `ccp_hold_temp_ok`: CCP check for holding temperature (1 = OK)
- `note_sanit_short`: probably a short sanitation note

## Findings from checking the files
- `part1` has about 1.57 million rows, batches 1 to 500. `part2` continues from batch 500.
- `anomaly` is 0 in every row of both files, and `anomaly_type` was empty in the rows checked.
- `ccp_hold_temp_ok` is never 0 in either file.
- Some Hold readings are slightly below 72 °C (for example 71.87 °C) and still flagged OK.
- Batch 1 runs Idle to Discharge in seconds 0 to 3133 (about 52 minutes). Batch 2 starts at second 5947.
- Batch 1 Hold lasts 895 seconds (about 15 minutes), far longer than the usual HTST 15 seconds, and flow is 0 in the Hold rows checked. It behaves like a batch process.
- `ccp_hold_time_ok` is 0 in the batch 1 rows checked although its Hold is long enough. Do not rely on this flag; calculate holding time from the data.

## Project use: pasteurization anomaly detection
- Learn the normal pattern from the original data.
- Inject labeled anomalies into a copy of some batches (temperature drop, short holding time, frozen sensor, flow spike).
- Measure detection with precision, recall, and false alarms.
- Calculate per batch: CCP compliance, time outside limits, and stage duration.

Injected anomalies are artificial and must be described as such in the README.
