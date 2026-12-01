-- ============================================================================
-- EKFC Catering Performance and Cost Analytics Platform
-- DuckDB SQL Analytical Views Layer (Currency: AED)
-- ============================================================================

-- 1. Meal Demand Forecasting & Uplift Accuracy
CREATE OR REPLACE VIEW vw_demand_and_uplift_performance AS
WITH order_agg AS (
    SELECT
        mo.flight_id,
        mo.date_id,
        mo.airline_id,
        mo.route_id,
        mo.cabin_id,
        mo.meal_type_id,
        mo.menu_item_id,
        mo.special_meal_flag,
        SUM(mo.forecast_meals) AS forecast_meals,
        SUM(mo.ordered_meals) AS ordered_meals,
        SUM(mo.fulfilled_meals) AS fulfilled_meals,
        AVG(mo.last_min_change_m) AS avg_last_min_change_m
    FROM fact_meal_order mo
    GROUP BY 1, 2, 3, 4, 5, 6, 7, 8
),
uplift_agg AS (
    SELECT
        mu.flight_id,
        mu.date_id,
        mu.cabin_id,
        mu.meal_type_id,
        SUM(mu.planned_meals) AS planned_meals,
        SUM(mu.loaded_meals) AS loaded_meals,
        COUNT(*) FILTER (WHERE mu.on_time_flag = TRUE) AS on_time_uplift_legs,
        COUNT(*) AS total_uplift_legs
    FROM fact_meal_uplift mu
    GROUP BY 1, 2, 3, 4
)
SELECT
    d.full_date,
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    d.day_name,
    d.peak_travel_flag,
    al.airline_code,
    al.airline_name,
    rt.route_code,
    rt.haul_type,
    rt.flight_band,
    cb.cabin_code,
    cb.cabin_name,
    mt.meal_code,
    mt.meal_name,
    oa.special_meal_flag,
    COALESCE(oa.forecast_meals, 0) AS forecast_meals,
    COALESCE(oa.ordered_meals, 0) AS ordered_meals,
    COALESCE(oa.fulfilled_meals, 0) AS fulfilled_meals,
    COALESCE(ua.planned_meals, COALESCE(oa.fulfilled_meals, 0)) AS planned_meals,
    COALESCE(ua.loaded_meals, 0) AS loaded_meals,
    COALESCE(oa.avg_last_min_change_m, 0) AS avg_last_min_change_m,
    ROUND(
        AVG(
            ABS(COALESCE(oa.ordered_meals, 0) - COALESCE(oa.forecast_meals, 0)) * 100.0
            / NULLIF(COALESCE(oa.ordered_meals, 0), 0)
        ) OVER (PARTITION BY rt.route_code, cb.cabin_code, oa.special_meal_flag),
        2
    ) AS segment_mape_pct,
    ROUND(
        ((COALESCE(oa.forecast_meals, 0) - COALESCE(oa.ordered_meals, 0)) * 100.0)
        / NULLIF(COALESCE(oa.ordered_meals, 0), 0),
        2
    ) AS forecast_bias_pct,
    ROUND(
        (COALESCE(ua.loaded_meals, 0) * 100.0)
        / NULLIF(COALESCE(ua.planned_meals, COALESCE(oa.fulfilled_meals, 0)), 0),
        2
    ) AS uplift_accuracy_pct,
    ROUND(
        GREATEST(COALESCE(ua.loaded_meals, 0) - COALESCE(ua.planned_meals, 0), 0) * 100.0
        / NULLIF(COALESCE(ua.planned_meals, 0), 0),
        2
    ) AS over_catering_pct
FROM order_agg oa
FULL OUTER JOIN uplift_agg ua
    ON oa.flight_id = ua.flight_id
   AND oa.date_id = ua.date_id
   AND oa.cabin_id = ua.cabin_id
   AND oa.meal_type_id = ua.meal_type_id
