from __future__ import annotations

from pathlib import Path
import duckdb
import pandas as pd


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def get_duckdb_path(project_root: Path | None = None) -> Path:
    root = project_root or get_project_root()
    return root / "data" / "processed" / "ekfc_catering.duckdb"


def ensure_views_created(con: duckdb.DuckDBPyConnection, project_root: Path | None = None) -> None:
    root = project_root or get_project_root()
    sql_files = [
        root / "sql" / "reconciliation" / "02_meal_and_flight_reconciliation.sql",
        root / "sql" / "views" / "03_analytical_views.sql",
    ]
    for sql_path in sql_files:
        if sql_path.exists():
            con.execute(sql_path.read_text(encoding="utf-8"))


def query_duckdb(
    sql: str,
    db_path: Path | None = None,
    project_root: Path | None = None,
    init_views: bool = True,
) -> pd.DataFrame:
    """Execute a SQL query against ekfc_catering.duckdb and return a Pandas DataFrame."""
    root = project_root or get_project_root()
    target_db = db_path or get_duckdb_path(root)
    if not target_db.exists():
        raise FileNotFoundError(
            f"DuckDB database not found at '{target_db}'. Run src/reconciler.py first."
        )

    con = duckdb.connect(str(target_db))
    try:
        if init_views:
            ensure_views_created(con, root)
        return con.execute(sql).df()
    finally:
        con.close()


def get_executive_kpis(db_path: Path | None = None) -> pd.DataFrame:
    return query_duckdb("SELECT * FROM vw_executive_kpis", db_path=db_path)


def get_route_and_airline_summary(db_path: Path | None = None) -> pd.DataFrame:
    sql = """
    SELECT
        COALESCE(airline_code, 'UNKNOWN') AS airline_code,
        COALESCE(airline_name, 'Unknown Airline') AS airline_name,
        COALESCE(route_code, 'UNKNOWN') AS route_code,
        COALESCE(haul_type, 'Unknown') AS haul_type,
        COALESCE(flight_band, 'Unknown') AS flight_band,
        SUM(forecast_meals) AS forecast_meals,
        SUM(ordered_meals) AS ordered_meals,
        SUM(fulfilled_meals) AS fulfilled_meals,
        SUM(planned_meals) AS planned_meals,
        SUM(loaded_meals) AS loaded_meals,
        ROUND(AVG(segment_mape_pct), 2) AS avg_segment_mape_pct,
        ROUND(AVG(forecast_bias_pct), 2) AS avg_forecast_bias_pct,
        ROUND((SUM(loaded_meals) * 100.0) / NULLIF(SUM(planned_meals), 0), 2) AS uplift_accuracy_pct,
        ROUND(SUM(GREATEST(loaded_meals - planned_meals, 0)) * 100.0 / NULLIF(SUM(planned_meals), 0), 2) AS over_catering_pct
    FROM vw_demand_and_uplift_performance
    GROUP BY 1, 2, 3, 4, 5
    ORDER BY loaded_meals DESC
    """
    return query_duckdb(sql, db_path=db_path)


def get_waste_drivers(db_path: Path | None = None) -> pd.DataFrame:
    sql = """
    WITH reason_totals AS (
        SELECT
            COALESCE(waste_reason, 'None') AS waste_reason,
            COALESCE(waste_stage, 'Cabin Return') AS waste_stage,
            COALESCE(flight_band, 'Unknown') AS flight_band,
            SUM(loaded_meals) AS loaded_meals,
            SUM(consumed_meals) AS consumed_meals,
            SUM(returned_meals) AS returned_meals,
            SUM(discarded_meals) AS discarded_meals,
            ROUND(SUM(waste_weight_kg), 2) AS waste_weight_kg,
            ROUND(SUM(waste_cost_aed), 2) AS waste_cost_aed
        FROM vw_consumption_and_waste_analysis
        GROUP BY 1, 2, 3
    ),
    ranked AS (
        SELECT
            *,
            ROUND((discarded_meals * 100.0) / NULLIF(loaded_meals, 0), 2) AS meal_waste_rate_pct,
            ROUND((consumed_meals * 100.0) / NULLIF(loaded_meals, 0), 2) AS consumption_rate_pct,
            ROUND(
                SUM(waste_cost_aed) OVER (ORDER BY waste_cost_aed DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                * 100.0
                / NULLIF(SUM(waste_cost_aed) OVER (), 0),
                2
            ) AS cumulative_waste_cost_pct
        FROM reason_totals
    )
    SELECT *
    FROM ranked
    ORDER BY waste_cost_aed DESC
    """
    return query_duckdb(sql, db_path=db_path)


