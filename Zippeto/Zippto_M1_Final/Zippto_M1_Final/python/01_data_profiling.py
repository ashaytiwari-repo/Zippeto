"""Independent dataset profiling for all Zippto Night Owl source CSV files."""
import json
import hashlib
import pandas as pd
import numpy as np
from config import SOURCE_FILES, AUDIT_DIR, CITY_MAP


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def profile_all_sources():
    rows = []
    summary = {"files": {}, "orders_details": {}, "dimension_details": {}}

    pk_candidates = {
        "orders": "order_id",
        "customers": "customer_id",
        "stores": "store_id",
        "riders": "rider_id",
        "experiment_assignment": "customer_id",
    }

    for name, path in SOURCE_FILES.items():
        # Read orders raw strings carefully without altering whitespace for profiling
        df = pd.read_csv(path, keep_default_na=True)
        pk = pk_candidates[name]
        file_size = path.stat().st_size
        file_hash = sha256_file(path)

        dup_pk_excess = int(df[pk].duplicated().sum())
        distinct_pk = int(df[pk].nunique(dropna=False))
        total_nulls = int(df.isna().sum().sum())
        exact_dup_rows = int(df.duplicated().sum())

        summary["files"][name] = {
            "filename": path.name,
            "bytes": file_size,
            "sha256": file_hash,
            "rows": int(len(df)),
            "columns": int(df.shape[1]),
            "pk_candidate": pk,
            "distinct_pk": distinct_pk,
            "dup_pk_excess": dup_pk_excess,
            "exact_dup_rows": exact_dup_rows,
            "total_null_cells": total_nulls,
        }

        for col in df.columns:
            s = df[col]
            null_cnt = int(s.isna().sum())
            non_null = s.dropna()
            nunique = int(s.nunique(dropna=True))
            is_numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)

            rec = {
                "dataset": name,
                "column": col,
                "dtype": str(s.dtype),
                "row_count": int(len(df)),
                "null_count": null_cnt,
                "null_pct": round(100.0 * null_cnt / len(df), 4),
                "non_null_count": int(len(non_null)),
                "fill_pct": round(100.0 * len(non_null) / len(df), 4),
                "distinct_non_null": nunique,
                "min_value": None,
                "p25_value": None,
                "median_value": None,
                "mean_value": None,
                "p75_value": None,
                "p95_value": None,
                "p99_value": None,
                "max_value": None,
                "sample_values": "",
            }

            if is_numeric and len(non_null) > 0:
                rec["min_value"] = round(float(non_null.min()), 4)
                rec["p25_value"] = round(float(non_null.quantile(0.25)), 4)
                rec["median_value"] = round(float(non_null.median()), 4)
                rec["mean_value"] = round(float(non_null.mean()), 4)
                rec["p75_value"] = round(float(non_null.quantile(0.75)), 4)
                rec["p95_value"] = round(float(non_null.quantile(0.95)), 4)
                rec["p99_value"] = round(float(non_null.quantile(0.99)), 4)
                rec["max_value"] = round(float(non_null.max()), 4)
            elif len(non_null) > 0:
                top_vals = non_null.astype(str).value_counts().head(5)
                rec["sample_values"] = " | ".join([f"{k!r} ({v})" for k, v in top_vals.items()])

            rows.append(rec)

        if name == "orders":
            # Raw city whitespace-preserving counts
            df_str = pd.read_csv(path, dtype={"city": str, "promo_code": str}, keep_default_na=False)
            city_counts = df_str["city"].value_counts().to_dict()
            summary["orders_details"]["raw_city_counts"] = {k: int(v) for k, v in city_counts.items()}
            summary["orders_details"]["raw_city_unique_count"] = int(len(city_counts))
            non_canon_rows = int(sum(v for k, v in city_counts.items() if k not in set(CITY_MAP.values())))
            summary["orders_details"]["non_canonical_city_rows"] = non_canon_rows
            summary["orders_details"]["non_canonical_city_pct"] = round(100.0 * non_canon_rows / len(df), 4)
            summary["orders_details"]["status_counts"] = {k: int(v) for k, v in df["status"].value_counts().items()}
            summary["orders_details"]["source_system_counts"] = {k: int(v) for k, v in df["source_system"].value_counts().items()}
            summary["orders_details"]["promo_code_counts"] = {
                (k if k != "" else "<NULL>"): int(v) for k, v in df_str["promo_code"].value_counts().items()
            }
            summary["orders_details"]["is_test_counts"] = {str(k): int(v) for k, v in df["is_test"].value_counts().items()}
            summary["orders_details"]["promised_minutes_counts"] = {str(k): int(v) for k, v in df["promised_minutes"].value_counts().items()}
        else:
            if "city" in df.columns:
                summary["dimension_details"][f"{name}_cities"] = {k: int(v) for k, v in df["city"].value_counts().items()}
            if name == "stores":
                summary["dimension_details"]["stores_night_enabled"] = {str(k): int(v) for k, v in df["night_enabled"].value_counts().items()}
                summary["dimension_details"]["stores_by_city_night"] = {
                    f"{c}|{ne}": int(v) for (c, ne), v in df.groupby(["city", "night_enabled"]).size().items()
                }
            if name == "experiment_assignment":
                summary["dimension_details"]["experiment_groups"] = {k: int(v) for k, v in df["experiment_group"].value_counts().items()}
                summary["dimension_details"]["assigned_at_counts"] = {k: int(v) for k, v in df["assigned_at"].value_counts().items()}
            if name == "customers":
                summary["dimension_details"]["signup_date_min"] = str(df["signup_date"].min())
                summary["dimension_details"]["signup_date_max"] = str(df["signup_date"].max())

    prof_df = pd.DataFrame(rows)
    prof_df.to_csv(AUDIT_DIR / "profiling_summary.csv", index=False)

    with open(AUDIT_DIR / "profiling_details.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"[01_data_profiling] Saved profiling_summary.csv ({len(prof_df)} column profiles) and profiling_details.json")
    for name, info in summary["files"].items():
        print(f"  - {name}: {info['rows']:,} rows, {info['columns']} cols, {info['distinct_pk']:,} distinct {info['pk_candidate']}, {info['dup_pk_excess']:,} dup excess, {info['total_null_cells']:,} nulls")
    return prof_df, summary


if __name__ == "__main__":
    profile_all_sources()
