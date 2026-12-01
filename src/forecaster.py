from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def get_duckdb_path(project_root: Path | None = None) -> Path:
    root = project_root or get_project_root()
    return root / "data" / "processed" / "ekfc_catering.duckdb"


def load_modeling_dataset(db_path: Path | None = None, project_root: Path | None = None) -> pd.DataFrame:
    """Assemble flight, order, uplift, consumption, and menu cost features from DuckDB."""
    root = project_root or get_project_root()
    target_db = db_path or get_duckdb_path(root)
    if not target_db.exists():
        raise FileNotFoundError(f"DuckDB database not found at '{target_db}'. Run src/reconciler.py first.")

    sql = """
    SELECT
        mo.meal_order_id,
        mo.flight_id,
        d.full_date,
        d.month,
        d.day_of_week,
        d.is_weekend,
        d.peak_travel_flag,
        al.airline_code,
        rt.route_code,
        rt.haul_type,
        rt.flight_band,
        cb.cabin_code,
        cb.cabin_name,
        mt.meal_code,
        mo.special_meal_flag,
        COALESCE(ff.passenger_count, 0) AS passenger_count,
        COALESCE(ff.load_factor_pct, 80.0) AS load_factor_pct,
        COALESCE(ff.departure_delay_m, 0) AS departure_delay_m,
        COALESCE(mo.last_min_change_m, 0) AS last_min_change_m,
        COALESCE(mi.standard_cost_aed, 22.0) AS unit_cost_aed,
        COALESCE(mo.forecast_meals, 0) AS baseline_forecast_meals,
        COALESCE(mo.ordered_meals, 0) AS ordered_meals,
        COALESCE(mu.planned_meals, mo.fulfilled_meals) AS planned_meals,
        COALESCE(mu.loaded_meals, mo.fulfilled_meals) AS loaded_meals,
        COALESCE(mc.consumed_meals, 0) AS consumed_meals,
        COALESCE(mc.discarded_meals, 0) AS discarded_meals
    FROM fact_meal_order mo
    LEFT JOIN fact_flight ff ON mo.flight_id = ff.flight_id
    LEFT JOIN dim_date d ON mo.date_id = d.date_id
    LEFT JOIN dim_airline al ON mo.airline_id = al.airline_id
    LEFT JOIN dim_route rt ON mo.route_id = rt.route_id
    LEFT JOIN dim_cabin_class cb ON mo.cabin_id = cb.cabin_id
    LEFT JOIN dim_meal_type mt ON mo.meal_type_id = mt.meal_type_id
    LEFT JOIN dim_menu_item mi ON mo.menu_item_id = mi.menu_item_id
    LEFT JOIN fact_meal_uplift mu
        ON mo.flight_id = mu.flight_id
       AND mo.cabin_id = mu.cabin_id
       AND mo.meal_type_id = mu.meal_type_id
    LEFT JOIN fact_meal_consumption mc
        ON mo.flight_id = mc.flight_id
       AND mo.cabin_id = mc.cabin_id
       AND mo.meal_type_id = mc.meal_type_id
    """
    con = duckdb.connect(str(target_db), read_only=True)
    try:
        df = con.execute(sql).df()
    finally:
        con.close()

    df["full_date"] = pd.to_datetime(df["full_date"])
    df = df.sort_values(["full_date", "flight_id", "cabin_code", "meal_code"]).reset_index(drop=True)
    return df


def run_demand_forecast(df: pd.DataFrame, train_frac: float = 0.75) -> tuple[pd.DataFrame, dict]:
    """Train a time-ordered demand model on ordered_meals and evaluate MAPE & Bias."""
    work = df.copy()
    work["special_meal_int"] = work["special_meal_flag"].astype(int)
    work["is_weekend_int"] = work["is_weekend"].astype(int)
    work["peak_travel_int"] = work["peak_travel_flag"].astype(int)

    num_cols = [
        "month",
        "day_of_week",
        "is_weekend_int",
        "peak_travel_int",
        "special_meal_int",
        "passenger_count",
        "load_factor_pct",
        "departure_delay_m",
        "last_min_change_m",
        "unit_cost_aed",
    ]
    cat_cols = ["airline_code", "route_code", "haul_type", "flight_band", "cabin_code", "meal_code"]

    encoded = pd.get_dummies(work[num_cols + cat_cols], columns=cat_cols, drop_first=False)
    target = work["ordered_meals"].astype(float)

    split_idx = max(1, min(len(work) - 1, int(len(work) * train_frac)))
    X_train, X_test = encoded.iloc[:split_idx], encoded.iloc[split_idx:]
    y_train, y_test = target.iloc[:split_idx], target.iloc[split_idx:]

    model = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.06, max_depth=6, random_state=42)
    model.fit(X_train, y_train)

    test_df = work.iloc[split_idx:].copy()
    test_df["ml_forecast_meals"] = np.clip(np.rint(model.predict(X_test)), 0, None).astype(int)

    actual = test_df["ordered_meals"].replace(0, np.nan)
    ml_pred = test_df["ml_forecast_meals"]
    base_pred = test_df["baseline_forecast_meals"]

    ml_mape = float(np.nanmean(np.abs(actual - ml_pred) / actual) * 100.0)
    ml_bias = float(np.nanmean((ml_pred - actual) / actual) * 100.0)
    ml_mae = float(mean_absolute_error(y_test, ml_pred))

    base_mape = float(np.nanmean(np.abs(actual - base_pred) / actual) * 100.0)
    base_bias = float(np.nanmean((base_pred - actual) / actual) * 100.0)
    base_mae = float(mean_absolute_error(y_test, base_pred))

    sp_mask = test_df["special_meal_flag"] == True
    sp_actual = test_df.loc[sp_mask, "ordered_meals"].replace(0, np.nan)
    sp_pred = test_df.loc[sp_mask, "ml_forecast_meals"]
    sp_mape = float(np.nanmean(np.abs(sp_actual - sp_pred) / sp_actual) * 100.0) if sp_mask.any() else 0.0

    metrics = {
        "test_rows": int(len(test_df)),
        "ml_mae": round(ml_mae, 2),
        "ml_mape_pct": round(ml_mape, 2),
        "ml_bias_pct": round(ml_bias, 2),
        "baseline_mae": round(base_mae, 2),
        "baseline_mape_pct": round(base_mape, 2),
        "baseline_bias_pct": round(base_bias, 2),
        "special_meal_ml_mape_pct": round(sp_mape, 2),
    }
    return test_df, metrics


