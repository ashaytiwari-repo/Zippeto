"""Independent business-rule, missing-value, refund, test-data, and outlier validation."""
import json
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
    NIGHT_HOURS,
    LAUNCH_TS_IST,
)


def outlier_summary(series: pd.Series, name: str) -> dict:
    s = series.dropna()
    q1 = float(s.quantile(0.25))
    q3 = float(s.quantile(0.75))
    iqr = q3 - q1
    lo = q1 - 1.5 * iqr
    hi = q3 + 1.5 * iqr
    below = int((s < lo).sum())
    above = int((s > hi).sum())
    return {
        "field": name,
        "count": int(len(s)),
        "min": round(float(s.min()), 2),
        "p01": round(float(s.quantile(0.01)), 2),
        "p05": round(float(s.quantile(0.05)), 2),
        "p25": round(q1, 2),
        "median": round(float(s.median()), 2),
        "mean": round(float(s.mean()), 2),
        "p75": round(q3, 2),
        "p95": round(float(s.quantile(0.95)), 2),
        "p99": round(float(s.quantile(0.99)), 2),
        "max": round(float(s.max()), 2),
        "iqr_lower": round(lo, 2),
        "iqr_upper": round(hi, 2),
        "count_below_iqr": below,
        "count_above_iqr": above,
        "pct_outside_iqr": round(100.0 * (below + above) / len(s), 4),
    }


