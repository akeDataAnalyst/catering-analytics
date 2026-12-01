from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

from src.validator import get_project_root, run_data_quality_checks, save_validation_report

FX_TO_AED = {
    "AED": 1.0,
    "USD": 3.6725,
    "EUR": 4.00,
}


def load_raw_csvs(raw_dir: Path | None = None) -> dict[str, pd.DataFrame]:
    src_dir = raw_dir or (get_project_root() / "data" / "raw")
    tables: dict[str, pd.DataFrame] = {}
    for csv_path in sorted(src_dir.glob("*.csv")):
        tables[csv_path.stem] = pd.read_csv(csv_path)
    return tables


def reconcile_tables(raw_tables: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], pd.DataFrame, dict]:
    """Clean, deduplicate, standardize currency to AED, and reconcile meal lifecycle flows."""
    clean: dict[str, pd.DataFrame] = {k: v.copy() for k, v in raw_tables.items()}
    audit_rows: list[dict] = []

    def add_audit(table_name: str, action: str, rows_affected: int, notes: str) -> None:
        audit_rows.append(
            {
                "table_name": table_name,
                "action": action,
                "rows_affected": int(rows_affected),
                "notes": notes,
            }
        )

    # 1. Deduplicate primary keys across all tables
    for name, df in clean.items():
        if df.empty:
            continue
        pk_col = df.columns[0]
        before_len = len(df)
        deduped = df.drop_duplicates(subset=[pk_col], keep="first").reset_index(drop=True)
        removed = before_len - len(deduped)
        if removed > 0:
            clean[name] = deduped
            add_audit(name, "deduplicate_pk", removed, f"Dropped {removed} duplicate rows on '{pk_col}'.")

    # 2. Remove orphaned flight_id rows from flight-scoped fact tables
    if "dim_flight" in clean:
        valid_flights = set(clean["dim_flight"]["flight_id"].astype(str))
        for tname in ["fact_flight", "fact_meal_order", "fact_meal_uplift", "fact_meal_consumption"]:
            if tname in clean and "flight_id" in clean[tname].columns:
                df = clean[tname]
                before_len = len(df)
                filtered = df[df["flight_id"].astype(str).isin(valid_flights)].reset_index(drop=True)
                dropped = before_len - len(filtered)
                if dropped > 0:
                    clean[tname] = filtered
                    add_audit(tname, "filter_orphan_flight", dropped, f"Removed {dropped} rows with unknown flight_id.")

    # 3. Impute missing/non-positive passenger counts in fact_flight using aircraft capacity & load factor
    if "fact_flight" in clean:
        ff = clean["fact_flight"]
        ac_cap_map = (
            clean["dim_aircraft"].set_index("aircraft_id")["seat_capacity"].to_dict()
            if "dim_aircraft" in clean
            else {}
        )
        missing_mask = ff["passenger_count"].isna() | (ff["passenger_count"] <= 0)
        if missing_mask.any():
            for idx in ff[missing_mask].index:
                ac_id = ff.loc[idx, "aircraft_id"]
                cap = float(ac_cap_map.get(ac_id, 300))
                lf = float(ff.loc[idx, "load_factor_pct"]) / 100.0 if pd.notna(ff.loc[idx, "load_factor_pct"]) else 0.80
                est_pax = max(1, int(round(cap * np.clip(lf, 0.5, 0.98))))
                ff.loc[idx, "passenger_count"] = est_pax
                ff.loc[idx, "economy_pax"] = max(0, est_pax - int(ff.loc[idx, "first_pax"]) - int(ff.loc[idx, "business_pax"]))
            ff["passenger_count"] = ff["passenger_count"].astype(int)
            add_audit("fact_flight", "impute_passenger_count", int(missing_mask.sum()), "Imputed missing passenger_count from aircraft capacity & load factor.")

    # 4. Clamp negative quantities to zero
    qty_cols_map = {
        "fact_meal_order": ["forecast_meals", "ordered_meals", "fulfilled_meals"],
        "fact_meal_uplift": ["planned_meals", "loaded_meals"],
        "fact_meal_consumption": ["loaded_meals", "consumed_meals", "returned_meals", "discarded_meals", "recovered_meals"],
    }
    for tname, cols in qty_cols_map.items():
        if tname in clean:
            df = clean[tname]
            neg_count = 0
            for c in cols:
                if c in df.columns:
                    n = int((df[c] < 0).sum())
                    if n > 0:
                        df[c] = df[c].clip(lower=0).astype(int)
                        neg_count += n
            if neg_count > 0:
                add_audit(tname, "clamp_negative_qty", neg_count, f"Clamped negative meal quantities to 0 across {cols}.")

    # 5. Normalize non-AED currencies into AED in fact_cost
    if "fact_cost" in clean and "currency" in clean["fact_cost"].columns:
        fc = clean["fact_cost"]
        non_aed_mask = fc["currency"].astype(str).str.upper() != "AED"
        if non_aed_mask.any():
            for idx in fc[non_aed_mask].index:
                curr = str(fc.loc[idx, "currency"]).upper()
                fx = FX_TO_AED.get(curr, 1.0)
                fc.loc[idx, "standard_cost_aed"] = round(float(fc.loc[idx, "standard_cost_aed"]) * fx, 2)
                fc.loc[idx, "actual_cost_aed"] = round(float(fc.loc[idx, "actual_cost_aed"]) * fx, 2)
                fc.loc[idx, "currency"] = "AED"
            add_audit("fact_cost", "normalize_currency_aed", int(non_aed_mask.sum()), "Converted USD/EUR rows to AED and standardized currency='AED'.")

    # 6. Reconcile meal lifecycle: loaded_meals = consumed_meals + returned_meals + discarded_meals
    if "fact_meal_consumption" in clean:
        mc = clean["fact_meal_consumption"]
        unbalanced = mc["loaded_meals"] != (mc["consumed_meals"] + mc["returned_meals"] + mc["discarded_meals"])
        if unbalanced.any():
            for idx in mc[unbalanced].index:
                loaded = int(mc.loc[idx, "loaded_meals"])
                cons = int(mc.loc[idx, "consumed_meals"])
                rem = max(0, loaded - cons)
                disc = int(round(rem * 0.55))
                ret = max(0, rem - disc)
                mc.loc[idx, "discarded_meals"] = disc
                mc.loc[idx, "returned_meals"] = ret
                mc.loc[idx, "recovered_meals"] = min(ret, int(mc.loc[idx, "recovered_meals"]))
            add_audit("fact_meal_consumption", "reconcile_meal_balance", int(unbalanced.sum()), "Aligned returned + discarded meals to loaded - consumed balance.")

    audit_df = pd.DataFrame(audit_rows)
    if audit_df.empty:
        audit_df = pd.DataFrame(columns=["table_name", "action", "rows_affected", "notes"])

    max_diff = 0
    if "fact_meal_consumption" in clean:
        mc = clean["fact_meal_consumption"]
        diffs = (mc["loaded_meals"] - (mc["consumed_meals"] + mc["returned_meals"] + mc["discarded_meals"])).abs()
        max_diff = int(diffs.max()) if not diffs.empty else 0

    recon_summary = {
        "reconciled_at_utc": datetime.now(timezone.utc).isoformat(),
        "tables_reconciled": len(clean),
        "total_reconciliation_interventions": int(audit_df["rows_affected"].sum()) if not audit_df.empty else 0,
        "meal_flow_reconciled_status": "PASSED" if max_diff == 0 else "VARIANCE_DETECTED",
        "max_meal_balance_diff": max_diff,
    }
    return clean, audit_df, recon_summary


