# SQL Validation Execution Log (DuckDB)

**Engine actually executed:** DuckDB `v2.0.1`  
**MySQL 8.0 execution status:** NOT EXECUTED (no MySQL 8.0 server available in this environment).  
**Companion MySQL 8.0 scripts:** `sql/01_data_profiling.sql` through `sql/10_final_validation.sql`.

## 01_data_profiling
### `table_counts`
```sql
SELECT 'raw_orders' AS dataset, COUNT(*) AS row_count, COUNT(DISTINCT order_id) AS distinct_pk,
                   COUNT(*) - COUNT(DISTINCT order_id) AS dup_pk_excess FROM raw_orders
            UNION ALL SELECT 'raw_customers', COUNT(*), COUNT(DISTINCT customer_id), COUNT(*) - COUNT(DISTINCT customer_id) FROM raw_customers
            UNION ALL SELECT 'raw_stores', COUNT(*), COUNT(DISTINCT store_id), COUNT(*) - COUNT(DISTINCT store_id) FROM raw_stores
            UNION ALL SELECT 'raw_riders', COUNT(*), COUNT(DISTINCT rider_id), COUNT(*) - COUNT(DISTINCT rider_id) FROM raw_riders
            UNION ALL SELECT 'raw_experiment_assignment', COUNT(*), COUNT(DISTINCT customer_id), COUNT(*) - COUNT(DISTINCT customer_id) FROM raw_experiment_assignment;
```
                  dataset  row_count  distinct_pk  dup_pk_excess
               raw_orders     340249       336547           3702
            raw_customers      42000        42000              0
               raw_stores         28           28              0
               raw_riders        240          240              0
raw_experiment_assignment      42000        42000              0

### `raw_status_counts`
```sql
SELECT status, COUNT(*) AS raw_rows FROM raw_orders GROUP BY status ORDER BY raw_rows DESC;
```
   status  raw_rows
DELIVERED    321328
 REFUNDED     10128
CANCELLED      8793

### `raw_source_counts`
```sql
SELECT source_system, COUNT(*) AS raw_rows FROM raw_orders GROUP BY source_system ORDER BY raw_rows DESC;
```
source_system  raw_rows
          app    238025
   legacy_pos    102224

### `raw_city_counts`
```sql
SELECT city AS city_raw, LENGTH(city) AS char_len, COUNT(*) AS raw_rows,
                   CASE WHEN TRIM(LOWER(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
                        WHEN TRIM(LOWER(city)) IN ('mumbai','bombay') THEN 'Mumbai'
                        WHEN TRIM(LOWER(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
                        WHEN TRIM(LOWER(city)) IN ('hyderabad','hyd') THEN 'Hyderabad'
                        ELSE 'UNMAPPED' END AS canonical_city,
                   CASE WHEN city IN ('Bengaluru','Mumbai','Gurugram','Hyderabad') THEN 0 ELSE 1 END AS requires_change
            FROM raw_orders GROUP BY city ORDER BY canonical_city, city_raw;
```
  city_raw  char_len  raw_rows canonical_city  requires_change
       BLR         3     11501      Bengaluru                1
 Bangalore         9     11578      Bengaluru                1
 Bengaluru         9     80300      Bengaluru                0
bengaluru         10     11624      Bengaluru                1
   Gurgaon         7      9228       Gurugram                1
  Gurugram         8     42640       Gurugram                0
  gurugram         8      9088       Gurugram                1
       Hyd         3      9035      Hyderabad                1
 Hyderabad         9     42111      Hyderabad                0
hyderabad         10      9041      Hyderabad                1
    Bombay         6     15687         Mumbai                1
    Mumbai         6     72839         Mumbai                0
    mumbai         6     15577         Mumbai                1

### `non_canonical_city_total`
```sql
SELECT SUM(CASE WHEN city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad') THEN 1 ELSE 0 END) AS non_canon_rows,
                   COUNT(DISTINCT city) AS unique_raw_cities
            FROM raw_orders;
```
 non_canon_rows  unique_raw_cities
       102359.0                 13

### `dimension_profiles`
```sql
SELECT 'stores_night_true' AS metric, COUNT(*) AS val FROM raw_stores WHERE night_enabled = true
            UNION ALL SELECT 'stores_night_false', COUNT(*) FROM raw_stores WHERE night_enabled = false
            UNION ALL SELECT 'exp_free_delivery', COUNT(*) FROM raw_experiment_assignment WHERE experiment_group = 'free_delivery'
            UNION ALL SELECT 'exp_control', COUNT(*) FROM raw_experiment_assignment WHERE experiment_group = 'control';
```
            metric   val
 stores_night_true    16
stores_night_false    12
 exp_free_delivery 21098
       exp_control 20902