LEFT JOIN dim_date d ON COALESCE(oa.date_id, ua.date_id) = d.date_id
LEFT JOIN dim_airline al ON oa.airline_id = al.airline_id
LEFT JOIN dim_route rt ON oa.route_id = rt.route_id
LEFT JOIN dim_cabin_class cb ON COALESCE(oa.cabin_id, ua.cabin_id) = cb.cabin_id
LEFT JOIN dim_meal_type mt ON COALESCE(oa.meal_type_id, ua.meal_type_id) = mt.meal_type_id;


-- 2. Meal Consumption, Returns & Waste Diagnostics (AED)
CREATE OR REPLACE VIEW vw_consumption_and_waste_analysis AS
WITH cons_agg AS (
    SELECT
        mc.flight_id,
        mc.date_id,
        mc.cabin_id,
        mc.meal_type_id,
        SUM(mc.loaded_meals) AS loaded_meals,
        SUM(mc.consumed_meals) AS consumed_meals,
        SUM(mc.returned_meals) AS returned_meals,
        SUM(mc.discarded_meals) AS discarded_meals,
        SUM(mc.recovered_meals) AS recovered_meals
    FROM fact_meal_consumption mc
    GROUP BY 1, 2, 3, 4
),
waste_agg AS (
    SELECT
        fw.flight_id,
        fw.date_id,
        fw.route_id,
        fw.cabin_id,
        fw.meal_type_id,
        fw.waste_stage,
        fw.waste_reason,
        SUM(fw.waste_meals) AS waste_meals,
        SUM(fw.waste_weight_kg) AS waste_weight_kg,
        SUM(fw.waste_cost_aed) AS waste_cost_aed
    FROM fact_waste fw
    GROUP BY 1, 2, 3, 4, 5, 6, 7
),
flight_ctx AS (
    SELECT DISTINCT
        flight_id,
        airline_id,
        route_id
    FROM dim_flight
)
SELECT
    d.full_date,
    d.month,
    d.month_name,
    al.airline_code,
    al.airline_name,
    rt.route_id,
    rt.route_code,
    rt.haul_type,
    rt.flight_band,
    cb.cabin_code,
    cb.cabin_name,
    mt.meal_code,
    mt.meal_name,
    COALESCE(wa.waste_stage, 'Cabin Return') AS waste_stage,
    COALESCE(wa.waste_reason, 'None') AS waste_reason,
    COALESCE(ca.loaded_meals, 0) AS loaded_meals,
    COALESCE(ca.consumed_meals, 0) AS consumed_meals,
    COALESCE(ca.returned_meals, 0) AS returned_meals,
    COALESCE(ca.discarded_meals, 0) AS discarded_meals,
    COALESCE(ca.recovered_meals, 0) AS recovered_meals,
    COALESCE(wa.waste_weight_kg, 0.0) AS waste_weight_kg,
    COALESCE(wa.waste_cost_aed, 0.0) AS waste_cost_aed,
    ROUND((COALESCE(ca.consumed_meals, 0) * 100.0) / NULLIF(COALESCE(ca.loaded_meals, 0), 0), 2) AS consumption_rate_pct,
    ROUND((COALESCE(ca.discarded_meals, 0) * 100.0) / NULLIF(COALESCE(ca.loaded_meals, 0), 0), 2) AS meal_waste_rate_pct,
    ROUND((COALESCE(ca.returned_meals, 0) * 100.0) / NULLIF(COALESCE(ca.loaded_meals, 0), 0), 2) AS return_rate_pct,
    ROUND((COALESCE(ca.recovered_meals, 0) * 100.0) / NULLIF(COALESCE(ca.returned_meals, 0), 0), 2) AS recovery_rate_pct
FROM cons_agg ca
LEFT JOIN flight_ctx fc ON ca.flight_id = fc.flight_id
LEFT JOIN waste_agg wa
    ON ca.flight_id = wa.flight_id
   AND ca.date_id = wa.date_id
   AND ca.cabin_id = wa.cabin_id
   AND ca.meal_type_id = wa.meal_type_id