def persist_to_processed_and_duckdb(
    clean_tables: dict[str, pd.DataFrame],
    audit_df: pd.DataFrame,
    recon_summary: dict,
    project_root: Path | None = None,
) -> Path:
    root = project_root or get_project_root()
    proc_dir = root / "data" / "processed"
    audit_dir = root / "data" / "audit_logs"
    proc_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)

    for name, df in clean_tables.items():
        df.to_csv(proc_dir / f"{name}.csv", index=False)

    audit_df.to_csv(audit_dir / "reconciliation_audit.csv", index=False)
    (audit_dir / "reconciliation_summary.json").write_text(json.dumps(recon_summary, indent=2), encoding="utf-8")

    db_path = proc_dir / "ekfc_catering.duckdb"
    schema_path = root / "sql" / "schema" / "01_star_schema.sql"

    con = duckdb.connect(str(db_path))
    try:
        if schema_path.exists():
            con.execute(schema_path.read_text(encoding="utf-8"))

        for name, df in clean_tables.items():
            con.execute(f"DELETE FROM {name}")
            con.register("temp_df", df)
            cols = ", ".join(df.columns)
            con.execute(f"INSERT INTO {name} ({cols}) SELECT {cols} FROM temp_df")
            con.unregister("temp_df")
    finally:
        con.close()

    return db_path


def run_validation_and_reconciliation(project_root: Path | None = None) -> dict:
    root = project_root or get_project_root()
    raw_tables = load_raw_csvs(root / "data" / "raw")
    findings_df, dq_summary = run_data_quality_checks(raw_tables)
    save_validation_report(findings_df, dq_summary, root / "data" / "audit_logs")

    clean_tables, audit_df, recon_summary = reconcile_tables(raw_tables)
    db_path = persist_to_processed_and_duckdb(clean_tables, audit_df, recon_summary, root)

    return {
        "dq_summary": dq_summary,
        "recon_summary": recon_summary,
        "duckdb_path": str(db_path),
    }


if __name__ == "__main__":
    result = run_validation_and_reconciliation()
    print("Data Quality Summary:", result["dq_summary"])
    print("Reconciliation Summary:", result["recon_summary"])
    print("DuckDB written to:", result["duckdb_path"])