## 02_duplicate_validation
### `dup_group_sizes`
```sql
SELECT row_cnt, COUNT(*) AS num_order_ids, SUM(row_cnt) AS total_rows, SUM(row_cnt - 1) AS excess_rows
            FROM (SELECT order_id, COUNT(*) AS row_cnt FROM raw_orders GROUP BY order_id HAVING COUNT(*) > 1)
            GROUP BY row_cnt ORDER BY row_cnt;
```
 row_cnt  num_order_ids  total_rows  excess_rows
       2           3702      7404.0       3702.0

### `exact_dup_excess`
```sql
SELECT COALESCE(SUM(cnt - 1), 0) AS exact_dup_excess
            FROM (
                SELECT COUNT(*) AS cnt FROM raw_orders
                GROUP BY order_id, customer_id, store_id, rider_id, city, created_at, source_system,
                         status, gmv, discount, delivery_fee, COALESCE(promo_code,''), promised_minutes,
                         COALESCE(delivered_minutes,-999), is_test
                HAVING COUNT(*) > 1
            );
```
 exact_dup_excess
           1133.0

### `dup_by_type_and_status`
```sql
WITH norm AS (
                SELECT order_id, customer_id, store_id, rider_id,
                       CASE WHEN TRIM(LOWER(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
                            WHEN TRIM(LOWER(city)) IN ('mumbai','bombay') THEN 'Mumbai'
                            WHEN TRIM(LOWER(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
                            WHEN TRIM(LOWER(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city_norm,
                       city AS city_raw, created_at AS created_at_raw,
                       CASE WHEN source_system='legacy_pos'
                            THEN CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
                            ELSE CAST(created_at AS TIMESTAMP) END AS created_at_ist,
                       source_system, status, gmv, discount, delivery_fee,
                       COALESCE(promo_code,'') AS promo_norm, promised_minutes,
                       COALESCE(delivered_minutes,-999) AS dm_norm, is_test
                FROM raw_orders
            ),
            grp AS (
                SELECT order_id, COUNT(*)-1 AS excess_rows,
                       COUNT(DISTINCT source_system) AS n_src,
                       COUNT(DISTINCT city_raw) AS n_city_raw,
                       COUNT(DISTINCT created_at_raw) AS n_ts_raw,
                       MAX(status) AS status,
                       CASE WHEN COUNT(DISTINCT customer_id)>1 OR COUNT(DISTINCT store_id)>1 OR COUNT(DISTINCT rider_id)>1
                              OR COUNT(DISTINCT city_norm)>1 OR COUNT(DISTINCT created_at_ist)>1 OR COUNT(DISTINCT status)>1
                              OR COUNT(DISTINCT ROUND(gmv,2))>1 OR COUNT(DISTINCT ROUND(discount,2))>1
                              OR COUNT(DISTINCT ROUND(delivery_fee,2))>1 OR COUNT(DISTINCT promo_norm)>1
                              OR COUNT(DISTINCT promised_minutes)>1 OR COUNT(DISTINCT dm_norm)>1
                              OR COUNT(DISTINCT is_test)>1 THEN 1 ELSE 0 END AS has_conflict
                FROM norm GROUP BY order_id HAVING COUNT(*) > 1
            )
            SELECT CASE WHEN n_src > 1 THEN 'cross_system_app_legacy'
                        WHEN n_city_raw > 1 THEN 'same_system_city_variant'
                        WHEN n_ts_raw = 1 AND n_city_raw = 1 AND has_conflict = 0 THEN 'exact_duplicate'
                        ELSE 'other' END AS duplicate_type,
                   status, SUM(excess_rows) AS excess_rows, SUM(has_conflict) AS conflicts
            FROM grp GROUP BY duplicate_type, status ORDER BY duplicate_type, status;
```
          duplicate_type    status  excess_rows  conflicts
 cross_system_app_legacy CANCELLED         38.0        0.0
 cross_system_app_legacy DELIVERED       1459.0        0.0
 cross_system_app_legacy  REFUNDED         50.0        0.0
         exact_duplicate CANCELLED         38.0        0.0
         exact_duplicate DELIVERED       1053.0        0.0
         exact_duplicate  REFUNDED         42.0        0.0
same_system_city_variant CANCELLED         26.0        0.0
same_system_city_variant DELIVERED        965.0        0.0
same_system_city_variant  REFUNDED         31.0        0.0

