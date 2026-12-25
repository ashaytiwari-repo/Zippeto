"""Independent timestamp, timezone convention, ordering, and night/day impact audit."""
import json
import pandas as pd
import numpy as np
from config import SOURCE_FILES, CLEANED_DIR, AUDIT_DIR, UTC_TO_IST_MINUTES, LAUNCH_TS_IST, CUTOFF_TS_IST, NIGHT_HOURS


def run_timestamp_validation():
    raw = pd.read_csv(SOURCE_FILES["orders"], dtype={"created_at": str, "source_system": str})
    raw["has_z"] = raw["created_at"].str.endswith("Z")

    # 1. Source system vs trailing Z crosstab
    src_z_ct = pd.crosstab(raw["source_system"], raw["has_z"]).to_dict()
    legacy_mask = raw["source_system"] == "legacy_pos"
    app_mask = raw["source_system"] == "app"

    # Verify parsing patterns & timezone format strings
    legacy_has_t = bool(raw.loc[legacy_mask, "created_at"].str.contains("T").all())
    app_has_t = bool(raw.loc[app_mask, "created_at"].str.contains("T").any())
    legacy_has_z_all = bool(raw.loc[legacy_mask, "has_z"].all())
    app_has_z_any = bool(raw.loc[app_mask, "has_z"].any())

    # Convert to IST
    utc_dt = pd.to_datetime(raw.loc[legacy_mask, "created_at"], utc=True).dt.tz_convert(None)
    ist_dt = pd.Series(pd.NaT, index=raw.index, dtype="datetime64[ns]")
    ist_dt.loc[legacy_mask] = utc_dt + pd.Timedelta(minutes=UTC_TO_IST_MINUTES)
    ist_dt.loc[app_mask] = pd.to_datetime(raw.loc[app_mask, "created_at"])

    # 2. Boundary minutes for raw UTC legacy_pos rows
    raw_utc_df = pd.DataFrame({"created_at": raw.loc[legacy_mask, "created_at"], "utc_dt": utc_dt, "ist_dt": ist_dt.loc[legacy_mask]})
    raw_utc_df["hhmm"] = raw_utc_df["utc_dt"].dt.strftime("%H:%M")
    boundary_minutes = ["23:59", "00:00", "18:29", "18:30"]
    boundary_stats = {}
    for bm in boundary_minutes:
        sub = raw_utc_df[raw_utc_df["hhmm"] == bm].sort_values("utc_dt")
        boundary_stats[bm] = {
            "count": int(len(sub)),
            "example_utc": sub["created_at"].iloc[0] if len(sub) else None,
            "example_ist": sub["ist_dt"].iloc[0].strftime("%Y-%m-%d %H:%M:%S") if len(sub) else None,
            "is_night_ist": bool(sub["ist_dt"].iloc[0].hour in NIGHT_HOURS) if len(sub) else None,
            "contains_report_example": None,
        }

    # Verify specific examples from the supplied M1 report
    report_examples = {
        "23:59": "2026-09-19T23:59:53Z",
        "00:00": "2026-08-07T00:00:40Z",
        "18:29": "2026-10-20T18:29:37Z",
        "18:30": "2026-10-22T18:30:08Z",
    }
    for bm, ex in report_examples.items():
        boundary_stats[bm]["contains_report_example"] = bool((raw_utc_df["created_at"] == ex).any())

    # 3. Check hour distribution of app vs legacy_pos (raw wall-clock vs normalized IST!)
    raw_app_hours = pd.to_datetime(raw.loc[app_mask, "created_at"]).dt.hour.value_counts().sort_index().to_dict()
    raw_legacy_hours = utc_dt.dt.hour.value_counts().sort_index().to_dict()
    norm_legacy_ist_hours = ist_dt.loc[legacy_mask].dt.hour.value_counts().sort_index().to_dict()

    # Check correlation between app normalized hour profile and legacy UTC vs legacy IST hour profiles
    hours = list(range(24))
    app_vec = np.array([raw_app_hours.get(h, 0) for h in hours], dtype=float)
    leg_utc_vec = np.array([raw_legacy_hours.get(h, 0) for h in hours], dtype=float)
    leg_ist_vec = np.array([norm_legacy_ist_hours.get(h, 0) for h in hours], dtype=float)
    corr_raw_utc = float(np.corrcoef(app_vec, leg_utc_vec)[0, 1])
    corr_norm_ist = float(np.corrcoef(app_vec, leg_ist_vec)[0, 1])

    # Check min/max timestamps overall (raw and cleaned)
    fact_orders = pd.read_csv(CLEANED_DIR / "fact_orders.csv")
    fact_refunds = pd.read_csv(CLEANED_DIR / "fact_refunds.csv")
    cancelled = pd.read_csv(CLEANED_DIR / "cancelled_orders.csv")

    fact_orders["ist_dt"] = pd.to_datetime(fact_orders["created_at_ist"])
    fact_orders["raw_wall_dt"] = pd.to_datetime(
        fact_orders["created_at_raw"].str.replace("Z", "", regex=False).str.replace("T", " ", regex=False)
    )

    launch_dt = pd.Timestamp(LAUNCH_TS_IST)
    cutoff_dt = pd.Timestamp(CUTOFF_TS_IST)

    # 4. Night/Day misclassification impact on CONSTANT post-launch delivered cohort
    pl = fact_orders[fact_orders["ist_dt"] >= launch_dt].copy()
    pl["true_night"] = pl["ist_dt"].dt.hour.isin(NIGHT_HOURS)
    pl["wrong_night"] = pl["raw_wall_dt"].dt.hour.isin(NIGHT_HOURS)

    true_night_cnt = int(pl["true_night"].sum())
    wrong_night_cnt = int(pl["wrong_night"].sum())
    true_night_to_day = int((pl["true_night"] & (~pl["wrong_night"])).sum())
    true_day_to_night = int(((~pl["true_night"]) & pl["wrong_night"]).sum())

    # 5. Also compute impact if launch filter itself were run on wrong raw wall clock
    pl_wrong_cohort = fact_orders[fact_orders["raw_wall_dt"] >= launch_dt]
    pl_wrong_cohort_night = int(pl_wrong_cohort["raw_wall_dt"].dt.hour.isin(NIGHT_HOURS).sum())

    # 6. Refund timestamp minus original order timestamp
    ref_join = fact_refunds.merge(
        fact_orders[["order_id", "created_at_ist", "is_night_ist", "is_post_launch", "gmv", "city"]],
        left_on="original_order_id",
        right_on="order_id",
        how="left",
        suffixes=("_ref", "_orig"),
    )
    ref_join["diff_hours"] = (
        pd.to_datetime(ref_join["created_at_ist_ref"]) - pd.to_datetime(ref_join["created_at_ist_orig"])
    ).dt.total_seconds() / 3600.0
    ref_earlier_than_orig = int((ref_join["diff_hours"] < 0).sum())
    ref_diff_unique_hours = sorted(ref_join["diff_hours"].round(6).unique().tolist())

    # 7. Post-cutoff checks (after 2026-11-23 00:00:00 IST)
    post_cutoff_delivered = int((fact_orders["ist_dt"] >= cutoff_dt).sum())
    post_cutoff_cancelled = int((pd.to_datetime(cancelled["created_at_ist"]) >= cutoff_dt).sum())
    post_cutoff_refunds = int((pd.to_datetime(fact_refunds["created_at_ist"]) >= cutoff_dt).sum())

    # 8. Pre-launch night orders
    pre_launch_night_deliv = int(((fact_orders["ist_dt"] < launch_dt) & fact_orders["is_night_ist"]).sum())
    pre_launch_night_cancel = int(((pd.to_datetime(cancelled["created_at_ist"]) < launch_dt) & cancelled["is_night_ist"]).sum())

    # Also check raw hour distribution in IST overall (pre-launch vs post-launch delivered)
    pre_launch_hours = fact_orders.loc[fact_orders["ist_dt"] < launch_dt, "ist_dt"].dt.hour.value_counts().sort_index().to_dict()
    post_launch_hours = pl["ist_dt"].dt.hour.value_counts().sort_index().to_dict()

    # Check raw min/max for app vs legacy_pos
    summary = {
        "source_vs_z_crosstab": {str(k): {str(kk): int(vv) for kk, vv in v.items()} for k, v in src_z_ct.items()},
        "legacy_pos_all_have_z": legacy_has_z_all,
        "legacy_pos_all_have_T": legacy_has_t,
        "app_any_have_z": app_has_z_any,
        "app_any_have_T": app_has_t,
        "raw_orders_ist_min": ist_dt.min().strftime("%Y-%m-%d %H:%M:%S"),
        "raw_orders_ist_max": ist_dt.max().strftime("%Y-%m-%d %H:%M:%S"),
        "app_raw_min": str(pd.to_datetime(raw.loc[app_mask, "created_at"]).min()),
        "app_raw_max": str(pd.to_datetime(raw.loc[app_mask, "created_at"]).max()),
        "legacy_utc_min": str(utc_dt.min()),
        "legacy_utc_max": str(utc_dt.max()),
        "hourly_profile_correlation_app_vs_legacy_raw_utc": round(corr_raw_utc, 6),
        "hourly_profile_correlation_app_vs_legacy_converted_ist": round(corr_norm_ist, 6),
        "raw_app_hours": {str(k): int(v) for k, v in raw_app_hours.items()},
        "raw_legacy_utc_hours": {str(k): int(v) for k, v in raw_legacy_hours.items()},
        "norm_legacy_ist_hours": {str(k): int(v) for k, v in norm_legacy_ist_hours.items()},
        "boundary_minutes": boundary_stats,
        "post_launch_cohort": {
            "delivered_orders": int(len(pl)),
            "true_night_orders": true_night_cnt,
            "true_night_pct": round(100.0 * true_night_cnt / len(pl), 4),
            "wrong_utc_as_ist_night_orders": wrong_night_cnt,
            "wrong_utc_as_ist_night_pct": round(100.0 * wrong_night_cnt / len(pl), 4),
            "true_night_labelled_day": true_night_to_day,
            "true_day_labelled_night": true_day_to_night,
            "unfiltered_wrong_cohort_count": int(len(pl_wrong_cohort)),
            "unfiltered_wrong_cohort_night_count": pl_wrong_cohort_night,
        },
        "refund_timing": {
            "refund_earlier_than_original": ref_earlier_than_orig,
            "diff_hours_unique": [float(x) for x in ref_diff_unique_hours],
        },
        "cutoff_checks": {
            "cutoff_ist": CUTOFF_TS_IST,
            "post_cutoff_delivered": post_cutoff_delivered,
            "post_cutoff_cancelled": post_cutoff_cancelled,
            "post_cutoff_refund_events": post_cutoff_refunds,
        },
        "pre_launch_night_orders": {
            "delivered": pre_launch_night_deliv,
            "cancelled": pre_launch_night_cancel,
        },
        "pre_launch_delivered_hours": {str(k): int(v) for k, v in pre_launch_hours.items()},
        "post_launch_delivered_hours": {str(k): int(v) for k, v in post_launch_hours.items()},
    }

    with open(AUDIT_DIR / "timestamp_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"[04_timestamp_validation] IST range: {summary['raw_orders_ist_min']} to {summary['raw_orders_ist_max']} | corr(app,leg_utc)={corr_raw_utc:.4f} vs corr(app,leg_ist)={corr_norm_ist:.4f} | PL night={true_night_cnt:,} ({summary['post_launch_cohort']['true_night_pct']:.2f}%) vs wrong={wrong_night_cnt:,} ({summary['post_launch_cohort']['wrong_utc_as_ist_night_pct']:.2f}%)")
    return summary


if __name__ == "__main__":
    run_timestamp_validation()
