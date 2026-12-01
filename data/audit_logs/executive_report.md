# EKFC Catering Operations — Executive Summary Report (AED)

> **Note:** Figures are generated from a simulated airline catering dataset (`ekfc_catering.duckdb`) for portfolio demonstration.

## 1. Core Operational & Cost KPIs
- **Meal Demand MAPE (ML / Baseline):** 15.59% / 6.04% (Special-Meal ML MAPE: 21.46%)
- **Uplift Accuracy:** 102.47%
- **Meal Consumption Rate:** 78.32%
- **Meal Waste Rate:** 13.35%
- **Total Waste Cost:** AED 462,767.11
- **Cost per Meal:** AED 25.79
- **Meals per Labour Hour:** 26.11 (Overtime Share: 10.94%)
- **On-Time Uplift Loading Rate:** 82.39%

## 2. Top Waste Drivers (AED)
- **Late-Night Low Consumption (Late-Night):** 16,907 discarded meals | AED 362,006.05 waste cost
- **Tray Return Discard (Day):** 2,458 discarded meals | AED 44,633.21 waste cost
- **Cabin Over-Catering (Day):** 601 discarded meals | AED 24,520.80 waste cost

## 3. Recommended Loading-Rule Scenario
- **Selected Scenario:** Aggressive Trim (LHR Biz 1.02, Late-Night 0.94, Short-Econ 0.96)
- **Projected Saved Meals:** 5,289 meals
- **Projected Waste Cost Savings:** AED 118,228.12
- **Average Service Level:** 98.25%