### `dup_gmv_inflation`
```sql
WITH dup_ids AS (
                SELECT order_id, MAX(status) AS status, MAX(is_test) AS is_test, MAX(gmv) AS gmv, COUNT(*)-1 AS excess_rows
                FROM raw_orders GROUP BY order_id HAVING COUNT(*) > 1
            )
            SELECT SUM(CASE WHEN NOT is_test AND status='DELIVERED' THEN excess_rows ELSE 0 END) AS non_test_deliv_excess,
                   ROUND(SUM(CASE WHEN NOT is_test AND status='DELIVERED' THEN gmv*excess_rows ELSE 0 END), 2) AS non_test_deliv_gmv_inflation,
                   SUM(CASE WHEN is_test THEN excess_rows ELSE 0 END) AS test_dup_excess,
                   SUM(CASE WHEN is_test AND status='DELIVERED' THEN excess_rows ELSE 0 END) AS test_deliv_dup_excess,
                   SUM(CASE WHEN is_test AND status='CANCELLED' THEN excess_rows ELSE 0 END) AS test_canc_dup_excess
            FROM dup_ids;
```
 non_test_deliv_excess  non_test_deliv_gmv_inflation  test_dup_excess  test_deliv_dup_excess  test_canc_dup_excess
                3461.0                    1967844.26             17.0                   16.0                   1.0

### `cross_sys_wall_diff`
```sql
WITH a AS (SELECT order_id, CAST(created_at AS TIMESTAMP) AS ts FROM raw_orders WHERE source_system='app'),
                 l AS (SELECT order_id, CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP) AS ts FROM raw_orders WHERE source_system='legacy_pos')
            SELECT DATE_DIFF('minute', l.ts, a.ts) AS diff_minutes, COUNT(*) AS pair_count
            FROM a JOIN l USING (order_id) GROUP BY diff_minutes;
```
 diff_minutes  pair_count
          330        1547

## 03_null_validation
### `raw_orders_nulls`
```sql
SELECT
                SUM(CASE WHEN order_id IS NULL THEN 1 ELSE 0 END) AS null_order_id,
                SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS null_customer_id,
                SUM(CASE WHEN store_id IS NULL THEN 1 ELSE 0 END) AS null_store_id,
                SUM(CASE WHEN rider_id IS NULL THEN 1 ELSE 0 END) AS null_rider_id,
                SUM(CASE WHEN city IS NULL THEN 1 ELSE 0 END) AS null_city,
                SUM(CASE WHEN created_at IS NULL THEN 1 ELSE 0 END) AS null_created_at,
                SUM(CASE WHEN source_system IS NULL THEN 1 ELSE 0 END) AS null_source_system,
                SUM(CASE WHEN status IS NULL THEN 1 ELSE 0 END) AS null_status,
                SUM(CASE WHEN gmv IS NULL THEN 1 ELSE 0 END) AS null_gmv,
                SUM(CASE WHEN discount IS NULL THEN 1 ELSE 0 END) AS null_discount,
                SUM(CASE WHEN delivery_fee IS NULL THEN 1 ELSE 0 END) AS null_delivery_fee,
                SUM(CASE WHEN promo_code IS NULL THEN 1 ELSE 0 END) AS null_promo_code,
                SUM(CASE WHEN promised_minutes IS NULL THEN 1 ELSE 0 END) AS null_promised_minutes,
                SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END) AS null_delivered_minutes,
                SUM(CASE WHEN is_test IS NULL THEN 1 ELSE 0 END) AS null_is_test
            FROM raw_orders;
```
 null_order_id  null_customer_id  null_store_id  null_rider_id  null_city  null_created_at  null_source_system  null_status  null_gmv  null_discount  null_delivery_fee  null_promo_code  null_promised_minutes  null_delivered_minutes  null_is_test
           0.0               0.0            0.0            0.0        0.0              0.0                 0.0          0.0       0.0            0.0                0.0         280899.0                    0.0                 18921.0           0.0

### `dm_nulls_by_status`
```sql
SELECT status, COUNT(*) AS total_rows,
                   SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END) AS null_dm,
                   SUM(CASE WHEN delivered_minutes IS NOT NULL THEN 1 ELSE 0 END) AS non_null_dm
            FROM raw_orders GROUP BY status ORDER BY status;
```
   status  total_rows  null_dm  non_null_dm
CANCELLED        8793   8793.0          0.0
DELIVERED      321328      0.0     321328.0
 REFUNDED       10128  10128.0          0.0

### `promo_vs_discount`
```sql
SELECT COALESCE(promo_code, '<NULL>') AS promo_code_grp, COUNT(*) AS raw_rows,
                   ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 4) AS pct_of_raw,
                   MIN(discount) AS min_disc, MAX(discount) AS max_disc,
                   SUM(CASE WHEN discount = 0 THEN 1 ELSE 0 END) AS zero_disc,
                   SUM(CASE WHEN discount > 0 THEN 1 ELSE 0 END) AS pos_disc
            FROM raw_orders GROUP BY promo_code_grp ORDER BY raw_rows DESC;
```
promo_code_grp  raw_rows  pct_of_raw  min_disc  max_disc  zero_disc  pos_disc
        <NULL>    280899     82.5569      0.00       0.0   280899.0       0.0
        SAVE15     53726     15.7902     13.94      75.0        0.0   53726.0
       NIGHT15      5624      1.6529     10.95      75.0        0.0    5624.0

