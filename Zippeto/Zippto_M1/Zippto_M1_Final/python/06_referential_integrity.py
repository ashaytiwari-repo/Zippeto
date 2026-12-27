"""Independent referential integrity and dimension-city consistency validation."""
import json
import pandas as pd
from config import CLEANED_DIR, AUDIT_DIR


def run_referential_integrity():
    fact_orders = pd.read_csv(CLEANED_DIR / "fact_orders.csv")
    fact_refunds = pd.read_csv(CLEANED_DIR / "fact_refunds.csv")
    cancelled = pd.read_csv(CLEANED_DIR / "cancelled_orders.csv")
    excluded_test = pd.read_csv(CLEANED_DIR / "excluded_test_orders.csv")

    customers = pd.read_csv(CLEANED_DIR / "dim_customers.csv")
    stores = pd.read_csv(CLEANED_DIR / "dim_stores.csv")
    riders = pd.read_csv(CLEANED_DIR / "dim_riders.csv")
    exp = pd.read_csv(CLEANED_DIR / "dim_experiment_assignment.csv")

    # Combine all deduplicated non-test rows (335,647)
    non_test = pd.concat([
        fact_orders[["order_id", "customer_id", "store_id", "rider_id", "city", "status"]],
        fact_refunds[["order_id", "customer_id", "store_id", "rider_id", "city", "status"]],
        cancelled[["order_id", "customer_id", "store_id", "rider_id", "city", "status"]],
    ], ignore_index=True)

    checks = []
    # Check 1: customer_id -> dim_customers
    m_cust = non_test.merge(customers[["customer_id", "city"]], on="customer_id", how="left", suffixes=("", "_dim"))
    cust_orphans = int(m_cust["city_dim"].isna().sum())
    cust_city_mm = int((m_cust["city_dim"].notna() & (m_cust["city"] != m_cust["city_dim"])).sum())
    checks.append({"relationship": "non_test.customer_id -> dim_customers.customer_id", "rows_checked": int(len(non_test)), "orphans": cust_orphans, "city_mismatches": cust_city_mm})

    # Check 2: store_id -> dim_stores
    m_store = non_test.merge(stores[["store_id", "city"]], on="store_id", how="left", suffixes=("", "_dim"))
    store_orphans = int(m_store["city_dim"].isna().sum())
    store_city_mm = int((m_store["city_dim"].notna() & (m_store["city"] != m_store["city_dim"])).sum())
    checks.append({"relationship": "non_test.store_id -> dim_stores.store_id", "rows_checked": int(len(non_test)), "orphans": store_orphans, "city_mismatches": store_city_mm})

    # Check 3: rider_id -> dim_riders
    m_rider = non_test.merge(riders[["rider_id", "city"]], on="rider_id", how="left", suffixes=("", "_dim"))
    rider_orphans = int(m_rider["city_dim"].isna().sum())
    rider_city_mm = int((m_rider["city_dim"].notna() & (m_rider["city"] != m_rider["city_dim"])).sum())
    checks.append({"relationship": "non_test.rider_id -> dim_riders.rider_id", "rows_checked": int(len(non_test)), "orphans": rider_orphans, "city_mismatches": rider_city_mm})

    # Check 4: customer_id -> dim_experiment_assignment
    exp_set = set(exp["customer_id"])
    exp_orphans = int((~non_test["customer_id"].isin(exp_set)).sum())
    checks.append({"relationship": "non_test.customer_id -> dim_experiment_assignment.customer_id", "rows_checked": int(len(non_test)), "orphans": exp_orphans, "city_mismatches": None})

    # Check 5: fact_refunds.original_order_id -> fact_orders.order_id
    fo_set = set(fact_orders["order_id"])
    ref_orphans = int((~fact_refunds["original_order_id"].isin(fo_set)).sum())
    checks.append({"relationship": "fact_refunds.original_order_id -> fact_orders.order_id", "rows_checked": int(len(fact_refunds)), "orphans": ref_orphans, "city_mismatches": None})

    # Check 6: test rows against dimensions (informational - explains why excluded before RI)
    test_cust_orphans = int((~excluded_test["customer_id"].isin(set(customers["customer_id"]))).sum())
    test_store_orphans = int((~excluded_test["store_id"].isin(set(stores["store_id"]))).sum())
    test_rider_orphans = int((~excluded_test["rider_id"].isin(set(riders["rider_id"]))).sum())
    test_exp_orphans = int((~excluded_test["customer_id"].isin(exp_set)).sum())

    # Check 7: Dimension coverage (how many customers/stores/riders have zero orders)
    active_custs = int(fact_orders["customer_id"].nunique())
    inactive_custs = int(len(customers) - active_custs)
    inactive_stores = int(len(stores) - fact_orders["store_id"].nunique())
    inactive_riders = int(len(riders) - fact_orders["rider_id"].nunique())

    # Check 8: Pre-RI city mismatch rate BEFORE city standardization (for business context!)
    m_cust_raw = fact_orders[["order_id", "customer_id", "city_raw"]].merge(customers[["customer_id", "city"]], on="customer_id", how="left")
    raw_city_mismatches_delivered = int((m_cust_raw["city_raw"] != m_cust_raw["city"]).sum())

    summary = {
        "non_test_rows_checked": int(len(non_test)),
        "checks": checks,
        "total_non_test_orphans": int(cust_orphans + store_orphans + rider_orphans + exp_orphans + ref_orphans),
        "total_non_test_city_mismatches": int(cust_city_mm + store_city_mm + rider_city_mm),
        "test_rows_orphans_informational": {
            "rows": int(len(excluded_test)),
            "customer_orphans": test_cust_orphans,
            "store_orphans": test_store_orphans,
            "rider_orphans": test_rider_orphans,
            "experiment_orphans": test_exp_orphans,
        },
        "dimension_coverage_delivered": {
            "customers_total": int(len(customers)),
            "customers_with_delivered_orders": active_custs,
            "customers_with_zero_delivered_orders": inactive_custs,
            "stores_with_zero_delivered_orders": inactive_stores,
            "riders_with_zero_delivered_orders": inactive_riders,
        },
        "raw_city_mismatches_before_standardization_delivered": raw_city_mismatches_delivered,
    }

    with open(AUDIT_DIR / "referential_integrity_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"[06_referential_integrity] non_test={len(non_test):,}, total_orphans={summary['total_non_test_orphans']}, city_mismatches={summary['total_non_test_city_mismatches']}, inactive_customers={inactive_custs:,}, test_cust_orphans={test_cust_orphans}")
    return summary


if __name__ == "__main__":
    run_referential_integrity()