def simulate_loading_rules(
    df: pd.DataFrame,
    business_lhr_factor: float = 1.04,
    late_night_factor: float = 0.96,
    short_haul_econ_factor: float = 0.98,
) -> pd.DataFrame:
    """Simulate revised meal-loading factors across cabins and flight bands in AED."""
    sim = df.copy()
    sim["revised_loaded_meals"] = sim["loaded_meals"].astype(float)

    biz_lhr = (sim["cabin_code"] == "J") & (sim["route_code"].astype(str).str.contains("DXB-LHR", na=False))
    late_night = sim["flight_band"] == "Late-Night"
    short_econ = (sim["haul_type"] == "Short-Haul") & (sim["cabin_code"] == "Y")

    sim.loc[biz_lhr, "revised_loaded_meals"] = sim.loc[biz_lhr, "planned_meals"] * business_lhr_factor
    sim.loc[late_night, "revised_loaded_meals"] = sim.loc[late_night, "revised_loaded_meals"] * late_night_factor
    sim.loc[short_econ, "revised_loaded_meals"] = sim.loc[short_econ, "revised_loaded_meals"] * short_haul_econ_factor
    sim["revised_loaded_meals"] = np.clip(np.rint(sim["revised_loaded_meals"]), 0, None).astype(int)

    # Estimate revised discarded meals & service level
    current_excess = np.maximum(sim["loaded_meals"] - sim["consumed_meals"], 0)
    revised_excess = np.maximum(sim["revised_loaded_meals"] - sim["consumed_meals"], 0)

    waste_ratio = np.where(
        sim["loaded_meals"] > 0,
        np.clip(sim["discarded_meals"] / np.maximum(current_excess, 1), 0.15, 0.90),
        0.45,
    )
    sim["revised_discarded_meals"] = np.rint(revised_excess * waste_ratio).astype(int)
    sim["saved_meals"] = np.maximum(sim["discarded_meals"] - sim["revised_discarded_meals"], 0)
    sim["waste_cost_savings_aed"] = np.round(sim["saved_meals"] * sim["unit_cost_aed"] * 0.85, 2)
    sim["service_level_pct"] = np.where(
        sim["planned_meals"] > 0,
        np.round(np.minimum(sim["revised_loaded_meals"], sim["planned_meals"]) * 100.0 / sim["planned_meals"], 2),
        100.0,
    )

    summary = (
        sim.groupby(["cabin_name", "flight_band", "haul_type"], as_index=False)
        .agg(
            current_loaded_meals=("loaded_meals", "sum"),
            revised_loaded_meals=("revised_loaded_meals", "sum"),
            current_discarded_meals=("discarded_meals", "sum"),
            revised_discarded_meals=("revised_discarded_meals", "sum"),
            saved_meals=("saved_meals", "sum"),
            waste_cost_savings_aed=("waste_cost_savings_aed", "sum"),
            avg_service_level_pct=("service_level_pct", "mean"),
        )
        .sort_values("waste_cost_savings_aed", ascending=False)
    )
    summary["waste_cost_savings_aed"] = summary["waste_cost_savings_aed"].round(2)
    summary["avg_service_level_pct"] = summary["avg_service_level_pct"].round(2)
    return summary


if __name__ == "__main__":
    model_df = load_modeling_dataset()
    _, fc_metrics = run_demand_forecast(model_df)
    sim_df = simulate_loading_rules(model_df)
    print("== Forecast Metrics ==")
    print(fc_metrics)
    print("\n== Top Loading-Rule Scenario Savings (AED) ==")
    print(sim_df.head(8).to_string(index=False))