## 04_timestamp_validation
### `source_vs_z`
```sql
SELECT source_system, created_at LIKE '%Z' AS ends_with_z, COUNT(*) AS raw_rows
            FROM raw_orders GROUP BY source_system, ends_with_z ORDER BY source_system, ends_with_z;
```
source_system  ends_with_z  raw_rows
          app        False    238025
   legacy_pos         True    102224

### `ist_range`
```sql
SELECT CAST(MIN(ist_ts) AS VARCHAR) AS min_ist, CAST(MAX(ist_ts) AS VARCHAR) AS max_ist
            FROM (
                SELECT CASE WHEN source_system='legacy_pos'
                            THEN CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
                            ELSE CAST(created_at AS TIMESTAMP) END AS ist_ts
                FROM raw_orders
            );
```
            min_ist             max_ist
2026-08-03 06:00:31 2026-11-23 05:03:47

### `boundary_minutes`
```sql
SELECT STRFTIME(CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP), '%H:%M') AS utc_hhmm,
                   COUNT(*) AS raw_rows, MIN(created_at) AS sample_utc
            FROM raw_orders
            WHERE source_system='legacy_pos'
              AND STRFTIME(CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS TIMESTAMP), '%H:%M') IN ('23:59','00:00','18:29','18:30')
            GROUP BY utc_hhmm ORDER BY utc_hhmm;
```
utc_hhmm  raw_rows           sample_utc
   00:00         1 2026-08-07T00:00:40Z
   18:29        65 2026-08-07T18:29:21Z
   18:30        70 2026-08-21T18:30:38Z
   23:59         2 2026-09-19T23:59:53Z

### `night_day_misclassification`
```sql
WITH pl AS (
                SELECT
                    CAST(created_at_ist AS TIMESTAMP) AS ist_ts,
                    CAST(REPLACE(REPLACE(created_at_raw,'T',' '),'Z','') AS TIMESTAMP) AS raw_ts,
                    CASE WHEN EXTRACT(HOUR FROM CAST(created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 1 ELSE 0 END AS true_night,
                    CASE WHEN EXTRACT(HOUR FROM CAST(REPLACE(REPLACE(created_at_raw,'T',' '),'Z','') AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 1 ELSE 0 END AS wrong_night
                FROM fact_orders
                WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-09-28 00:00:00'
            )
            SELECT COUNT(*) AS post_launch_delivered,
                   SUM(true_night) AS true_night_orders,
                   ROUND(100.0 * SUM(true_night) / COUNT(*), 4) AS true_night_pct,
                   SUM(wrong_night) AS wrong_night_orders,
                   ROUND(100.0 * SUM(wrong_night) / COUNT(*), 4) AS wrong_night_pct,
                   SUM(CASE WHEN true_night=1 AND wrong_night=0 THEN 1 ELSE 0 END) AS true_night_labelled_day,
                   SUM(CASE WHEN true_night=0 AND wrong_night=1 THEN 1 ELSE 0 END) AS true_day_labelled_night
            FROM pl;
```
 post_launch_delivered  true_night_orders  true_night_pct  wrong_night_orders  wrong_night_pct  true_night_labelled_day  true_day_labelled_night
                173726            29343.0         16.8904             23876.0          13.7435                   8769.0                   3302.0

### `post_cutoff_counts`
```sql
SELECT 'fact_orders' AS tbl, COUNT(*) AS post_cutoff FROM fact_orders WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-11-23 00:00:00'
            UNION ALL SELECT 'cancelled_orders', COUNT(*) FROM cancelled_orders WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-11-23 00:00:00'
            UNION ALL SELECT 'fact_refunds', COUNT(*) FROM fact_refunds WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-11-23 00:00:00';
```
             tbl  post_cutoff
     fact_orders            0
cancelled_orders            0
    fact_refunds           36

