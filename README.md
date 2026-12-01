# Airline Catering Performance and Cost Analytics Platform with DuckDB

> **Data Disclaimer:** All datasets, flight schedules, meal counts, and financial figures (`AED`) in this repository are 100% synthetic and simulated for analytical engineering and portfolio demonstration. No confidential Emirates Flight Catering (EKFC) or airline proprietary data is used.

---

## Description

A Python and DuckDB-based analytical data platform that consolidates multi-source airline catering operations into a governed star schema. Designed around EKFC-style hub catering workflows, the platform tracks the full meal lifecycle (Forecast → Order → Production → Uplift/Load → Consumption/Return → Waste) in AED, enforces automated data-quality and reconciliation gates, exposes reusable SQL analytical views, and evaluates meal-loading rule scenarios.

---

## Problem

Hub airline catering operations balance tight operational and financial trade-offs on every departure:

* **Service Quality vs. Over-Catering:** Loading too few meals causes galley shortages and passenger dissatisfaction; over-catering increases food waste, kitchen labour overtime, ramp logistics load, and disposal cost.
* **Schedule & Demand Volatility:** Aircraft swaps, load-factor shifts, short turnaround windows, and late special-meal (`SPML`) changes disrupt static loading rules.
* **Fragmented Operational Systems:** Flight schedules, passenger manifests, meal orders, high-loader uplift logs, cabin returns, kitchen labour shifts, supplier POs, and finance records sit across disconnected feeds with duplicate keys, missing counts, orphaned IDs, and mixed currencies.

Management needs a single, reconciled analytical layer to answer where food and `AED` costs are leaking, which routes or flight bands drive waste, and how loading rules can be tuned without sacrificing service levels.

---

## Solution

### 1. Governed Star Schema (`ekfc_catering.duckdb`)
* **11 Dimension Tables:** `dim_date`, `dim_airline`, `dim_airport`, `dim_route`, `dim_aircraft`, `dim_cabin_class`, `dim_meal_type`, `dim_menu_item`, `dim_supplier`, `dim_cost_centre`, `dim_flight`.
* **8 Fact Tables:** `fact_flight`, `fact_meal_order`, `fact_meal_uplift`, `fact_meal_consumption`, `fact_labour`, `fact_cost`, `fact_waste`, `fact_supplier`.

### 2. Automated Data-Quality & Reconciliation Layer
* **Rule-Based Auditing (`src/validator.py`):** Detects duplicate primary keys, missing passenger counts, negative meal quantities, orphaned `flight_id` references, non-`AED` currency codes (`USD`/`EUR`), and post-cutoff uplift arrivals, writing structured logs to `data/audit_logs/`.
* **Meal Lifecycle Reconciliation (`src/reconciler.py` & `02_meal_and_flight_reconciliation.sql`):** Deduplicates keys, imputes missing passenger counts from aircraft capacity, normalizes currencies to `AED`, and enforces meal mass balance (`loaded_meals = consumed_meals + returned_meals + discarded_meals`).

### 3. Reusable DuckDB Analytical Views (`03_analytical_views.sql`)
* `vw_demand_and_uplift_performance` — Forecast error (`MAPE`, `Bias`), uplift accuracy, and over-catering %.
* `vw_consumption_and_waste_analysis` — Consumption, return, recovery, and discard rates plus waste cost (`AED`).
* `vw_catering_cost_and_variance` — Standard vs. actual catering cost (`AED`), cost per meal, and cost per passenger.
* `vw_special_meal_performance` — `SPML` fulfilment rate, last-minute change lead times, and dietary cost impact.
* `vw_labour_productivity` — Shift-level meals per labour hour, overtime share %, and labour cost per meal (`AED`).
* `vw_flight_turnaround_risk` — Turnaround window, departure delay, and off-cutoff uplift risk tiers.
* `vw_supplier_and_ingredient_performance` — Supplier spend (`AED`), on-time delivery %, and ingredient rejection rates.
* `vw_executive_kpis` — Facility-wide KPI rollup aligned with `config/kpi_definitions.json`.

### 4. Key Simulated Findings & Scenario Impact
* **Waste Concentration:** Late-night flights account for the largest share of discarded meals (**AED 362,006.05** across **16,907** meals) due to lower cabin consumption and tighter turnaround windows.
* **Loading-Rule Optimization:** Simulating targeted loading-factor adjustments across long-haul Business class, late-night departures, and short-haul Economy projects **5,289** saved meals and **AED 118,228.12** in waste cost reduction while maintaining a **98.25%** average service level.

---

## Tech Stack

| Layer | Tools & Libraries |
| :--- | :--- |
| **Analytical Database & SQL** | DuckDB (`ekfc_catering.duckdb`), Star Schema DDL, SQL Reconciliation & Analytical Views |
| **Data Engineering & Validation** | Python 3, Pandas, NumPy, Rule-Based Data Quality & Reconciliation Pipeline (`src/validator.py`, `src/reconciler.py`) |
| **Forecasting & Scenario Modelling** | Scikit-learn (`HistGradientBoostingRegressor`), Time-Ordered Evaluation (`MAPE`, `Bias`), Loading-Rule Simulator (`src/forecaster.py`) |
| **Notebooks & Visualization** | Jupyter Notebook (`01`–`05`), Plotly Express |
| **Governance & Version Control** | JSON KPI Contract (`config/kpi_definitions.json`), Audit Logs (`data/audit_logs/`), Git / GitHub |

---

## Project Structure

```text
ekfc-catering-analytics/
├── config/
│   └── kpi_definitions.json
├── data/
│   ├── raw/
│   ├── processed/
│   └── audit_logs/
├── sql/
│   ├── schema/
│   │   └── 01_star_schema.sql
│   ├── reconciliation/
│   │   └── 02_meal_and_flight_reconciliation.sql
│   └── views/
│       └── 03_analytical_views.sql
├── src/
│   ├── generator.py
│   ├── validator.py
│   ├── reconciler.py
│   ├── analytics.py
│   └── forecaster.py
├── notebooks/
│   ├── 01_data_generation_and_profiling.ipynb
│   ├── 02_data_quality_and_reconciliation.ipynb
│   ├── 03_sql_kpis_and_route_airline_analysis.ipynb
│   ├── 04_meal_demand_forecasting.ipynb
│   └── 05_loading_rule_scenarios_and_report.ipynb
├── requirements.txt
└── README.md 
```
---

## Developed by Aklilu Abera | Supply Chain & Operations Data Analyst