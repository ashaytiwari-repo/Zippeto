"""Deterministic, fail-fast M1 cleaning pipeline for Zippto Night Owl.

Preserves all raw data untouched and produces:
- data/cleaned/fact_orders.csv
- data/cleaned/fact_refunds.csv
- data/cleaned/cancelled_orders.csv
- data/cleaned/excluded_test_orders.csv
- data/cleaned/dim_customers.csv
- data/cleaned/dim_stores.csv
- data/cleaned/dim_riders.csv
- data/cleaned/dim_experiment_assignment.csv
- audit_evidence/data_quality_audit.csv
- audit_evidence/city_mapping.csv
- audit_evidence/reconciliation.csv
- audit_evidence/run_summary.json
"""
import json
import hashlib
import datetime as dt
import pandas as pd
import numpy as np
from config import (
    SOURCE_FILES,
    CLEANED_DIR,
    AUDIT_DIR,
    CITY_MAP,
    CANONICAL_CITIES,
    VALID_STATUSES,
    VALID_SOURCE_SYSTEMS,
    ORDER_REQUIRED_COLS,
    DUP_COMPARE_COLS,
    SOURCE_PRECEDENCE,
    UTC_TO_IST_MINUTES,
    LAUNCH_TS_IST,
    CUTOFF_TS_IST,
    NIGHT_HOURS,
)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def normalize_city_series(s: pd.Series) -> pd.Series:
    keys = s.astype(str).str.strip().str.lower()
    mapped = keys.map(CITY_MAP)
    unmapped = s[mapped.isna()].unique().tolist()
    if unmapped:
        raise ValueError(f"Unmapped raw city labels detected: {unmapped}")
    return mapped