## 05_business_rule_validation
### `raw_validity_failures`
```sql
SELECT
                SUM(CASE WHEN status NOT IN ('DELIVERED','REFUNDED','CANCELLED') THEN 1 ELSE 0 END) AS invalid_status,
                SUM(CASE WHEN source_system NOT IN ('app','legacy_pos') THEN 1 ELSE 0 END) AS invalid_source,
                SUM(CASE WHEN TRIM(LOWER(city)) NOT IN ('bengaluru','bangalore','blr','mumbai','bombay','gurugram','gurgaon','hyderabad','hyd') THEN 1 ELSE 0 END) AS unmapped_city,
                SUM(CASE WHEN status IN ('DELIVERED','CANCELLED') AND gmv <= 0 THEN 1 ELSE 0 END) AS bad_gmv_pos,
                SUM(CASE WHEN status = 'REFUNDED' AND gmv >= 0 THEN 1 ELSE 0 END) AS bad_gmv_neg,
                SUM(CASE WHEN discount < 0 THEN 1 ELSE 0 END) AS neg_discount,
                SUM(CASE WHEN status IN ('DELIVERED','CANCELLED') AND discount > gmv THEN 1 ELSE 0 END) AS discount_gt_gmv_all,
                SUM(CASE WHEN NOT is_test AND status IN ('DELIVERED','CANCELLED') AND discount > gmv THEN 1 ELSE 0 END) AS discount_gt_gmv_non_test,
                SUM(CASE WHEN delivery_fee < 0 THEN 1 ELSE 0 END) AS neg_fee,
                SUM(CASE WHEN promised_minutes <= 0 THEN 1 ELSE 0 END) AS nonpos_promised,
                SUM(CASE WHEN delivered_minutes < 0 THEN 1 ELSE 0 END) AS neg_dm,
                SUM(CASE WHEN status='DELIVERED' AND delivered_minutes IS NULL THEN 1 ELSE 0 END) AS deliv_null_dm,
                SUM(CASE WHEN status IN ('CANCELLED','REFUNDED') AND delivered_minutes IS NOT NULL THEN 1 ELSE 0 END) AS non_deliv_with_dm
            FROM raw_orders;
```
 invalid_status  invalid_source  unmapped_city  bad_gmv_pos  bad_gmv_neg  neg_discount  discount_gt_gmv_all  discount_gt_gmv_non_test  neg_fee  nonpos_promised  neg_dm  deliv_null_dm  non_deliv_with_dm
            0.0             0.0            0.0          0.0          0.0           0.0                171.0                       0.0      0.0              0.0     0.0            0.0                0.0

### `test_order_breakdown`
```sql
SELECT 'raw_test' AS scope, status, COUNT(*) AS rows_cnt, ROUND(SUM(gmv), 2) AS sum_gmv FROM raw_orders WHERE is_test GROUP BY status
            UNION ALL
            SELECT 'dedup_test', status, COUNT(*), ROUND(SUM(gmv), 2) FROM excluded_test_orders GROUP BY status
            ORDER BY scope, status;
```
     scope    status  rows_cnt  sum_gmv
dedup_test CANCELLED        30     30.0
dedup_test DELIVERED       870    870.0
  raw_test CANCELLED        31     31.0
  raw_test DELIVERED       886    886.0

### `gmv_totals`
```sql
SELECT ROUND((SELECT SUM(gmv) FROM fact_orders), 2) AS delivered_gmv_all,
                   ROUND((SELECT SUM(ABS(gmv)) FROM fact_refunds), 2) AS refunded_gmv_all_abs,
                   ROUND((SELECT SUM(gmv) FROM fact_orders) - (SELECT SUM(ABS(gmv)) FROM fact_refunds), 2) AS net_gmv_all;
```
 delivered_gmv_all  refunded_gmv_all_abs  net_gmv_all
       179631206.2            3374553.45 176256652.75

## 06_referential_integrity
### `non_test_ri`
```sql
WITH nt AS (
                SELECT order_id, customer_id, store_id, rider_id, city FROM fact_orders
                UNION ALL SELECT order_id, customer_id, store_id, rider_id, city FROM fact_refunds
                UNION ALL SELECT order_id, customer_id, store_id, rider_id, city FROM cancelled_orders
            )
            SELECT 'customer_id' AS fk, COUNT(*) AS rows_chk,
                   SUM(CASE WHEN c.customer_id IS NULL THEN 1 ELSE 0 END) AS orphans,
                   SUM(CASE WHEN c.customer_id IS NOT NULL AND nt.city <> c.city THEN 1 ELSE 0 END) AS city_mm
            FROM nt LEFT JOIN dim_customers c ON nt.customer_id = c.customer_id
            UNION ALL
            SELECT 'store_id', COUNT(*),
                   SUM(CASE WHEN s.store_id IS NULL THEN 1 ELSE 0 END),
                   SUM(CASE WHEN s.store_id IS NOT NULL AND nt.city <> s.city THEN 1 ELSE 0 END)
            FROM nt LEFT JOIN dim_stores s ON nt.store_id = s.store_id
            UNION ALL
            SELECT 'rider_id', COUNT(*),
                   SUM(CASE WHEN r.rider_id IS NULL THEN 1 ELSE 0 END),
                   SUM(CASE WHEN r.rider_id IS NOT NULL AND nt.city <> r.city THEN 1 ELSE 0 END)
            FROM nt LEFT JOIN dim_riders r ON nt.rider_id = r.rider_id
            UNION ALL
            SELECT 'experiment_customer_id', COUNT(*),
                   SUM(CASE WHEN e.customer_id IS NULL THEN 1 ELSE 0 END), NULL
            FROM nt LEFT JOIN dim_experiment_assignment e ON nt.customer_id = e.customer_id;
```
                    fk  rows_chk  orphans  city_mm
           customer_id    335647      0.0      0.0
              store_id    335647      0.0      0.0
              rider_id    335647      0.0      0.0
experiment_customer_id    335647      0.0      NaN

