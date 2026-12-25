"""Independent duplicate order validation and GMV impact audit."""
import json
import pandas as pd
import numpy as np
from config import SOURCE_FILES, AUDIT_DIR, CITY_MAP, DUP_COMPARE_COLS, UTC_TO_IST_MINUTES, SOURCE_PRECEDENCE


def run_duplicate_validation():
    df = pd.read_csv(SOURCE_FILES["orders"], dtype={"city": str, "promo_code": str}, keep_default_na=True)
    df["city_raw"] = pd.read_csv(SOURCE_FILES["orders"], usecols=["city"], dtype={"city": str}, keep_default_na=False)["city"]
    df["city"] = df["city_raw"].str.strip().str.lower().map(CITY_MAP)
    df["created_at_raw"] = df["created_at"].astype(str)
    df["promo_code_norm"] = df["promo_code"].fillna("")

    legacy_mask = df["source_system"] == "legacy_pos"
    ist = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    ist.loc[legacy_mask] = (
        pd.to_datetime(df.loc[legacy_mask, "created_at_raw"], utc=True).dt.tz_convert(None)
        + pd.Timedelta(minutes=UTC_TO_IST_MINUTES)
    )
    ist.loc[~legacy_mask] = pd.to_datetime(df.loc[~legacy_mask, "created_at_raw"])
    df["created_at_ist_dt"] = ist
    df["created_at_ist"] = ist.dt.strftime("%Y-%m-%d %H:%M:%S")

    # Exact duplicate rows across all raw columns
    exact_dup_excess = int(df.duplicated(subset=[
        "order_id", "customer_id", "store_id", "rider_id", "city_raw",
        "created_at_raw", "source_system", "status", "gmv", "discount",
        "delivery_fee", "promo_code_norm", "promised_minutes", "delivered_minutes", "is_test"
    ], keep="first").sum())

    # All order_ids appearing more than once
    id_counts = df["order_id"].value_counts()
    dup_ids = id_counts[id_counts > 1]
    group_size_dist = id_counts[id_counts > 1].value_counts().to_dict()

    dup_df = df[df["order_id"].isin(dup_ids.index)].copy()
    dup_df["_src_rank"] = dup_df["source_system"].map(SOURCE_PRECEDENCE)
    dup_df = dup_df.sort_values(["order_id", "_src_rank"])

    audit_rows = []
    cross_sys_raw_diffs = []
    for oid, g in dup_df.groupby("order_id", sort=True):
        sources = sorted(g["source_system"].unique().tolist())
        raw_cities = g["city_raw"].unique().tolist()
        raw_times = g["created_at_raw"].unique().tolist()
        status = g["status"].iloc[0]
        is_test = bool(g["is_test"].iloc[0])
        gmv = float(g["gmv"].iloc[0])
        canonical_src = g["source_system"].iloc[0]

        # Check conflict across normalized business attributes
        conflicts = []
        for col in DUP_COMPARE_COLS:
            vals = g[col]
            if col in ("gmv", "discount", "delivery_fee"):
                vals = vals.round(2)
            if vals.nunique(dropna=False) > 1:
                conflicts.append(col)

        # Classify duplicate category
        if len(sources) > 1:
            dup_type = "cross_system_app_legacy"
            # Compute raw wall-clock difference: app naive - legacy naive
            app_row = g[g["source_system"] == "app"].iloc[0]
            leg_row = g[g["source_system"] == "legacy_pos"].iloc[0]
            app_wall = pd.Timestamp(app_row["created_at_raw"])
            leg_wall = pd.Timestamp(leg_row["created_at_raw"].replace("Z", "").replace("T", " "))
            diff_min = (app_wall - leg_wall).total_seconds() / 60.0
            cross_sys_raw_diffs.append(diff_min)
        elif len(raw_cities) > 1:
            dup_type = "same_system_city_variant"
        elif len(raw_times) == 1 and len(raw_cities) == 1 and len(conflicts) == 0:
            dup_type = "exact_duplicate"
        else:
            dup_type = "other_same_system_variant"

        # Also flag if cross-system copy ALSO differs in raw city spelling
        also_city_diff = len(sources) > 1 and len(raw_cities) > 1

        audit_rows.append({
            "order_id": oid,
            "row_count": int(len(g)),
            "excess_rows": int(len(g) - 1),
            "duplicate_type": dup_type,
            "cross_system_also_city_diff": bool(also_city_diff),
            "sources": "+".join(sources),
            "canonical_source": canonical_src,
            "status": status,
            "is_test": is_test,
            "gmv": round(gmv, 2),
            "raw_cities": "|".join(sorted(set(raw_cities))),
            "canonical_city": g["city"].iloc[0],
            "conflict_fields": "|".join(conflicts),
        })

    audit_df = pd.DataFrame(audit_rows)
    audit_df.to_csv(AUDIT_DIR / "duplicate_audit.csv", index=False)

    # Crosstab by duplicate_type x status
    ct = pd.crosstab(audit_df["duplicate_type"], audit_df["status"], values=audit_df["excess_rows"], aggfunc="sum", margins=True).fillna(0).astype(int)
    cross_diffs_arr = np.array(cross_sys_raw_diffs) if cross_sys_raw_diffs else np.array([])

    # Test duplicates
    test_dups = audit_df[audit_df["is_test"]]
    non_test_deliv_dups = audit_df[(~audit_df["is_test"]) & (audit_df["status"] == "DELIVERED")]
    non_test_ref_dups = audit_df[(~audit_df["is_test"]) & (audit_df["status"] == "REFUNDED")]

    # Cross-system city diffs count
    cross_city_diff_count = int(audit_df["cross_system_also_city_diff"].sum())

    summary = {
        "total_raw_rows": int(len(df)),
        "distinct_order_ids": int(df["order_id"].nunique()),
        "repeated_order_ids": int(len(dup_ids)),
        "rows_in_repeated_groups": int(len(dup_df)),
        "total_excess_rows": int(audit_df["excess_rows"].sum()),
        "group_size_distribution": {str(k): int(v) for k, v in group_size_dist.items()},
        "exact_duplicate_excess_rows_raw": exact_dup_excess,
        "by_type_and_status": ct.to_dict(),
        "by_type_totals": {k: int(v) for k, v in audit_df.groupby("duplicate_type")["excess_rows"].sum().items()},
        "by_status_totals": {k: int(v) for k, v in audit_df.groupby("status")["excess_rows"].sum().items()},
        "conflicting_groups_count": int((audit_df["conflict_fields"] != "").sum()),
        "cross_system_count": int(len(cross_diffs_arr)),
        "cross_system_also_city_diff": cross_city_diff_count,
        "cross_system_raw_diff_min_unique": [float(x) for x in sorted(set(cross_diffs_arr.tolist()))],
        "test_dup_excess_total": int(test_dups["excess_rows"].sum()),
        "test_dup_by_status": {k: int(v) for k, v in test_dups.groupby("status")["excess_rows"].sum().items()},
        "non_test_delivered_dup_excess": int(non_test_deliv_dups["excess_rows"].sum()),
        "non_test_delivered_dup_gmv": round(float(non_test_deliv_dups["gmv"].sum()), 2),
        "non_test_refund_dup_excess": int(non_test_ref_dups["excess_rows"].sum()),
        "non_test_refund_dup_gmv_abs": round(float(non_test_ref_dups["gmv"].abs().sum()), 2),
    }

    with open(AUDIT_DIR / "duplicate_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"[03_duplicate_validation] repeated_ids={summary['repeated_order_ids']:,}, exact_excess={exact_dup_excess:,}, conflicts={summary['conflicting_groups_count']}, non_test_deliv_gmv_inflation=₹{summary['non_test_delivered_dup_gmv']:,.2f}, cross_sys_also_city_diff={cross_city_diff_count}")
    return audit_df, summary


if __name__ == "__main__":
    run_duplicate_validation()