def normalize_timestamps(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["created_at_raw"] = out["created_at"].astype(str)
    has_z = out["created_at_raw"].str.endswith("Z")

    # Enforce strict source-system vs timestamp marker contract
    legacy_mask = out["source_system"] == "legacy_pos"
    app_mask = out["source_system"] == "app"

    invalid_sources = set(out["source_system"].unique()) - set(VALID_SOURCE_SYSTEMS)
    if invalid_sources:
        raise ValueError(f"Unexpected source_system values: {invalid_sources}")

    if not (has_z[legacy_mask].all()):
        bad = int((~has_z[legacy_mask]).sum())
        raise ValueError(f"Found {bad} legacy_pos rows without trailing 'Z' UTC marker")
    if has_z[app_mask].any():
        bad = int(has_z[app_mask].sum())
        raise ValueError(f"Found {bad} app rows with unexpected trailing 'Z' UTC marker")

    ist_ts = pd.Series(pd.NaT, index=out.index, dtype="datetime64[ns]")
    # Parse legacy_pos UTC -> convert to IST (+05:30)
    utc_parsed = pd.to_datetime(out.loc[legacy_mask, "created_at_raw"], utc=True, errors="raise")
    ist_ts.loc[legacy_mask] = (
        utc_parsed.dt.tz_convert(None) + pd.Timedelta(minutes=UTC_TO_IST_MINUTES)
    )
    # Parse app naive as already-IST
    app_parsed = pd.to_datetime(out.loc[app_mask, "created_at_raw"], errors="raise")
    ist_ts.loc[app_mask] = app_parsed

    if ist_ts.isna().any():
        raise ValueError(f"Timestamp parsing produced {int(ist_ts.isna().sum())} NaT values")

    out["created_at_ist"] = ist_ts.dt.strftime("%Y-%m-%d %H:%M:%S")
    out["created_at_ist_dt"] = ist_ts
    out["was_utc_converted"] = legacy_mask
    return out


def run_cleaning():
    run_start = dt.datetime.now(dt.timezone.utc).isoformat()
    raw_orders = pd.read_csv(SOURCE_FILES["orders"], dtype={"city": str, "promo_code": str}, keep_default_na=True)
    # Re-read city raw preserving empty strings/spaces without NA coercion issues
    raw_city_exact = pd.read_csv(SOURCE_FILES["orders"], usecols=["city"], dtype={"city": str}, keep_default_na=False)["city"]
    raw_orders["city"] = raw_city_exact

    # Preserve original raw row index for deterministic tie-breaking
    raw_orders["_raw_row_num"] = np.arange(len(raw_orders), dtype=np.int64)
    n_raw = len(raw_orders)

    # Check required fields non-null
    for col in ORDER_REQUIRED_COLS:
        if raw_orders[col].isna().any():
            raise ValueError(f"Required column '{col}' contains {int(raw_orders[col].isna().sum())} null values")

    # 1. City standardization
    orders = raw_orders.copy()
    orders["city_raw"] = orders["city"]
    orders["city"] = normalize_city_series(orders["city_raw"])
    city_changed_mask = orders["city_raw"] != orders["city"]
    n_city_changed = int(city_changed_mask.sum())

    city_map_df = (
        orders.groupby(["city_raw", "city"], as_index=False)
        .size()
        .rename(columns={"size": "raw_rows"})
        .sort_values(["city", "city_raw"])
    )
    city_map_df["requires_change"] = city_map_df["city_raw"] != city_map_df["city"]
    city_map_df.to_csv(AUDIT_DIR / "city_mapping.csv", index=False)

    # 2. Timestamp normalization
    orders = normalize_timestamps(orders)
    n_utc_converted = int(orders["was_utc_converted"].sum())

    # Normalized promo code for conflict checks
    orders["promo_code_norm"] = orders["promo_code"].fillna("")

    # 3. Duplicate detection & conflict check BEFORE deduplication
    dup_all_mask = orders["order_id"].duplicated(keep=False)
    dup_groups_df = orders.loc[dup_all_mask].copy()
    n_dup_ids = int(dup_groups_df["order_id"].nunique())
    n_dup_total_rows = int(len(dup_groups_df))
    n_dup_excess = int(orders["order_id"].duplicated(keep="first").sum())

    # Check conflicting normalized business attributes across duplicate groups
    conflict_cols = []
    if n_dup_ids > 0:
        for col in DUP_COMPARE_COLS:
            # Handle float comparisons consistently (round monetary values to 2dp)
            s = dup_groups_df[col]
            if col in ("gmv", "discount", "delivery_fee"):
                s = s.round(2)
            nunq = s.groupby(dup_groups_df["order_id"]).nunique(dropna=False)
            if (nunq > 1).any():
                conflict_cols.append(col)
    if conflict_cols:
        raise ValueError(f"Conflicting business attributes found in duplicate groups: {conflict_cols}")

    # Deterministic selection: source precedence (app=0 < legacy_pos=1), then earliest raw occurrence
    orders["_src_rank"] = orders["source_system"].map(SOURCE_PRECEDENCE)
    orders_sorted = orders.sort_values(["order_id", "_src_rank", "_raw_row_num"], kind="mergesort")
    deduped = orders_sorted.drop_duplicates(subset=["order_id"], keep="first").copy()
    removed_dups = orders_sorted.loc[~orders_sorted.index.isin(deduped.index)].copy()
    assert len(deduped) + len(removed_dups) == n_raw

    # Restore raw row order for cleanliness
    deduped = deduped.sort_values("_raw_row_num").reset_index(drop=True)
    n_after_dedup = len(deduped)

    # 4. Separate test orders (scope exclusion AFTER deduplication)
    test_mask = deduped["is_test"].astype(bool)
    excluded_test = deduped.loc[test_mask].copy()
    non_test = deduped.loc[~test_mask].copy()
    n_test_unique = len(excluded_test)
    n_non_test = len(non_test)

    # 5. Split non-test population by order status
    invalid_statuses = set(non_test["status"].unique()) - set(VALID_STATUSES)
    if invalid_statuses:
        raise ValueError(f"Invalid order statuses detected: {invalid_statuses}")

    fact_orders = non_test.loc[non_test["status"] == "DELIVERED"].copy()
    fact_refunds = non_test.loc[non_test["status"] == "REFUNDED"].copy()
    cancelled_orders = non_test.loc[non_test["status"] == "CANCELLED"].copy()

    # Add convenience analytical columns to fact_orders & fact_refunds
    launch_dt = pd.Timestamp(LAUNCH_TS_IST)
    cutoff_dt = pd.Timestamp(CUTOFF_TS_IST)

    for df in (fact_orders, fact_refunds, cancelled_orders, excluded_test):
        df["order_date_ist"] = df["created_at_ist_dt"].dt.strftime("%Y-%m-%d")
        df["order_hour_ist"] = df["created_at_ist_dt"].dt.hour
        df["is_night_ist"] = df["order_hour_ist"].isin(NIGHT_HOURS)
        df["is_post_launch"] = df["created_at_ist_dt"] >= launch_dt
        df["is_post_cutoff"] = df["created_at_ist_dt"] >= cutoff_dt

    # Link refund rows to original_order_id
    if not fact_refunds["order_id"].str.endswith("-R").all():
        raise ValueError("Not all refund order_ids end with '-R'")
    fact_refunds["original_order_id"] = fact_refunds["order_id"].str.slice(0, -2)

    # Check reconciliation strictly
    reconciled_sum = n_dup_excess + n_test_unique + len(fact_orders) + len(fact_refunds) + len(cancelled_orders)
    if reconciled_sum != n_raw:
        raise ValueError(f"Reconciliation mismatch! {reconciled_sum} != {n_raw}")

    # Drop helper columns before writing cleaned CSVs
    drop_cols = ["_raw_row_num", "_src_rank", "promo_code_norm", "created_at_ist_dt"]
    fact_col_order = [
        "order_id", "customer_id", "store_id", "rider_id", "city", "city_raw",
        "created_at_ist", "created_at_raw", "was_utc_converted", "source_system",
        "status", "gmv", "discount", "delivery_fee", "promo_code",
        "promised_minutes", "delivered_minutes", "is_test",
        "order_date_ist", "order_hour_ist", "is_night_ist", "is_post_launch", "is_post_cutoff",
    ]
    refund_col_order = ["original_order_id"] + fact_col_order

    fact_orders[fact_col_order].to_csv(CLEANED_DIR / "fact_orders.csv", index=False)
    fact_refunds[refund_col_order].to_csv(CLEANED_DIR / "fact_refunds.csv", index=False)
    cancelled_orders[fact_col_order].to_csv(CLEANED_DIR / "cancelled_orders.csv", index=False)
    excluded_test[fact_col_order].to_csv(CLEANED_DIR / "excluded_test_orders.csv", index=False)

    # Copy/standardize dimension tables
    dim_map = {
        "customers": "dim_customers.csv",
        "stores": "dim_stores.csv",
        "riders": "dim_riders.csv",
        "experiment_assignment": "dim_experiment_assignment.csv",
    }
    dim_counts = {}
    for src_name, dst_name in dim_map.items():
        ddf = pd.read_csv(SOURCE_FILES[src_name])
        ddf.to_csv(CLEANED_DIR / dst_name, index=False)
        dim_counts[dst_name] = int(len(ddf))

    # Write reconciliation.csv
    recon_rows = [
        {"stage": "1. Raw orders loaded", "rows_entering": n_raw, "rows_affected": 0, "rows_removed": 0, "rows_remaining": n_raw, "notes": "Source orders.csv"},
        {"stage": "2. Normalize city labels", "rows_entering": n_raw, "rows_affected": n_city_changed, "rows_removed": 0, "rows_remaining": n_raw, "notes": "13 raw labels -> 4 canonical cities; city_raw preserved"},
        {"stage": "3. Normalize timestamps (UTC->IST)", "rows_entering": n_raw, "rows_affected": n_utc_converted, "rows_removed": 0, "rows_remaining": n_raw, "notes": "legacy_pos Z->+05:30; app naive treated as IST; created_at_raw preserved"},
        {"stage": "4. Deduplicate by order_id", "rows_entering": n_raw, "rows_affected": n_dup_excess, "rows_removed": n_dup_excess, "rows_remaining": n_after_dedup, "notes": "Prefer app over legacy_pos, then earliest row; 0 conflicting groups"},
        {"stage": "5. Exclude unique test orders", "rows_entering": n_after_dedup, "rows_affected": n_test_unique, "rows_removed": n_test_unique, "rows_remaining": n_non_test, "notes": "is_test=True saved to excluded_test_orders.csv"},
        {"stage": "6. Separate refund rows", "rows_entering": n_non_test, "rows_affected": len(fact_refunds), "rows_removed": len(fact_refunds), "rows_remaining": n_non_test - len(fact_refunds), "notes": "status=REFUNDED saved to fact_refunds.csv"},
        {"stage": "7. Separate cancelled rows", "rows_entering": n_non_test - len(fact_refunds), "rows_affected": len(cancelled_orders), "rows_removed": len(cancelled_orders), "rows_remaining": len(fact_orders), "notes": "status=CANCELLED saved to cancelled_orders.csv"},
        {"stage": "FINAL. Delivered orders (fact_orders)", "rows_entering": len(fact_orders), "rows_affected": 0, "rows_removed": 0, "rows_remaining": len(fact_orders), "notes": f"Equation check: {n_raw} = {n_dup_excess} + {n_test_unique} + {len(fact_orders)} + {len(fact_refunds)} + {len(cancelled_orders)} (diff=0)"},
    ]
    pd.DataFrame(recon_rows).to_csv(AUDIT_DIR / "reconciliation.csv", index=False)

    # Write data_quality_audit.csv
    dq_audit_rows = [
        {"issue_id": "DQ-01", "issue": "Duplicate order records", "raw_rows_checked": n_raw, "rows_affected": n_dup_total_rows, "rows_changed": 0, "rows_removed_or_isolated": n_dup_excess, "rows_remaining": n_after_dedup, "treatment": "Deterministic deduplication (app > legacy_pos, then earliest row)", "severity": "High"},
        {"issue_id": "DQ-02", "issue": "Non-canonical city labels", "raw_rows_checked": n_raw, "rows_affected": n_city_changed, "rows_changed": n_city_changed, "rows_removed_or_isolated": 0, "rows_remaining": n_raw, "treatment": "Strip/lowercase explicit map to 4 canonical cities; retain city_raw", "severity": "Medium"},
        {"issue_id": "DQ-03", "issue": "Mixed UTC/IST timestamps", "raw_rows_checked": n_raw, "rows_affected": n_utc_converted, "rows_changed": n_utc_converted, "rows_removed_or_isolated": 0, "rows_remaining": n_raw, "treatment": "Convert legacy_pos (trailing Z) from UTC to IST (+05:30); retain created_at_raw", "severity": "Critical"},
        {"issue_id": "DQ-04", "issue": "Refund rows mixed with orders", "raw_rows_checked": n_non_test, "rows_affected": len(fact_refunds), "rows_changed": 0, "rows_removed_or_isolated": len(fact_refunds), "rows_remaining": len(fact_orders) + len(cancelled_orders), "treatment": "Separate into fact_refunds.csv linked via original_order_id", "severity": "High"},
        {"issue_id": "DQ-05", "issue": "Cancelled orders mixed with delivered", "raw_rows_checked": n_non_test, "rows_affected": len(cancelled_orders), "rows_changed": 0, "rows_removed_or_isolated": len(cancelled_orders), "rows_remaining": len(fact_orders), "treatment": "Separate into cancelled_orders.csv", "severity": "Medium"},
        {"issue_id": "DQ-06", "issue": "Test/QA traffic (is_test=True)", "raw_rows_checked": n_after_dedup, "rows_affected": n_test_unique, "rows_changed": 0, "rows_removed_or_isolated": n_test_unique, "rows_remaining": n_non_test, "treatment": "Exclude from analytical facts; preserve in excluded_test_orders.csv", "severity": "Medium"},
        {"issue_id": "DQ-07", "issue": "Conditional NULL delivered_minutes", "raw_rows_checked": n_raw, "rows_affected": int(raw_orders["delivered_minutes"].isna().sum()), "rows_changed": 0, "rows_removed_or_isolated": 0, "rows_remaining": n_raw, "treatment": "Retain NULL for CANCELLED/REFUNDED; never impute 0", "severity": "Low"},
        {"issue_id": "DQ-08", "issue": "Optional NULL promo_code", "raw_rows_checked": n_raw, "rows_affected": int(raw_orders["promo_code"].isna().sum()), "rows_changed": 0, "rows_removed_or_isolated": 0, "rows_remaining": n_raw, "treatment": "Retain NULL; interpret as no promotion (100% discount=0 cross-check)", "severity": "Low"},
    ]
    pd.DataFrame(dq_audit_rows).to_csv(AUDIT_DIR / "data_quality_audit.csv", index=False)

    run_end = dt.datetime.now(dt.timezone.utc).isoformat()
    run_summary = {
        "run_started_utc": run_start,
        "run_completed_utc": run_end,
        "status": "SUCCESS",
        "inputs": {
            k: {"filename": p.name, "bytes": p.stat().st_size, "sha256": sha256_file(p)}
            for k, p in SOURCE_FILES.items()
        },
        "counts": {
            "raw_orders": n_raw,
            "city_rows_standardized": n_city_changed,
            "utc_timestamps_converted": n_utc_converted,
            "duplicate_order_ids": n_dup_ids,
            "duplicate_excess_rows_removed": n_dup_excess,
            "after_deduplication": n_after_dedup,
            "unique_test_orders_excluded": n_test_unique,
            "non_test_deduplicated": n_non_test,
            "fact_orders_delivered": int(len(fact_orders)),
            "fact_refunds": int(len(fact_refunds)),
            "cancelled_orders": int(len(cancelled_orders)),
            "reconciliation_difference": int(n_raw - reconciled_sum),
            "dimensions": dim_counts,
        },
        "timestamp_range_ist": {
            "min": str(orders["created_at_ist"].min()),
            "max": str(orders["created_at_ist"].max()),
        },
        "conflicting_duplicate_columns": conflict_cols,
    }
    with open(AUDIT_DIR / "run_summary.json", "w") as f:
        json.dump(run_summary, f, indent=2)

    print(f"[02_data_cleaning] SUCCESS | raw={n_raw:,} -> dedup={n_after_dedup:,} -> non_test={n_non_test:,} -> delivered={len(fact_orders):,}, refunds={len(fact_refunds):,}, cancelled={len(cancelled_orders):,}, test={n_test_unique:,}, dup_removed={n_dup_excess:,}")
    return run_summary


if __name__ == "__main__":
    run_cleaning()
