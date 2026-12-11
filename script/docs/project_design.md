# End-to-End Project Design (Data Engineering + AI App)

## 1. Project overview
- project_name: Anomaly Detection for the High Temperature Short Time (HTST) Milk Pasteurization Process
- domain: Food manufacturing (dairy)
- problem_statement: Milk safety depends on HTST pasteurization, a Critical Control Point (CCP) in HACCP that requires at least 72°C for at least 15 seconds. If the temperature or holding time is not met, pathogens can survive and the milk spoils faster. Excessive heating can also damage quality, for example through protein denaturation and cooked flavor. Checking sensor readings manually is slow, and unusual patterns across several parameters are easy to miss.
- objective: Monitor every batch from start to discharge, flag suspect batches using standard limits (rules) and an anomaly detection model, and help draft deviation reports for review. Three focus areas:
    1. Process safety: CCP compliance (holding temperature and time), cooling temperature, flow, pressure, and sensor faults.
    2. Quality indicators: unusual pH, conductivity, viscosity, or turbidity. These are sensor-based warnings, not lab results.
    3. Process efficiency: stage duration, total batch time, and idle time between batches.
- users: Quality Assurance (QA) department and Production departement
- scope: Batch (historical) monitoring on simulated data; not real-time plant control.
- target_completion: One month

## 2. Datasets and documents

### Data 1
- name: synthetic_pasteurization_with_cip_signals1000_big_part1.csv
- type (table / document): table (CSV)
- source (link): https://zenodo.org/records/17412725
- license: CC BY 4.0 (dataset PM_HACCP_PASTEURIZATION by Azin Moradbeikie)
- notes: Synthetic sensor data, about 1.57 million rows, batches 1 to 500. 18 columns (see dataset_info.md). No anomalies in the original data.

### Data 2
- name: synthetic_pasteurization_with_cip_signals1000_big_part2.csv
- type (table / document): table (CSV)
- source (link): https://zenodo.org/records/17412725
- license: CC BY 4.0 (dataset PM_HACCP_PASTEURIZATION by Azin Moradbeikie)
- notes: Continuation of Data 1, starting at batch 500, same columns. Batch 500 is split across both files, so they must be combined before calculating per batch. No anomalies in the original data.

## 3. Data engineering
- processing_method: Batch processing
- language: Python
- ingestion: Python
- architecture Design: Medallion architecture  
    1. Bronze: l1(ingestion data from source), 
    2. Silver: l2(transformation fact and dim)
    3. Gold: l3 (transformation Dmart)
- transformation: using DBT (ELT)
- source: csv
- database: ClickHouse
- data_modeling: kimball method (Star schema)
- pipeline_orchestration: Dagster
- schedule: daily 
- load_strategy: 
    1. Bronze: truncate insert. the data must be as is as source.  
    2. Silver: dim_table: should be a truncate insert,  fact: delete insert.
    3. Gold: dmart using a delete insert
- standardized table_name:
    - general: lowercase, snake_case, English, singular nouns. ClickHouse databases: l1_raw (Bronze), l2_master (dim) and l2_measurement (fact) (Silver), l3_mart (Gold).
    1. raw (Bronze, l1)
        ~ pattern: raw_<source>_<content>
        ~ example: raw_pasteurization_sensor
    2. dim (Silver, l2)
        ~ pattern: dim_<entity>
        ~ example: dim_batch, dim_stage, dim_parameter_limit, dim_date
    3. fact (Silver, l2)
        ~ pattern: fact_<event>
        ~ example: fact_sensor_reading, fact_batch_stage, fact_verification_limit (rule results), fact_verification_anomaly (model results)
    4. dmart (Gold, l3)
        ~ pattern: <focus>_<objection>_dmart
        ~ example: safety_batch_dmart, quality_batch_dmart, efficiency_batch_dmart
- standardized column_name:
    - surrogate key: <entity>_key (batch_key)
    - source identifier: <entity>_id (batch_id)
    - boolean: is_<condition> (is_anomaly)
    - load time: job_insertdate 

## 4. Fact and dimension tables (draft)
- Bronze layer (l1):
    1. raw_pasteurization_milk
        column:
        a. timestamp
        b. batch_id
        c. state
        d. T
        e. pH
        f. Kappa
        g. Mu
        h. Tau
        i. Q_in
        j. Q_out
        k. P
        l. dTdt
        m. event_time
    2. raw_standardization_parameter
        column:
        a. parameter
        b. state
        c. min_value
        d. max_value
        e. unit
        f. source
    3. raw_anomaly_result
        column:
        a. batch_id
        b. anomaly_score
        c. is_anomaly
        d. model_name
        e. run_date
