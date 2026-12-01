from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import pandas as pd


def get_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def run_data_quality_checks(tables: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    """Run rule-based data-quality checks across EKFC raw tables and return findings + summary."""
    findings: list[dict] = []

    def log_issue(
        table_name: str,
        rule_id: str,
        severity: str,
        issue_type: str,
        affected_rows: int,
        sample_keys: str,
        description: str,
    ) -> None:
        if affected_rows > 0:
            findings.append(
                {
                    "table_name": table_name,
                    "rule_id": rule_id,
                    "severity": severity,
                    "issue_type": issue_type,
                    "affected_rows": int(affected_rows),
                    "sample_keys": sample_keys,
                    "description": description,
                }
            )

    # 1. Duplicate primary keys & exact duplicate rows
    for name, df in tables.items():
        if df.empty:
            continue
        id_col = df.columns[0]
        dup_pk_mask = df[id_col].duplicated(keep="first")
        if dup_pk_mask.any():
            sample_vals = ", ".join(df.loc[dup_pk_mask, id_col].astype(str).head(5).tolist())
            log_issue(
                name,
                "DQ-DUP-PK",
                "HIGH",
                "Duplicate Primary Key",
                int(dup_pk_mask.sum()),
                sample_vals,
                f"Duplicate values detected in primary key '{id_col}'.",
            )

        exact_dup_mask = df.duplicated(keep="first")
        if exact_dup_mask.any():
            sample_vals = ", ".join(df.loc[exact_dup_mask, id_col].astype(str).head(5).tolist())
            log_issue(
                name,
                "DQ-DUP-ROW",
                "MEDIUM",
                "Exact Duplicate Row",
                int(exact_dup_mask.sum()),
                sample_vals,
                "Identical multi-column records found.",
            )

    # 2. Missing passenger counts in fact_flight
    if "fact_flight" in tables and "passenger_count" in tables["fact_flight"].columns:
        ff = tables["fact_flight"]
        miss_pax = ff["passenger_count"].isna() | (ff["passenger_count"] <= 0)
        if miss_pax.any():
            keys = ", ".join(ff.loc[miss_pax, "flight_id"].astype(str).head(5).tolist())
            log_issue(
                "fact_flight",
                "DQ-NULL-PAX",
                "HIGH",
                "Missing / Non-Positive Passenger Count",
                int(miss_pax.sum()),
                keys,
                "Flight records missing passenger_count or containing <= 0 passengers.",
            )

    # 3. Invalid / negative meal quantities
    qty_checks = [
        ("fact_meal_order", ["forecast_meals", "ordered_meals", "fulfilled_meals"], "meal_order_id"),
        ("fact_meal_uplift", ["planned_meals", "loaded_meals"], "uplift_id"),
        ("fact_meal_consumption", ["loaded_meals", "consumed_meals", "returned_meals", "discarded_meals", "recovered_meals"], "consumption_id"),
    ]
    for tname, cols, pk in qty_checks:
        if tname in tables:
            df = tables[tname]
            neg_mask = pd.Series(False, index=df.index)
            for c in cols:
                if c in df.columns:
                    neg_mask = neg_mask | (df[c] < 0)
            if neg_mask.any():
                keys = ", ".join(df.loc[neg_mask, pk].astype(str).head(5).tolist())
                log_issue(
                    tname,
                    "DQ-NEG-QTY",
                    "HIGH",
                    "Negative Meal Quantity",
                    int(neg_mask.sum()),
                    keys,
                    f"Negative meal counts found across {cols}.",
                )

    # 4. Orphaned flight_id foreign keys
    if "dim_flight" in tables:
        valid_flights = set(tables["dim_flight"]["flight_id"].dropna().astype(str))
        for tname, pk in [
            ("fact_flight", "flight_fact_id"),
            ("fact_meal_order", "meal_order_id"),
            ("fact_meal_uplift", "uplift_id"),
            ("fact_meal_consumption", "consumption_id"),
        ]:
            if tname in tables and "flight_id" in tables[tname].columns:
                df = tables[tname]
                orphan_mask = ~df["flight_id"].astype(str).isin(valid_flights)
                if orphan_mask.any():
                    keys = ", ".join(df.loc[orphan_mask, pk].astype(str).head(5).tolist())
                    log_issue(
                        tname,
                        "DQ-ORPHAN-FLT",
                        "HIGH",
                        "Orphaned Flight ID",
                        int(orphan_mask.sum()),
                        keys,
                        "Record references a flight_id absent from dim_flight.",
                    )

    # 5. Inconsistent currency codes in fact_cost (expected AED)
    if "fact_cost" in tables and "currency" in tables["fact_cost"].columns:
        fc = tables["fact_cost"]
        bad_curr = fc["currency"].astype(str).str.upper() != "AED"
        if bad_curr.any():
            keys = ", ".join(fc.loc[bad_curr, "cost_id"].astype(str).head(5).tolist())
            log_issue(
                "fact_cost",
                "DQ-CURR-AED",
                "MEDIUM",
                "Non-AED Currency Code",
                int(bad_curr.sum()),
                keys,
                "Cost rows recorded in USD/EUR instead of AED.",
            )

    # 6. Late-arriving / post-cutoff uplift timing
    if "fact_meal_uplift" in tables and "cutoff_minutes" in tables["fact_meal_uplift"].columns:
        fu = tables["fact_meal_uplift"]
        late_mask = fu["cutoff_minutes"] <= 0
        if late_mask.any():
            keys = ", ".join(fu.loc[late_mask, "uplift_id"].astype(str).head(5).tolist())
            log_issue(
                "fact_meal_uplift",
                "DQ-LATE-UPLIFT",
                "MEDIUM",
                "Late / Post-Cutoff Uplift",
                int(late_mask.sum()),
                keys,
                "Uplift recorded with cutoff_minutes <= 0 indicating late arrival/dispatch.",
            )

    findings_df = pd.DataFrame(findings)
    if findings_df.empty:
        findings_df = pd.DataFrame(
            columns=["table_name", "rule_id", "severity", "issue_type", "affected_rows", "sample_keys", "description"]
        )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "tables_checked": len(tables),
        "total_issues_found": int(len(findings_df)),
        "total_flagged_records": int(findings_df["affected_rows"].sum()) if not findings_df.empty else 0,
        "by_severity": (
            findings_df.groupby("severity")["affected_rows"].sum().to_dict() if not findings_df.empty else {}
        ),
    }
    return findings_df, summary


def save_validation_report(findings_df: pd.DataFrame, summary: dict, audit_dir: Path | None = None) -> None:
    out_dir = audit_dir or (get_project_root() / "data" / "audit_logs")
    out_dir.mkdir(parents=True, exist_ok=True)
    findings_df.to_csv(out_dir / "data_quality_report.csv", index=False)
    (out_dir / "data_quality_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")