### `test_orphans_info`
```sql
SELECT COUNT(*) AS test_rows,
                   SUM(CASE WHEN c.customer_id IS NULL THEN 1 ELSE 0 END) AS cust_orphans,
                   SUM(CASE WHEN s.store_id IS NULL THEN 1 ELSE 0 END) AS store_orphans,
                   SUM(CASE WHEN r.rider_id IS NULL THEN 1 ELSE 0 END) AS rider_orphans,
                   SUM(CASE WHEN e.customer_id IS NULL THEN 1 ELSE 0 END) AS exp_orphans
            FROM excluded_test_orders t
            LEFT JOIN dim_customers c ON t.customer_id = c.customer_id
            LEFT JOIN dim_stores s ON t.store_id = s.store_id
            LEFT JOIN dim_riders r ON t.rider_id = r.rider_id
            LEFT JOIN dim_experiment_assignment e ON t.customer_id = e.customer_id;
```
 test_rows  cust_orphans  store_orphans  rider_orphans  exp_orphans
       900         900.0            0.0            0.0        900.0

## 07_refund_validation
### `refund_integrity`
```sql
SELECT COUNT(*) AS clean_refund_rows,
                   ROUND(SUM(ABS(r.gmv)), 2) AS total_refunded_gmv_abs,
                   SUM(CASE WHEN o.order_id IS NULL THEN 1 ELSE 0 END) AS orphans,
                   COUNT(*) - COUNT(DISTINCT r.original_order_id) AS dup_orig_ids,
                   SUM(CASE WHEN ABS(r.gmv) > o.gmv + 1e-6 THEN 1 ELSE 0 END) AS refund_gt_orig,
                   SUM(CASE WHEN ABS(ABS(r.gmv) - o.gmv) < 1e-6 THEN 1 ELSE 0 END) AS full_refunds_100pct,
                   ROUND(100.0 * MIN(ABS(r.gmv) / o.gmv), 2) AS min_pct,
                   ROUND(100.0 * MAX(ABS(r.gmv) / o.gmv), 2) AS max_pct
            FROM fact_refunds r LEFT JOIN fact_orders o ON r.original_order_id = o.order_id;
```
 clean_refund_rows  total_refunded_gmv_abs  orphans  dup_orig_ids  refund_gt_orig  full_refunds_100pct  min_pct  max_pct
             10005              3374553.45      0.0             0             0.0                 66.0     20.0    100.0

### `refund_lag_hours`
```sql
SELECT DATE_DIFF('second', CAST(o.created_at_ist AS TIMESTAMP), CAST(r.created_at_ist AS TIMESTAMP)) / 3600.0 AS diff_hours,
                   COUNT(*) AS refund_rows
            FROM fact_refunds r JOIN fact_orders o ON r.original_order_id = o.order_id
            GROUP BY diff_hours;
```
 diff_hours  refund_rows
        6.0        10005

### `post_launch_refund_gmv_rates`
```sql
WITH g AS (
                SELECT SUM(CASE WHEN EXTRACT(HOUR FROM CAST(created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN gmv ELSE 0 END) AS n_gmv,
                       SUM(CASE WHEN EXTRACT(HOUR FROM CAST(created_at_ist AS TIMESTAMP)) NOT BETWEEN 0 AND 3 THEN gmv ELSE 0 END) AS d_gmv
                FROM fact_orders WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-09-28 00:00:00'
            ),
            r AS (
                SELECT SUM(CASE WHEN EXTRACT(HOUR FROM CAST(o.created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS rn_orig,
                       SUM(CASE WHEN EXTRACT(HOUR FROM CAST(o.created_at_ist AS TIMESTAMP)) NOT BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS rd_orig,
                       SUM(CASE WHEN EXTRACT(HOUR FROM CAST(r.created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS rn_evt,
                       SUM(CASE WHEN EXTRACT(HOUR FROM CAST(r.created_at_ist AS TIMESTAMP)) NOT BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS rd_evt
                FROM fact_refunds r JOIN fact_orders o ON r.original_order_id = o.order_id
                WHERE CAST(o.created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-09-28 00:00:00'
            )
            SELECT ROUND(100.0 * r.rn_orig / g.n_gmv, 2) AS night_rate_orig_pct,
                   ROUND(100.0 * r.rd_orig / g.d_gmv, 2) AS day_rate_orig_pct,
                   ROUND(100.0 * r.rn_evt / g.n_gmv, 2) AS night_rate_evt_pct,
                   ROUND(100.0 * r.rd_evt / g.d_gmv, 2) AS day_rate_evt_pct
            FROM g CROSS JOIN r;
```
 night_rate_orig_pct  day_rate_orig_pct  night_rate_evt_pct  day_rate_evt_pct
                2.72               1.81                3.63              1.66