- Silver layer(l2): 
    1. fact_product_quality_indicator
        ~ grain: 1 row = 1 second of 1 batch
        column:
        a. batch_id
        b. time_key
        c. event_time
        d. process_state_key
        e. pH
        f. Kappa as conductivity
        g. Mu as viscosity
        h. Tau as turbidity
        i. is_ph_out_of_limit
        j. is_ph_frozen
        k. is_conductivity_frozen
        l. is_viscosity_frozen
        formula:
        ~ time_key = toYYYYMMDD(event_time)
        ~ process_state_key = cityHash64(state)
        logic:
        ~ is_ph_out_of_limit = 1 if state = 'Hold' and (pH < min_value or pH > max_value), else 0
        ~ is_ph_frozen = 1 if max(pH) = min(pH) over the last 10 rows (current + 9 before) of the same batch_id ordered by event_time, else 0
        ~ is_conductivity_frozen and is_viscosity_frozen: same logic as is_ph_frozen
        join:
        ~ dim_standardization_process on parameter = 'ph' and state_name = state, to get min_value and max_value
    2. dim_time
        ~ grain: 1 row = 1 calendar date
        column:
        a. time_key
        b. date
        c. year
        d. month
        e. month_name
        f. day_of_week
        g. is_weekend
        formula:
        ~ time_key = toYYYYMMDD(date)
        logic:
        ~ is_weekend = 1 if day_of_week is Saturday or Sunday, else 0
    3. fact_process_safety_indicator
        ~ grain: 1 row = 1 second of 1 batch
        column:
        a. batch_id
        b. time_key
        c. event_time
        d. process_state_key
        e. T as temperature
        f. Q_in as inlet_flow_rate
        g. Q_out as outlet_flow_rate
        h. P as pressure
        i. dTdt as rate_temperature_change
        j. is_below_temperature_limit
        k. is_above_cooling_limit
        l. is_temperature_frozen
        formula:
        ~ time_key = toYYYYMMDD(event_time)
        ~ process_state_key = cityHash64(state)
        logic:
        ~ is_below_temperature_limit = 1 if state = 'Hold' and temperature < min_value, else 0
        ~ is_above_cooling_limit = 1 if state = 'Discharge' and temperature > max_value, else 0
        ~ is_temperature_frozen: same logic as is_ph_frozen, applied to temperature
        join:
        ~ dim_standardization_process on parameter = 'temperature' and state_name = state, to get min_value (Hold, 71.5) and max_value (Discharge, 10)
    4. dim_process_state
        ~ grain: 1 row = 1 process stage
        column:
        a. process_state_key
        b. state_name
        c. stage_order
        formula:
        ~ process_state_key = cityHash64(state_name)
        logic:
        ~ stage_order: Idle = 1, Fill = 2, HeatUp = 3, Hold = 4, Cool = 5, Discharge = 6
    5. dim_standardization_process
        ~ grain: 1 row = 1 limit of 1 parameter in 1 stage
        column:
        a. standardization_key
        b. parameter
        c. state_name
        d. min_value
        e. max_value
        f. unit_key
        g. source
        formula:
        ~ standardization_key = cityHash64(parameter, state_name)
        ~ unit_key = cityHash64(unit)
        join:
        ~ dim_unit on unit_key, so the unit text in raw_standardization_parameter is matched to unit_symbol
    6. fact_process_indicator
        ~ grain: 1 row = 1 second of 1 batch
        column:
        a. batch_id
        b. time_key
        c. event_time
        d. process_state_key
        e. elapsed_second
        f. Q_in as inlet_flow_rate
        formula:
        ~ time_key = toYYYYMMDD(event_time)
        ~ process_state_key = cityHash64(state)
        ~ elapsed_second = timestamp - min(timestamp) over the same batch_id
    7. dim_unit
        ~ grain: 1 row = 1 unit
        column:
        a. unit_key
        b. unit_symbol
        c. unit_name
        formula:
        ~ unit_key = cityHash64(unit_symbol)
    8. fact_anomaly_result
        ~ grain: 1 row = 1 batch scored by 1 model run
        column:
        a. batch_id
        b. time_key
        c. anomaly_score
        d. is_anomaly
        e. model_name
        formula:
        ~ time_key = toYYYYMMDD(run_date)