def run_business_rule_validation():
    raw = pd.read_csv(SOURCE_FILES["orders"], dtype={"city": str, "promo_code": str}, keep_default_na=True)
    raw["city_raw"] = pd.read_csv(SOURCE_FILES["orders"], usecols=["city"], dtype={"city": str}, keep_default_na=False)["city"]
    raw["city_norm"] = raw["city_raw"].str.strip().str.lower().map(CITY_MAP)

    fact_orders = pd.read_csv(CLEANED_DIR / "fact_orders.csv", dtype={"promo_code": str})
    fact_refunds = pd.read_csv(CLEANED_DIR / "fact_refunds.csv", dtype={"promo_code": str})
    cancelled = pd.read_csv(CLEANED_DIR / "cancelled_orders.csv", dtype={"promo_code": str})
    excluded_test = pd.read_csv(CLEANED_DIR / "excluded_test_orders.csv", dtype={"promo_code": str})
    stores = pd.read_csv(CLEANED_DIR / "dim_stores.csv")

    # --- 1. Raw Field-Level Validity Rules ---
    status_invalid = int((~raw["status"].isin(VALID_STATUSES)).sum())
    source_invalid = int((~raw["source_system"].isin(VALID_SOURCE_SYSTEMS)).sum())
    city_unmapped = int(raw["city_norm"].isna().sum())

    deliv_canc = raw["status"].isin(["DELIVERED", "CANCELLED"])
    gmv_sign_fail_deliv_canc = int((raw.loc[deliv_canc, "gmv"] <= 0).sum())
    gmv_sign_fail_refund = int((raw.loc[raw["status"] == "REFUNDED", "gmv"] >= 0).sum())
    discount_neg = int((raw["discount"] < 0).sum())
    discount_gt_gmv_deliv_canc = int((raw.loc[deliv_canc, "discount"] > raw.loc[deliv_canc, "gmv"]).sum())
    fee_neg = int((raw["delivery_fee"] < 0).sum())
    promised_nonpos = int((raw["promised_minutes"] <= 0).sum())
    deliv_min_neg = int((raw["delivered_minutes"].dropna() < 0).sum())
    deliv_min_zero = int((raw["delivered_minutes"].dropna() == 0).sum())

    deliv_null_dm = int(raw.loc[raw["status"] == "DELIVERED", "delivered_minutes"].isna().sum())
    canc_nonnull_dm = int(raw.loc[raw["status"] == "CANCELLED", "delivered_minutes"].notna().sum())
    ref_nonnull_dm = int(raw.loc[raw["status"] == "REFUNDED", "delivered_minutes"].notna().sum())

    # --- 2. Promo Code vs Discount Cross-Check ---
    promo_null_mask = raw["promo_code"].isna()
    null_promo_pos_disc = int((raw.loc[promo_null_mask, "discount"] != 0).sum())
    nonnull_promo_zero_disc = int((raw.loc[~promo_null_mask, "discount"] <= 0).sum())
    promo_breakdown = {}
    for code, g in raw.assign(pc=raw["promo_code"].fillna("<NULL>")).groupby("pc"):
        # Compute discount % of gmv for delivered/cancelled
        g_pos = g[g["gmv"] > 0]
        pct = (g_pos["discount"] / g_pos["gmv"] * 100.0) if len(g_pos) else pd.Series(dtype=float)
        promo_breakdown[code] = {
            "raw_rows": int(len(g)),
            "discount_min": round(float(g["discount"].min()), 2),
            "discount_max": round(float(g["discount"].max()), 2),
            "discount_mean": round(float(g["discount"].mean()), 2),
            "discount_pct_min": round(float(pct.min()), 2) if len(pct) else None,
            "discount_pct_max": round(float(pct.max()), 2) if len(pct) else None,
            "discount_pct_median": round(float(pct.median()), 2) if len(pct) else None,
            "statuses": {k: int(v) for k, v in g["status"].value_counts().items()},
            "is_test_true": int(g["is_test"].sum()),
        }

    # --- 3. Test Order Forensics (raw & deduplicated) ---
    raw_test = raw[raw["is_test"].astype(bool)]
    raw_test_by_status = {k: int(v) for k, v in raw_test["status"].value_counts().items()}
    dedup_test_by_status = {k: int(v) for k, v in excluded_test["status"].value_counts().items()}
    test_customer_ids = excluded_test["customer_id"].value_counts().to_dict()
    test_prefix_t = bool(excluded_test["order_id"].str.startswith("T").all())
    non_test_prefix_t = int(pd.concat([fact_orders, fact_refunds, cancelled])["order_id"].str.startswith("T").sum())
    test_gmv_unique = sorted(excluded_test["gmv"].unique().tolist())
    test_delivered_gmv = round(float(excluded_test.loc[excluded_test["status"] == "DELIVERED", "gmv"].sum()), 2)
    test_cancelled_gmv = round(float(excluded_test.loc[excluded_test["status"] == "CANCELLED", "gmv"].sum()), 2)

    # --- 4. Refund Business-Rule Deep Dive ---
    ref_merged = fact_refunds.merge(
        fact_orders[["order_id", "customer_id", "store_id", "rider_id", "city", "gmv", "discount", "delivery_fee", "promo_code", "is_night_ist", "is_post_launch", "created_at_ist"]],
        left_on="original_order_id",
        right_on="order_id",
        how="left",
        suffixes=("_ref", "_orig"),
    )
    refunds_without_orig = int(ref_merged["order_id_orig"].isna().sum())
    dup_orig_in_refunds = int(fact_refunds["original_order_id"].duplicated().sum())
    ref_merged["ref_abs"] = ref_merged["gmv_ref"].abs()
    ref_merged["ref_ratio"] = ref_merged["ref_abs"] / ref_merged["gmv_orig"]

    refund_gt_orig = int((ref_merged["ref_abs"] > ref_merged["gmv_orig"] + 1e-6).sum())
    full_refunds_exact = int(((ref_merged["ref_abs"] - ref_merged["gmv_orig"]).abs() < 1e-6).sum())
    refund_cust_mismatch = int((ref_merged["customer_id_ref"] != ref_merged["customer_id_orig"]).sum())
    refund_store_mismatch = int((ref_merged["store_id_ref"] != ref_merged["store_id_orig"]).sum())
    refund_rider_mismatch = int((ref_merged["rider_id_ref"] != ref_merged["rider_id_orig"]).sum())
    refund_city_mismatch = int((ref_merged["city_ref"] != ref_merged["city_orig"]).sum())
    refund_total_abs = round(float(fact_refunds["gmv"].abs().sum()), 2)

    # Refund-GMV rate: post-launch original cohort (correct vs refund-event time)
    pl_orders = fact_orders[fact_orders["is_post_launch"]].copy()
    pl_gmv_night = float(pl_orders.loc[pl_orders["is_night_ist"], "gmv"].sum())
    pl_gmv_day = float(pl_orders.loc[~pl_orders["is_night_ist"], "gmv"].sum())

    pl_refs = ref_merged[ref_merged["is_post_launch_orig"] == True].copy()
    ref_orig_night = float(pl_refs.loc[pl_refs["is_night_ist_orig"] == True, "ref_abs"].sum())
    ref_orig_day = float(pl_refs.loc[pl_refs["is_night_ist_orig"] == False, "ref_abs"].sum())
    ref_evt_night = float(pl_refs.loc[pl_refs["is_night_ist_ref"] == True, "ref_abs"].sum())
    ref_evt_day = float(pl_refs.loc[pl_refs["is_night_ist_ref"] == False, "ref_abs"].sum())

    # Check if any refund of a pre-launch order landed post-launch
    pre_refs_landing_post = int(((ref_merged["is_post_launch_orig"] == False) & (ref_merged["is_post_launch_ref"] == True)).sum())

    # Refund ratio buckets
    ref_ratio_min = round(float(ref_merged["ref_ratio"].min()), 6)
    ref_ratio_max = round(float(ref_merged["ref_ratio"].max()), 6)
    ref_ratio_median = round(float(ref_merged["ref_ratio"].median()), 6)
    ref_ratio_mean = round(float(ref_merged["ref_ratio"].mean()), 6)
    def _bucket_ratio(r):
        if r >= 1.0 - 1e-9:
            return "100% (Full)"
        elif r > 0.8:
            return "80% to <100%"
        elif r > 0.6:
            return "60% to 80%"
        elif r > 0.4:
            return "40% to 60%"
        elif r > 0.2:
            return "20% to 40%"
        else:
            return "<=20%"
    bucket_order = ["<=20%", "20% to 40%", "40% to 60%", "60% to 80%", "80% to <100%", "100% (Full)"]
    vc = ref_merged["ref_ratio"].map(_bucket_ratio).value_counts()
    ref_ratio_dist = {b: int(vc.get(b, 0)) for b in bucket_order}

    # --- 5. Store night_enabled checks ---
    fo_store = fact_orders.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
    co_store = cancelled.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
    night_non_enabled_deliv = int((fo_store["is_night_ist"] & (~fo_store["night_enabled"])).sum())
    night_non_enabled_cancel = int((co_store["is_night_ist"] & (~co_store["night_enabled"])).sum())

    # --- 6. Delivery duration & on-time & GMV summary ---
    delivered_gmv_all = round(float(fact_orders["gmv"].sum()), 2)
    net_gmv_all = round(delivered_gmv_all - refund_total_abs, 2)
    pl_orders_total_gmv = round(float(pl_orders["gmv"].sum()), 2)

    outliers = [
        outlier_summary(fact_orders["gmv"], "fact_orders.gmv"),
        outlier_summary(fact_orders["discount"], "fact_orders.discount"),
        outlier_summary(fact_orders["delivery_fee"], "fact_orders.delivery_fee"),
        outlier_summary(fact_orders["delivered_minutes"], "fact_orders.delivered_minutes"),
        outlier_summary(fact_refunds["gmv"].abs(), "fact_refunds.abs_gmv"),
        outlier_summary(ref_merged["ref_ratio"] * 100.0, "fact_refunds.refund_pct_of_orig_gmv"),
    ]

    # Check discount=75 cap / delivery_fee unique values
    fee_unique_counts = {str(k): int(v) for k, v in fact_orders["delivery_fee"].value_counts().sort_index().items()}
    discount_at_cap_75 = int((fact_orders["discount"] == 75.0).sum())
    delivered_min_max_by_promised = {
        str(k): {"min": int(g.min()), "median": float(g.median()), "p95": float(g.quantile(0.95)), "max": int(g.max()), "count": int(len(g)), "on_time_pct": round(100.0 * (g <= k).mean(), 2)}
        for k, g in fact_orders.groupby("promised_minutes")["delivered_minutes"]
    }

    # Check promo code NIGHT15 usage (night vs day, pre- vs post-launch)
    night15_df = fact_orders[fact_orders["promo_code"] == "NIGHT15"]
    night15_in_night_pct = round(100.0 * night15_df["is_night_ist"].mean(), 2) if len(night15_df) else 0.0
    night15_post_launch_pct = round(100.0 * night15_df["is_post_launch"].mean(), 2) if len(night15_df) else 0.0

    # Check city distribution in cleaned fact_orders
    city_gmv = (
        fact_orders.groupby("city", as_index=False)
        .agg(delivered_orders=("order_id", "count"), gross_gmv=("gmv", "sum"))
    )
    pl_city_gross = pl_orders.groupby("city")["gmv"].sum().to_dict()
    pl_city_ref = pl_refs.groupby("city_orig")["ref_abs"].sum().to_dict()
    pl_city_net = {c: round(float(pl_city_gross.get(c, 0) - pl_city_ref.get(c, 0)), 2) for c in CANONICAL_CITIES}

    summary = {
        "raw_validity_failures": {
            "status_invalid": status_invalid,
            "source_invalid": source_invalid,
            "city_unmapped": city_unmapped,
            "gmv_sign_fail_delivered_cancelled": gmv_sign_fail_deliv_canc,
            "gmv_sign_fail_refund": gmv_sign_fail_refund,
            "discount_negative": discount_neg,
            "discount_gt_gmv_deliv_canc": discount_gt_gmv_deliv_canc,
            "delivery_fee_negative": fee_neg,
            "promised_minutes_nonpositive": promised_nonpos,
            "delivered_minutes_negative": deliv_min_neg,
            "delivered_minutes_zero": deliv_min_zero,
            "delivered_null_delivered_minutes": deliv_null_dm,
            "cancelled_nonnull_delivered_minutes": canc_nonnull_dm,
            "refund_nonnull_delivered_minutes": ref_nonnull_dm,
            "total_failures": int(
                status_invalid + source_invalid + city_unmapped
                + gmv_sign_fail_deliv_canc + gmv_sign_fail_refund
                + discount_neg + fee_neg + promised_nonpos + deliv_min_neg
                + deliv_null_dm + canc_nonnull_dm + ref_nonnull_dm
            ),
        },
        "promo_code_validation": {
            "null_promo_nonzero_discount": null_promo_pos_disc,
            "nonnull_promo_zero_discount": nonnull_promo_zero_disc,
            "breakdown": promo_breakdown,
            "night15_in_night_hours_pct": night15_in_night_pct,
            "night15_post_launch_pct": night15_post_launch_pct,
            "discount_at_75_cap_count": discount_at_cap_75,
        },
        "test_order_validation": {
            "raw_test_rows": int(len(raw_test)),
            "raw_test_by_status": raw_test_by_status,
            "dedup_test_rows": int(len(excluded_test)),
            "dedup_test_by_status": dedup_test_by_status,
            "test_customer_ids": {str(k): int(v) for k, v in test_customer_ids.items()},
            "all_test_ids_start_with_T": test_prefix_t,
            "non_test_ids_starting_with_T": non_test_prefix_t,
            "test_gmv_unique": [float(x) for x in test_gmv_unique],
            "test_delivered_gmv": test_delivered_gmv,
            "test_cancelled_gmv": test_cancelled_gmv,
        },
        "refund_validation": {
            "clean_refund_rows": int(len(fact_refunds)),
            "total_refunded_gmv_abs": refund_total_abs,
            "refunds_without_delivered_original": refunds_without_orig,
            "duplicate_original_ids": dup_orig_in_refunds,
            "refund_gt_original_gmv": refund_gt_orig,
            "full_refunds_100pct": full_refunds_exact,
            "refund_customer_mismatch": refund_cust_mismatch,
            "refund_store_mismatch": refund_store_mismatch,
            "refund_rider_mismatch": refund_rider_mismatch,
            "refund_city_mismatch": refund_city_mismatch,
            "refund_ratio_min": ref_ratio_min,
            "refund_ratio_median": ref_ratio_median,
            "refund_ratio_mean": ref_ratio_mean,
            "refund_ratio_max": ref_ratio_max,
            "refund_ratio_distribution": ref_ratio_dist,
            "pre_launch_refunds_landing_post_launch": pre_refs_landing_post,
            "post_launch_refund_gmv_rates": {
                "orig_night_gmv": round(pl_gmv_night, 2),
                "orig_day_gmv": round(pl_gmv_day, 2),
                "ref_orig_night_abs": round(ref_orig_night, 2),
                "ref_orig_day_abs": round(ref_orig_day, 2),
                "ref_evt_night_abs": round(ref_evt_night, 2),
                "ref_evt_day_abs": round(ref_evt_day, 2),
                "night_rate_orig_time_pct": round(100.0 * ref_orig_night / pl_gmv_night, 4),
                "day_rate_orig_time_pct": round(100.0 * ref_orig_day / pl_gmv_day, 4),
                "night_rate_evt_time_pct": round(100.0 * ref_evt_night / pl_gmv_night, 4),
                "day_rate_evt_time_pct": round(100.0 * ref_evt_day / pl_gmv_day, 4),
            },
        },
        "store_night_enabled_checks": {
            "night_orders_non_night_store_delivered": night_non_enabled_deliv,
            "night_orders_non_night_store_cancelled": night_non_enabled_cancel,
        },
        "gmv_summary": {
            "delivered_gmv_all_periods": delivered_gmv_all,
            "refunded_gmv_all_periods_abs": refund_total_abs,
            "net_gmv_all_periods": net_gmv_all,
            "post_launch_delivered_gmv": pl_orders_total_gmv,
            "post_launch_net_gmv_by_city": pl_city_net,
        },
        "delivery_fee_distribution": fee_unique_counts,
        "delivered_minutes_by_promised": delivered_min_max_by_promised,
        "outlier_summary": outliers,
    }

    with open(AUDIT_DIR / "business_rules_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(
        f"[05_business_rule_validation] raw_failures={summary['raw_validity_failures']['total_failures']}, "
        f"discount>gmv={discount_gt_gmv_deliv_canc}, refund>orig={refund_gt_orig}, "
        f"deliv_gmv=₹{delivered_gmv_all:,.2f}, ref_abs=₹{refund_total_abs:,.2f}, net_gmv=₹{net_gmv_all:,.2f}, "
        f"NIGHT15_in_night={night15_in_night_pct}%"
    )
    return summary


if __name__ == "__main__":
    run_business_rule_validation()