LEFT JOIN dim_date d ON ca.date_id = d.date_id
LEFT JOIN dim_airline al ON fc.airline_id = al.airline_id
LEFT JOIN dim_route rt ON COALESCE(wa.route_id, fc.route_id) = rt.route_id
LEFT JOIN dim_cabin_class cb ON ca.cabin_id = cb.cabin_id
LEFT JOIN dim_meal_type mt ON ca.meal_type_id = mt.meal_type_id;


-- 3. Catering Cost & Variance Analysis (AED)
CREATE OR REPLACE VIEW vw_catering_cost_and_variance AS
WITH uplift_by_flight AS (
    SELECT
        flight_id,
        SUM(loaded_meals) AS flight_loaded_meals
    FROM fact_meal_uplift
    GROUP BY flight_id
),
pax_by_flight AS (
    SELECT
        flight_id,
        SUM(passenger_count) AS flight_pax
    FROM fact_flight
    GROUP BY flight_id
)
SELECT
    d.full_date,
    d.month,
    d.month_name,
    al.airline_code,
    al.airline_name,
    rt.route_code,
    rt.haul_type,
    rt.flight_band,
    cb.cabin_code,
    cb.cabin_name,
    cc.cost_centre_code,
    cc.cost_centre_name,
    fc.cost_category,
    fc.currency,
    COALESCE(uf.flight_loaded_meals, 0) AS flight_loaded_meals,
    COALESCE(pf.flight_pax, 0) AS flight_pax,
    ROUND(SUM(fc.standard_cost_aed), 2) AS standard_cost_aed,
    ROUND(SUM(fc.actual_cost_aed), 2) AS actual_cost_aed,
    ROUND(SUM(fc.actual_cost_aed - fc.standard_cost_aed), 2) AS cost_variance_aed,
    ROUND(
        SUM(fc.actual_cost_aed - fc.standard_cost_aed) * 100.0
        / NULLIF(SUM(fc.standard_cost_aed), 0),
        2
    ) AS cost_variance_pct,
    ROUND(SUM(fc.actual_cost_aed) / NULLIF(SUM(COALESCE(uf.flight_loaded_meals, 0)), 0), 2) AS cost_per_meal_aed,
    ROUND(SUM(fc.actual_cost_aed) / NULLIF(SUM(COALESCE(pf.flight_pax, 0)), 0), 2) AS cost_per_passenger_aed
FROM fact_cost fc
LEFT JOIN dim_date d ON fc.date_id = d.date_id
LEFT JOIN dim_airline al ON fc.airline_id = al.airline_id
LEFT JOIN dim_route rt ON fc.route_id = rt.route_id
LEFT JOIN dim_cabin_class cb ON fc.cabin_id = cb.cabin_id
LEFT JOIN dim_cost_centre cc ON fc.cost_centre_id = cc.cost_centre_id
LEFT JOIN uplift_by_flight uf ON fc.flight_id = uf.flight_id
LEFT JOIN pax_by_flight pf ON fc.flight_id = pf.flight_id
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, uf.flight_loaded_meals, pf.flight_pax;


-- 4. Special-Meal (SPML) Performance & Cost Impact
CREATE OR REPLACE VIEW vw_special_meal_performance AS
SELECT
    d.full_date,
    al.airline_code,
    al.airline_name,
    rt.route_code,
    rt.haul_type,
    cb.cabin_code,
    cb.cabin_name,
    mt.meal_code,
    mt.meal_name,
    mt.dietary_category,
    COUNT(*) AS order_lines,
    SUM(mo.forecast_meals) AS forecast_special_meals,
    SUM(mo.ordered_meals) AS ordered_special_meals,
    SUM(mo.fulfilled_meals) AS fulfilled_special_meals,
    ROUND(AVG(mo.last_min_change_m), 1) AS avg_last_min_change_mins,
    ROUND(
        AVG(ABS(mo.ordered_meals - mo.forecast_meals) * 100.0 / NULLIF(mo.ordered_meals, 0)),
        2
    ) AS special_meal_mape_pct,
    ROUND(
        (SUM(mo.fulfilled_meals) * 100.0) / NULLIF(SUM(mo.ordered_meals), 0),
        2
    ) AS fulfilment_rate_pct,
    ROUND(
        SUM(mo.fulfilled_meals * mi.standard_cost_aed) / NULLIF(SUM(mo.fulfilled_meals), 0),
        2
    ) AS avg_special_meal_cost_aed