- gold layer(l3):
    1. product_quality_dmart
        ~ business_process: quality indicator monitoring
        ~ grain: 1 row = 1 batch
        ~ measurement: ph_mean, ph_min, conductivity_mean, conductivity_max, viscosity_mean, turbidity_mean, anomaly_score, is_suspect
        formula (Hold stage only, per batch_id):
        ~ ph_mean = avg(pH)
        ~ ph_min = min(pH)
        ~ conductivity_mean = avg(conductivity)
        ~ conductivity_max = max(conductivity)
        ~ viscosity_mean = avg(viscosity)
        ~ turbidity_mean = avg(turbidity)
        logic:
        ~ is_suspect = 1 if sum(is_ph_out_of_limit) > 0 or is_anomaly = 1, else 0
        join:
        ~ fact_product_quality_indicator to dim_process_state on process_state_key, keep state_name = 'Hold'
        ~ fact_product_quality_indicator to fact_anomaly_result on batch_id (latest run, model_name = 'isolation_forest'), to get anomaly_score and is_anomaly
        ~ fact_product_quality_indicator to dim_time on time_key
    2. efficiency_monitoring_dmart  
        ~ business_process: process efficiency monitoring
        ~ grain: 1 row = 1 batch
        ~ measurement: duration_second per stage (Idle, Fill, HeatUp, Hold, Cool, Discharge), total_batch_second, hold_share_pct, start_time, end_time, idle_gap_second (artificial, from the simulated calendar)
        formula (per batch_id):
        ~ duration_second per stage = count(rows) of that state_name (one column per stage, for example hold_duration_second)
        ~ total_batch_second = max(elapsed_second) - min(elapsed_second) + 1
        ~ hold_share_pct = hold_duration_second / total_batch_second * 100
        ~ start_time = min(event_time)
        ~ end_time = max(event_time)
        ~ idle_gap_second = next_start_time - end_time (in seconds), where next_start_time = start_time of the next batch on the same date ordered by start_time
        logic:
        ~ idle_gap_second is empty for the last batch of each date
        join:
        ~ fact_process_indicator to dim_process_state on process_state_key, to get state_name
        ~ fact_process_indicator to dim_time on time_key
    3. process_safety_dmart
        ~ business_process: process safety monitoring
        ~ grain: 1 row = 1 batch
        ~ measurement: hold_temp_min_c, hold_temp_mean_c, hold_duration_second, longest_below_limit_second, discharge_temp_c, heatup_rate, pressure_max, flow_in_mean, flow_out_mean, longest_frozen_second, is_ccp_violation, is_sensor_fault
        formula (per batch_id):
        ~ hold_temp_min_c = min(temperature) where state_name = 'Hold'
        ~ hold_temp_mean_c = avg(temperature) where state_name = 'Hold'
        ~ hold_duration_second = count(rows) where state_name = 'Hold'
        ~ discharge_temp_c = max(temperature) where state_name = 'Discharge'
        ~ heatup_rate = avg(rate_temperature_change) where state_name = 'HeatUp'
        ~ pressure_max = max(pressure)
        ~ flow_in_mean = avg(inlet_flow_rate) where state_name = 'Fill'
        ~ flow_out_mean = avg(outlet_flow_rate) where state_name = 'Discharge'
        logic:
        ~ longest_below_limit_second = longest run of consecutive rows with is_below_temperature_limit = 1, ordered by event_time (gaps and islands)
        ~ longest_frozen_second = longest run of consecutive rows with is_temperature_frozen = 1, ordered by event_time
        ~ is_ccp_violation = 1 if longest_below_limit_second >= 5 or hold_duration_second < 15 or discharge_temp_c > 10, else 0
        ~ is_sensor_fault = 1 if longest_frozen_second >= 10 or sum of is_ph_frozen, is_conductivity_frozen, is_viscosity_frozen > 0, else 0
        join:
        ~ fact_process_safety_indicator to dim_process_state on process_state_key, to get state_name
        ~ fact_process_safety_indicator to fact_product_quality_indicator on batch_id (for the frozen flags of pH, conductivity, viscosity)
        ~ fact_process_safety_indicator to dim_time on time_key


## 5. AI app
- approach (RAG / tool calling / agent): 
- llm: 
- embedding_model: 
- vector_database: 
- document_extraction: 
- chunking: 
- llm_orchestration: 
- api_backend: 
- ui: 
- evaluation: 

## 6. Supporting components
- environment (WSL / Docker): 
- version_control: 
- api_key_storage: 
- logging_and_monitoring: 
- security_and_access_control: 
- deployment_demo: 
- estimated_cost: 

## 7. Design decisions
- database: 
- data_modeling: 
- ai_approach: 
- others: 

## 8. Architecture
![Data Engineering Architecture](<images/Dagster-Orchestrated Medallion Architecture.png>)

## 9. Timeline

### Week 1
- target: Finish data engineering concept and application
- status: On progress   

### Week 2
- target: 
- status: 

### Week 3
- target: 
- status: 

### Week 4
- target: 
- status: 

## 10. Risks and notes
- 
