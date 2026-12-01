-- ===================================================================
-- EKFC Catering Performance and Cost Analytics Platform
-- DuckDB SQL Reconciliation Views: Meal Lifecycle & Flight Alignment
-- ==================================================================

CREATE OR REPLACE VIEW vw_recon_flight_counts AS
WITH dim_f AS (
    SELECT
        flight_id,
        COUNT(*) AS dim_flight_rows
    FROM dim_flight
    GROUP BY flight_id
),
fact_f AS (
    SELECT
        flight_id,
        COUNT(*) AS fact_flight_rows,
        SUM(COALESCE(passenger_count, 0)) AS total_pax
    FROM fact_flight
    GROUP BY flight_id
),
ord_f AS (
    SELECT
        flight_id,
        COUNT(*) AS order_rows,
        SUM(COALESCE(forecast_meals, 0)) AS forecast_meals,
        SUM(COALESCE(ordered_meals, 0)) AS ordered_meals,
        SUM(COALESCE(fulfilled_meals, 0)) AS fulfilled_meals
    FROM fact_meal_order
    GROUP BY flight_id
),
upl_f AS (
    SELECT
        flight_id,
        COUNT(*) AS uplift_rows,
        SUM(COALESCE(planned_meals, 0)) AS planned_meals,
        SUM(COALESCE(loaded_meals, 0)) AS loaded_meals
    FROM fact_meal_uplift
    GROUP BY flight_id
),
con_f AS (
    SELECT
        flight_id,
        COUNT(*) AS consumption_rows,
        SUM(COALESCE(consumed_meals, 0)) AS consumed_meals,
        SUM(COALESCE(returned_meals, 0)) AS returned_meals,
        SUM(COALESCE(discarded_meals, 0)) AS discarded_meals,
        SUM(COALESCE(recovered_meals, 0)) AS recovered_meals
    FROM fact_meal_consumption
    GROUP BY flight_id
)
SELECT
    COALESCE(dim_f.flight_id, fact_f.flight_id, ord_f.flight_id, upl_f.flight_id, con_f.flight_id) AS flight_id,
    COALESCE(dim_f.dim_flight_rows, 0) AS dim_flight_rows,
    COALESCE(fact_f.fact_flight_rows, 0) AS fact_flight_rows,
    COALESCE(ord_f.order_rows, 0) AS order_rows,
    COALESCE(upl_f.uplift_rows, 0) AS uplift_rows,
    COALESCE(con_f.consumption_rows, 0) AS consumption_rows,
    COALESCE(fact_f.total_pax, 0) AS total_pax,
    COALESCE(ord_f.forecast_meals, 0) AS forecast_meals,
    COALESCE(ord_f.ordered_meals, 0) AS ordered_meals,
    COALESCE(ord_f.fulfilled_meals, 0) AS fulfilled_meals,
    COALESCE(upl_f.planned_meals, 0) AS planned_meals,
    COALESCE(upl_f.loaded_meals, 0) AS loaded_meals,
    COALESCE(con_f.consumed_meals, 0) AS consumed_meals,
    COALESCE(con_f.returned_meals, 0) AS returned_meals,
    COALESCE(con_f.discarded_meals, 0) AS discarded_meals,
    COALESCE(con_f.recovered_meals, 0) AS recovered_meals,
    (
        COALESCE(upl_f.loaded_meals, 0)
        - (COALESCE(con_f.consumed_meals, 0) + COALESCE(con_f.returned_meals, 0) + COALESCE(con_f.discarded_meals, 0))
    ) AS meal_flow_imbalance,
    CASE
        WHEN COALESCE(dim_f.dim_flight_rows, 0) = 0 THEN 'ORPHAN_FLIGHT'
        WHEN COALESCE(dim_f.dim_flight_rows, 0) > 1 OR COALESCE(fact_f.fact_flight_rows, 0) > 1 THEN 'DUPLICATE_FLIGHT'
        WHEN (
            COALESCE(upl_f.loaded_meals, 0)
            - (COALESCE(con_f.consumed_meals, 0) + COALESCE(con_f.returned_meals, 0) + COALESCE(con_f.discarded_meals, 0))
        ) <> 0 THEN 'MEAL_IMBALANCE'
        ELSE 'RECONCILED'
    END AS recon_status
FROM dim_f
FULL OUTER JOIN fact_f ON dim_f.flight_id = fact_f.flight_id
FULL OUTER JOIN ord_f ON COALESCE(dim_f.flight_id, fact_f.flight_id) = ord_f.flight_id
FULL OUTER JOIN upl_f ON COALESCE(dim_f.flight_id, fact_f.flight_id, ord_f.flight_id) = upl_f.flight_id
FULL OUTER JOIN con_f ON COALESCE(dim_f.flight_id, fact_f.flight_id, ord_f.flight_id, upl_f.flight_id) = con_f.flight_id;


CREATE OR REPLACE VIEW vw_recon_summary AS
SELECT
    recon_status,
    COUNT(*) AS flight_count,
    SUM(total_pax) AS total_pax,
    SUM(forecast_meals) AS total_forecast_meals,
    SUM(ordered_meals) AS total_ordered_meals,
    SUM(fulfilled_meals) AS total_fulfilled_meals,
    SUM(planned_meals) AS total_planned_meals,
    SUM(loaded_meals) AS total_loaded_meals,
    SUM(consumed_meals) AS total_consumed_meals,
    SUM(returned_meals) AS total_returned_meals,
    SUM(discarded_meals) AS total_discarded_meals,
    SUM(ABS(meal_flow_imbalance)) AS total_abs_meal_imbalance
FROM vw_recon_flight_counts
GROUP BY recon_status
ORDER BY flight_count DESC;