FROM fact_meal_order mo
JOIN dim_meal_type mt ON mo.meal_type_id = mt.meal_type_id
LEFT JOIN dim_date d ON mo.date_id = d.date_id
LEFT JOIN dim_airline al ON mo.airline_id = al.airline_id
LEFT JOIN dim_route rt ON mo.route_id = rt.route_id
LEFT JOIN dim_cabin_class cb ON mo.cabin_id = cb.cabin_id
LEFT JOIN dim_menu_item mi ON mo.menu_item_id = mi.menu_item_id
WHERE mo.special_meal_flag = TRUE
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9, 10;


-- 5. Labour Productivity & Overtime Analysis
CREATE OR REPLACE VIEW vw_labour_productivity AS
SELECT
    d.full_date,
    d.month,
    d.month_name,
    cc.cost_centre_code,
    cc.cost_centre_name,
    fl.shift_name,
    fl.production_area,
    fl.team_code,
    ROUND(SUM(fl.planned_hours), 2) AS planned_hours,
    ROUND(SUM(fl.actual_hours), 2) AS actual_hours,
    ROUND(SUM(fl.overtime_hours), 2) AS overtime_hours,
    SUM(fl.meals_produced) AS meals_produced,
    ROUND(SUM(fl.labour_cost_aed), 2) AS labour_cost_aed,
    ROUND(SUM(fl.meals_produced) / NULLIF(SUM(fl.actual_hours), 0), 2) AS meals_per_labour_hour,
    ROUND(SUM(fl.labour_cost_aed) / NULLIF(SUM(fl.meals_produced), 0), 2) AS labour_cost_per_meal_aed,
    ROUND((SUM(fl.overtime_hours) * 100.0) / NULLIF(SUM(fl.actual_hours), 0), 2) AS overtime_share_pct
FROM fact_labour fl
LEFT JOIN dim_date d ON fl.date_id = d.date_id
LEFT JOIN dim_cost_centre cc ON fl.cost_centre_id = cc.cost_centre_id
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8;


-- 6. Flight Turnaround, Delay & Late-Loading Risk
CREATE OR REPLACE VIEW vw_flight_turnaround_risk AS
WITH uplift_flight AS (
    SELECT
        flight_id,
        COUNT(*) AS uplift_records,
        COUNT(*) FILTER (WHERE on_time_flag = FALSE) AS late_uplift_records,
        MIN(cutoff_minutes) AS min_cutoff_minutes,
        SUM(loaded_meals) AS total_loaded_meals
    FROM fact_meal_uplift
    GROUP BY flight_id
)
SELECT
    df.flight_id,
    df.flight_number,
    df.flight_date,
    al.airline_code,
    al.airline_name,
    rt.route_code,
    rt.haul_type,
    rt.flight_band,
    ac.aircraft_type,
    df.turnaround_mins,
    COALESCE(ff.departure_delay_m, 0) AS departure_delay_m,
    COALESCE(ff.passenger_count, 0) AS passenger_count,
    COALESCE(uf.total_loaded_meals, 0) AS total_loaded_meals,
    COALESCE(uf.late_uplift_records, 0) AS late_uplift_records,
    COALESCE(uf.min_cutoff_minutes, 60) AS min_cutoff_minutes,
    CASE
        WHEN df.turnaround_mins < 75 OR COALESCE(ff.departure_delay_m, 0) > 25 OR COALESCE(uf.late_uplift_records, 0) > 0 THEN 'HIGH_RISK'
        WHEN df.turnaround_mins < 95 OR COALESCE(ff.departure_delay_m, 0) > 15 THEN 'MEDIUM_RISK'
        ELSE 'LOW_RISK'
    END AS turnaround_risk_tier