## 08_experiment_assignment_validation
### `exp_integrity`
```sql
SELECT COUNT(*) AS total_rows, COUNT(DISTINCT customer_id) AS distinct_cust,
                   COUNT(*) - COUNT(DISTINCT customer_id) AS dup_assign,
                   SUM(CASE WHEN experiment_group NOT IN ('control','free_delivery') THEN 1 ELSE 0 END) AS invalid_groups
            FROM dim_experiment_assignment;
```
 total_rows  distinct_cust  dup_assign  invalid_groups
      42000          42000           0             0.0

### `exp_timing_vs_orders`
```sql
SELECT SUM(CASE WHEN CAST(f.created_at_ist AS TIMESTAMP) < CAST(e.assigned_at AS TIMESTAMP) THEN 1 ELSE 0 END) AS all_before_assign,
                   SUM(CASE WHEN CAST(f.created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-09-28 00:00:00'
                             AND CAST(f.created_at_ist AS TIMESTAMP) < CAST(e.assigned_at AS TIMESTAMP) THEN 1 ELSE 0 END) AS pl_before_assign
            FROM fact_orders f LEFT JOIN dim_experiment_assignment e ON f.customer_id = e.customer_id;
```
 all_before_assign  pl_before_assign
          143255.0               0.0

### `night_orders_per_user`
```sql
SELECT e.experiment_group,
                   COUNT(DISTINCT e.customer_id) AS assigned_users,
                   COUNT(f.order_id) AS pl_night_orders,
                   ROUND(1.0 * COUNT(f.order_id) / COUNT(DISTINCT e.customer_id), 6) AS night_orders_per_user
            FROM dim_experiment_assignment e
            LEFT JOIN fact_orders f ON e.customer_id = f.customer_id
              AND CAST(f.created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-09-28 00:00:00'
              AND EXTRACT(HOUR FROM CAST(f.created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3
            GROUP BY e.experiment_group ORDER BY e.experiment_group;
```
experiment_group  assigned_users  pl_night_orders  night_orders_per_user
         control           20902            13589               0.650129
   free_delivery           21098            15754               0.746706

## 09_reconciliation
### `row_reconciliation`
```sql
WITH c AS (
                SELECT (SELECT COUNT(*) FROM raw_orders) AS raw_rows,
                       (SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders) AS dup_excess,
                       (SELECT COUNT(*) FROM excluded_test_orders) AS test_unique,
                       (SELECT COUNT(*) FROM fact_orders) AS delivered,
                       (SELECT COUNT(*) FROM fact_refunds) AS refunds,
                       (SELECT COUNT(*) FROM cancelled_orders) AS cancelled
            )
            SELECT raw_rows, dup_excess, test_unique, delivered, refunds, cancelled,
                   (dup_excess + test_unique + delivered + refunds + cancelled) AS reconciled_total,
                   raw_rows - (dup_excess + test_unique + delivered + refunds + cancelled) AS diff
            FROM c;
```
 raw_rows  dup_excess  test_unique  delivered  refunds  cancelled  reconciled_total  diff
   340249        3702          900     316981    10005       8661            340249     0

