"""Independent experiment assignment integrity and timing validation."""
import json
import math
import pandas as pd
import numpy as np
from config import CLEANED_DIR, AUDIT_DIR, VALID_EXPERIMENT_GROUPS, LAUNCH_TS_IST


def chi2_1df_pvalue(chi2_val: float) -> float:
    """Exact p-value for chi-square with df=1 using complementary error function."""
    return float(math.erfc(math.sqrt(chi2_val / 2.0)))


def run_experiment_validation():
    exp = pd.read_csv(CLEANED_DIR / "dim_experiment_assignment.csv")
    customers = pd.read_csv(CLEANED_DIR / "dim_customers.csv")
    fact_orders = pd.read_csv(CLEANED_DIR / "fact_orders.csv")
    fact_refunds = pd.read_csv(CLEANED_DIR / "fact_refunds.csv")
    cancelled = pd.read_csv(CLEANED_DIR / "cancelled_orders.csv")

    # 1. Uniqueness, nulls, valid groups
    dup_assignments = int(exp["customer_id"].duplicated().sum())
    inconsistent_assignments = int((exp.groupby("customer_id")["experiment_group"].nunique() > 1).sum())
    invalid_groups = int((~exp["experiment_group"].isin(VALID_EXPERIMENT_GROUPS)).sum())
    null_cells = int(exp.isna().sum().sum())

    # 2. Coverage vs customers.csv
    cust_missing_exp = int((~customers["customer_id"].isin(set(exp["customer_id"]))).sum())
    exp_missing_cust = int((~exp["customer_id"].isin(set(customers["customer_id"]))).sum())

    # 3. Group counts & Sample Ratio Mismatch (SRM) test (expected 50/50)
    group_counts = exp["experiment_group"].value_counts().to_dict()
    n_treat = int(group_counts.get("free_delivery", 0))
    n_ctrl = int(group_counts.get("control", 0))
    n_total = n_treat + n_ctrl
    expected = n_total / 2.0
    srm_chi2 = ((n_treat - expected) ** 2 / expected) + ((n_ctrl - expected) ** 2 / expected)
    srm_p = chi2_1df_pvalue(srm_chi2)

    # 4. City balance across treatment & control
    ec = exp.merge(customers[["customer_id", "city", "signup_date"]], on="customer_id", how="left")
    city_balance = pd.crosstab(ec["city"], ec["experiment_group"]).to_dict()

    # 5. Assignment timestamp distribution & check whether assignment precedes orders
    assigned_dates = {str(k): int(v) for k, v in exp["assigned_at"].value_counts().sort_index().items()}
    exp["assigned_dt"] = pd.to_datetime(exp["assigned_at"])
    customers["signup_dt"] = pd.to_datetime(customers["signup_date"])

    fo_exp = fact_orders.merge(exp[["customer_id", "experiment_group", "assigned_at", "assigned_dt"]], on="customer_id", how="left")
    fo_exp["order_dt"] = pd.to_datetime(fo_exp["created_at_ist"])
    fo_exp["order_before_assign"] = fo_exp["order_dt"] < fo_exp["assigned_dt"]

    pre_assign_delivered_all = int(fo_exp["order_before_assign"].sum())
    pre_assign_delivered_post_launch = int((fo_exp["is_post_launch"] & fo_exp["order_before_assign"]).sum())
    pre_assign_night_delivered = int((fo_exp["is_night_ist"] & fo_exp["order_before_assign"]).sum())

    # Customers missing from experiment across ALL non-test tables
    non_test_custs = pd.concat([fact_orders["customer_id"], fact_refunds["customer_id"], cancelled["customer_id"]])
    orders_missing_exp = int((~non_test_custs.isin(set(exp["customer_id"]))).sum())

    # 6. Check whether signup_date > assigned_at (customer signed up after assignment date)
    signup_after_assign = int((pd.to_datetime(ec["signup_date"]) > pd.to_datetime(ec["assigned_at"])).sum())

    # 7. Customer assignment consistency across orders (guaranteed if 1 row per customer, check explicitly)
    cust_group_per_order = fo_exp.groupby("customer_id")["experiment_group"].nunique()
    inconsistent_across_orders = int((cust_group_per_order > 1).sum())

    # 8. Post-launch night orders & delivery fee check by experiment group
    pl_night = fo_exp[fo_exp["is_post_launch"] & fo_exp["is_night_ist"]]
    pl_day = fo_exp[fo_exp["is_post_launch"] & (~fo_exp["is_night_ist"])]

    night_orders_by_group = pl_night.groupby("experiment_group")["order_id"].count().to_dict()
    night_per_user = {
        g: round(float(night_orders_by_group.get(g, 0) / group_counts[g]), 6)
        for g in VALID_EXPERIMENT_GROUPS
    }
    lift_pct = round(100.0 * (night_per_user["free_delivery"] - night_per_user["control"]) / night_per_user["control"], 4)

    fee_by_group_night = {
        g: {str(k): int(v) for k, v in grp["delivery_fee"].value_counts().sort_index().items()}
        for g, grp in pl_night.groupby("experiment_group")
    }
    fee_by_group_day = {
        g: {str(k): int(v) for k, v in grp["delivery_fee"].value_counts().sort_index().items()}
        for g, grp in pl_day.groupby("experiment_group")
    }

    summary = {
        "total_assignments": n_total,
        "duplicate_customer_assignments": dup_assignments,
        "inconsistent_customer_assignments": inconsistent_assignments,
        "invalid_experiment_groups": invalid_groups,
        "null_cells": null_cells,
        "customers_missing_assignment": cust_missing_exp,
        "assignments_missing_customer": exp_missing_cust,
        "orders_missing_assignment_non_test": orders_missing_exp,
        "inconsistent_assignment_across_orders": inconsistent_across_orders,
        "group_counts": {k: int(v) for k, v in group_counts.items()},
        "srm_test": {
            "expected_per_group": expected,
            "chi2_stat": round(srm_chi2, 6),
            "p_value": round(srm_p, 6),
            "srm_detected_p_lt_0_01": bool(srm_p < 0.01),
        },
        "city_balance": {k: {ck: int(cv) for ck, cv in v.items()} for k, v in city_balance.items()},
        "assigned_at_distribution": assigned_dates,
        "signup_after_assigned_at": signup_after_assign,
        "timing_vs_orders": {
            "delivered_orders_before_assigned_at_all": pre_assign_delivered_all,
            "delivered_orders_before_assigned_at_post_launch": pre_assign_delivered_post_launch,
            "night_delivered_orders_before_assigned_at": pre_assign_night_delivered,
        },
        "post_launch_night_outcome_sanity": {
            "night_orders_by_group": {k: int(v) for k, v in night_orders_by_group.items()},
            "night_orders_per_assigned_user": night_per_user,
            "pct_lift_free_delivery_vs_control": lift_pct,
        },
        "delivery_fee_by_group_post_launch_night": fee_by_group_night,
        "delivery_fee_by_group_post_launch_day": fee_by_group_day,
    }

    with open(AUDIT_DIR / "experiment_validation_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(
        f"[07_experiment_validation] n={n_total:,} (fd={n_treat:,}, ctrl={n_ctrl:,}), "
        f"SRM p={srm_p:.4f}, pre_assign_pl={pre_assign_delivered_post_launch}, "
        f"pre_assign_all={pre_assign_delivered_all:,}, night_per_user_lift={lift_pct:.2f}%"
    )
    return summary


if __name__ == "__main__":
    run_experiment_validation()