FROM dim_flight df
LEFT JOIN fact_flight ff ON df.flight_id = ff.flight_id
LEFT JOIN uplift_flight uf ON df.flight_id = uf.flight_id
LEFT JOIN dim_airline al ON df.airline_id = al.airline_id
LEFT JOIN dim_route rt ON df.route_id = rt.route_id
LEFT JOIN dim_aircraft ac ON df.aircraft_id = ac.aircraft_id;


-- 7. Supplier & Ingredient Performance (AED)
CREATE OR REPLACE VIEW vw_supplier_and_ingredient_performance AS
SELECT
    sp.supplier_id,
    sp.supplier_name,
    sp.supply_category,
    sp.origin_country,
    sp.contract_tier,
    fs.ingredient_name,
    COUNT(*) AS purchase_orders,
    ROUND(SUM(fs.ordered_qty_kg), 2) AS ordered_qty_kg,
    ROUND(SUM(fs.received_qty_kg), 2) AS received_qty_kg,
    ROUND(SUM(fs.rejected_qty_kg), 2) AS rejected_qty_kg,
    ROUND((SUM(fs.rejected_qty_kg) * 100.0) / NULLIF(SUM(fs.ordered_qty_kg), 0), 2) AS ingredient_rejection_pct,
    ROUND((COUNT(*) FILTER (WHERE fs.on_time_delivery = TRUE) * 100.0) / NULLIF(COUNT(*), 0), 2) AS on_time_delivery_pct,
    ROUND(SUM(fs.total_cost_aed), 2) AS total_spend_aed,
    ROUND(SUM(fs.total_cost_aed) / NULLIF(SUM(fs.received_qty_kg), 0), 2) AS effective_unit_cost_aed_kg
FROM fact_supplier fs
LEFT JOIN dim_supplier sp ON fs.supplier_id = sp.supplier_id
GROUP BY 1, 2, 3, 4, 5, 6;


-- 8. Facility-Wide Executive KPI Rollup
CREATE OR REPLACE VIEW vw_executive_kpis AS
SELECT
    (SELECT ROUND(AVG(ABS(ordered_meals - forecast_meals) * 100.0 / NULLIF(ordered_meals, 0)), 2) FROM fact_meal_order) AS meal_demand_mape_pct,
    (SELECT ROUND(AVG((forecast_meals - ordered_meals) * 100.0 / NULLIF(ordered_meals, 0)), 2) FROM fact_meal_order) AS meal_forecast_bias_pct,
    (SELECT ROUND(SUM(loaded_meals) * 100.0 / NULLIF(SUM(planned_meals), 0), 2) FROM fact_meal_uplift) AS uplift_accuracy_pct,
    (SELECT ROUND(SUM(consumed_meals) * 100.0 / NULLIF(SUM(loaded_meals), 0), 2) FROM fact_meal_consumption) AS meal_consumption_rate_pct,
    (SELECT ROUND(SUM(discarded_meals) * 100.0 / NULLIF(SUM(loaded_meals), 0), 2) FROM fact_meal_consumption) AS meal_waste_rate_pct,
    (SELECT ROUND(SUM(actual_cost_aed) / NULLIF((SELECT SUM(loaded_meals) FROM fact_meal_uplift), 0), 2) FROM fact_cost) AS cost_per_meal_aed,
    (SELECT ROUND(SUM(waste_cost_aed), 2) FROM fact_waste) AS total_waste_cost_aed,
    (SELECT ROUND(SUM(fulfilled_meals) * 100.0 / NULLIF(SUM(ordered_meals), 0), 2) FROM fact_meal_order WHERE special_meal_flag = TRUE) AS special_meal_fulfilment_pct,
    (SELECT ROUND(SUM(meals_produced) / NULLIF(SUM(actual_hours), 0), 2) FROM fact_labour) AS meals_per_labour_hour,
    (SELECT ROUND(SUM(overtime_hours) * 100.0 / NULLIF(SUM(actual_hours), 0), 2) FROM fact_labour) AS overtime_share_pct,
    (SELECT ROUND((COUNT(*) FILTER (WHERE on_time_flag = TRUE)) * 100.0 / NULLIF(COUNT(*), 0), 2) FROM fact_meal_uplift) AS on_time_loading_pct;