def get_cost_variance_by_dimension(group_by_col: str = "route_code", db_path: Path | None = None) -> pd.DataFrame:
    allowed_cols = {
        "route_code",
        "airline_code",
        "airline_name",
        "cabin_name",
        "flight_band",
        "haul_type",
        "cost_centre_name",
        "cost_category",
    }
    if group_by_col not in allowed_cols:
        raise ValueError(f"Unsupported group_by_col '{group_by_col}'. Allowed: {sorted(allowed_cols)}")

    sql = f"""
    SELECT
        COALESCE(CAST({group_by_col} AS VARCHAR), 'Unassigned') AS dimension_value,
        ROUND(SUM(standard_cost_aed), 2) AS standard_cost_aed,
        ROUND(SUM(actual_cost_aed), 2) AS actual_cost_aed,
        ROUND(SUM(cost_variance_aed), 2) AS cost_variance_aed,
        ROUND(
            SUM(cost_variance_aed) * 100.0 / NULLIF(SUM(standard_cost_aed), 0),
            2
        ) AS cost_variance_pct,
        ROUND(
            SUM(actual_cost_aed) / NULLIF(SUM(flight_loaded_meals), 0),
            2
        ) AS cost_per_meal_aed
    FROM vw_catering_cost_and_variance
    GROUP BY 1
    ORDER BY actual_cost_aed DESC
    """
    return query_duckdb(sql, db_path=db_path)


def get_special_meal_summary(db_path: Path | None = None) -> pd.DataFrame:
    sql = """
    SELECT
        COALESCE(route_code, 'UNKNOWN') AS route_code,
        COALESCE(meal_code, 'SPML') AS meal_code,
        COALESCE(meal_name, 'Special Meal') AS meal_name,
        COALESCE(dietary_category, 'Dietary') AS dietary_category,
        SUM(forecast_special_meals) AS forecast_special_meals,
        SUM(ordered_special_meals) AS ordered_special_meals,
        SUM(fulfilled_special_meals) AS fulfilled_special_meals,
        ROUND(AVG(avg_last_min_change_mins), 1) AS avg_last_min_change_mins,
        ROUND(AVG(special_meal_mape_pct), 2) AS special_meal_mape_pct,
        ROUND((SUM(fulfilled_special_meals) * 100.0) / NULLIF(SUM(ordered_special_meals), 0), 2) AS fulfilment_rate_pct,
        ROUND(AVG(avg_special_meal_cost_aed), 2) AS avg_special_meal_cost_aed
    FROM vw_special_meal_performance
    GROUP BY 1, 2, 3, 4
    ORDER BY ordered_special_meals DESC
    """
    return query_duckdb(sql, db_path=db_path)


def get_labour_and_turnaround_summary(db_path: Path | None = None) -> dict[str, pd.DataFrame]:
    labour_df = query_duckdb(
        """
        SELECT
            shift_name,
            cost_centre_name,
            SUM(planned_hours) AS planned_hours,
            SUM(actual_hours) AS actual_hours,
            SUM(overtime_hours) AS overtime_hours,
            SUM(meals_produced) AS meals_produced,
            ROUND(SUM(labour_cost_aed), 2) AS labour_cost_aed,
            ROUND(SUM(meals_produced) / NULLIF(SUM(actual_hours), 0), 2) AS meals_per_labour_hour,
            ROUND(SUM(labour_cost_aed) / NULLIF(SUM(meals_produced), 0), 2) AS labour_cost_per_meal_aed,
            ROUND((SUM(overtime_hours) * 100.0) / NULLIF(SUM(actual_hours), 0), 2) AS overtime_share_pct
        FROM vw_labour_productivity
        GROUP BY 1, 2
        ORDER BY shift_name, cost_centre_name
        """,
        db_path=db_path,
    )

    risk_df = query_duckdb(
        """
        SELECT
            route_code,
            flight_band,
            turnaround_risk_tier,
            COUNT(*) AS flights_count,
            ROUND(AVG(turnaround_mins), 1) AS avg_turnaround_mins,
            ROUND(AVG(departure_delay_m), 1) AS avg_departure_delay_m,
            SUM(late_uplift_records) AS total_late_uplift_records,
            SUM(total_loaded_meals) AS total_loaded_meals
        FROM vw_flight_turnaround_risk
        GROUP BY 1, 2, 3
        ORDER BY flights_count DESC
        """,
        db_path=db_path,
    )

    supplier_df = query_duckdb(
        """
        SELECT *
        FROM vw_supplier_and_ingredient_performance
        ORDER BY total_spend_aed DESC
        """,
        db_path=db_path,
    )

    return {
        "labour": labour_df,
        "turnaround_risk": risk_df,
        "suppliers": supplier_df,
    }


if __name__ == "__main__":
    print("=== Executive KPIs ===")
    print(get_executive_kpis().to_string(index=False))
    print("\n=== Top Waste Drivers (AED) ===")
    print(get_waste_drivers().head(6).to_string(index=False))