## 10_final_validation
### `final_suite`
```sql
SELECT '01_dup_order_id_in_fact_orders' AS chk, COUNT(*) - COUNT(DISTINCT order_id) AS actual, 0 AS expected,
                   CASE WHEN COUNT(*) - COUNT(DISTINCT order_id) = 0 THEN 'PASS' ELSE 'FAIL' END AS status FROM fact_orders
            UNION ALL SELECT '02_non_delivered_in_fact_orders', SUM(CASE WHEN status <> 'DELIVERED' THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN status <> 'DELIVERED' THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_orders
            UNION ALL SELECT '03_test_rows_in_fact_orders', SUM(CASE WHEN is_test THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN is_test THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_orders
            UNION ALL SELECT '04_null_ist_ts_in_fact_orders', SUM(CASE WHEN created_at_ist IS NULL THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN created_at_ist IS NULL THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_orders
            UNION ALL SELECT '05_non_canonical_city_in_fact_orders', SUM(CASE WHEN city NOT IN ('Bengaluru','Gurugram','Hyderabad','Mumbai') THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN city NOT IN ('Bengaluru','Gurugram','Hyderabad','Mumbai') THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_orders
            UNION ALL SELECT '06_refund_rows_in_fact_orders', SUM(CASE WHEN status='REFUNDED' OR gmv < 0 THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN status='REFUNDED' OR gmv < 0 THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_orders
            UNION ALL SELECT '07_refunds_without_delivered_original', SUM(CASE WHEN o.order_id IS NULL THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN o.order_id IS NULL THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END
                   FROM fact_refunds r LEFT JOIN fact_orders o ON r.original_order_id = o.order_id
            UNION ALL SELECT '08_dup_original_ids_in_fact_refunds', COUNT(*) - COUNT(DISTINCT original_order_id), 0,
                   CASE WHEN COUNT(*) - COUNT(DISTINCT original_order_id)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_refunds
            UNION ALL SELECT '09_delivered_null_delivered_minutes', SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_orders
            UNION ALL SELECT '10_pre_launch_night_delivered',
                   SUM(CASE WHEN CAST(created_at_ist AS TIMESTAMP) < TIMESTAMP '2026-09-28 00:00:00' AND EXTRACT(HOUR FROM CAST(created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN CAST(created_at_ist AS TIMESTAMP) < TIMESTAMP '2026-09-28 00:00:00' AND EXTRACT(HOUR FROM CAST(created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END FROM fact_orders
            UNION ALL SELECT '11_night_orders_non_night_stores',
                   SUM(CASE WHEN EXTRACT(HOUR FROM CAST(f.created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 AND NOT s.night_enabled THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN EXTRACT(HOUR FROM CAST(f.created_at_ist AS TIMESTAMP)) BETWEEN 0 AND 3 AND NOT s.night_enabled THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END
                   FROM fact_orders f LEFT JOIN dim_stores s ON f.store_id = s.store_id
            UNION ALL SELECT '12_non_refund_orders_after_cutoff',
                   (SELECT COUNT(*) FROM fact_orders WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-11-23 00:00:00')
                 + (SELECT COUNT(*) FROM cancelled_orders WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-11-23 00:00:00'), 0,
                   CASE WHEN (SELECT COUNT(*) FROM fact_orders WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-11-23 00:00:00')
                           + (SELECT COUNT(*) FROM cancelled_orders WHERE CAST(created_at_ist AS TIMESTAMP) >= TIMESTAMP '2026-11-23 00:00:00')=0 THEN 'PASS' ELSE 'FAIL' END
            UNION ALL SELECT '13_refund_gt_original_gmv', SUM(CASE WHEN ABS(r.gmv) > o.gmv + 1e-6 THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN ABS(r.gmv) > o.gmv + 1e-6 THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END
                   FROM fact_refunds r JOIN fact_orders o ON r.original_order_id = o.order_id
            UNION ALL SELECT '14_refund_earlier_than_original', SUM(CASE WHEN CAST(r.created_at_ist AS TIMESTAMP) < CAST(o.created_at_ist AS TIMESTAMP) THEN 1 ELSE 0 END), 0,
                   CASE WHEN SUM(CASE WHEN CAST(r.created_at_ist AS TIMESTAMP) < CAST(o.created_at_ist AS TIMESTAMP) THEN 1 ELSE 0 END)=0 THEN 'PASS' ELSE 'FAIL' END
                   FROM fact_refunds r JOIN fact_orders o ON r.original_order_id = o.order_id
            UNION ALL SELECT '15_dup_experiment_assignments', COUNT(*) - COUNT(DISTINCT customer_id), 0,
                   CASE WHEN COUNT(*) - COUNT(DISTINCT customer_id)=0 THEN 'PASS' ELSE 'FAIL' END FROM dim_experiment_assignment
            UNION ALL SELECT '16_unreconciled_raw_rows',
                   (SELECT COUNT(*) FROM raw_orders)
                 - ((SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders)
                  + (SELECT COUNT(*) FROM excluded_test_orders)
                  + (SELECT COUNT(*) FROM fact_orders)
                  + (SELECT COUNT(*) FROM fact_refunds)
                  + (SELECT COUNT(*) FROM cancelled_orders)), 0,
                   CASE WHEN (SELECT COUNT(*) FROM raw_orders)
                           - ((SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders)
                            + (SELECT COUNT(*) FROM excluded_test_orders)
                            + (SELECT COUNT(*) FROM fact_orders)
                            + (SELECT COUNT(*) FROM fact_refunds)
                            + (SELECT COUNT(*) FROM cancelled_orders))=0 THEN 'PASS' ELSE 'FAIL' END;
```
                                  chk  actual  expected status
       01_dup_order_id_in_fact_orders     0.0         0   PASS
      02_non_delivered_in_fact_orders     0.0         0   PASS
          03_test_rows_in_fact_orders     0.0         0   PASS
        04_null_ist_ts_in_fact_orders     0.0         0   PASS
 05_non_canonical_city_in_fact_orders     0.0         0   PASS
        06_refund_rows_in_fact_orders     0.0         0   PASS
07_refunds_without_delivered_original     0.0         0   PASS
  08_dup_original_ids_in_fact_refunds     0.0         0   PASS
  09_delivered_null_delivered_minutes     0.0         0   PASS
        10_pre_launch_night_delivered     0.0         0   PASS
     11_night_orders_non_night_stores     0.0         0   PASS
    12_non_refund_orders_after_cutoff     0.0         0   PASS
            13_refund_gt_original_gmv     0.0         0   PASS
      14_refund_earlier_than_original     0.0         0   PASS
        15_dup_experiment_assignments     0.0         0   PASS
             16_unreconciled_raw_rows     0.0         0   PASS
