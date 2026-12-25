
SELECT
    SUM(CASE WHEN status NOT IN ('DELIVERED', 'REFUNDED', 'CANCELLED') THEN 1 ELSE 0 END) AS invalid_status,
    SUM(CASE WHEN source_system NOT IN ('app', 'legacy_pos') THEN 1 ELSE 0 END) AS invalid_source,
    SUM(CASE WHEN TRIM(LOWER(city)) NOT IN ('bengaluru', 'bangalore', 'blr', 'mumbai', 'bombay', 'gurugram', 'gurgaon', 'hyderabad', 'hyd') THEN 1 ELSE 0 END) AS unmapped_city,
    SUM(CASE WHEN status IN ('DELIVERED', 'CANCELLED') AND gmv <= 0 THEN 1 ELSE 0 END) AS bad_gmv_sign_pos,
    SUM(CASE WHEN status = 'REFUNDED' AND gmv >= 0 THEN 1 ELSE 0 END) AS bad_gmv_sign_neg,
    SUM(CASE WHEN discount < 0 THEN 1 ELSE 0 END) AS neg_discount,
    SUM(CASE WHEN status IN ('DELIVERED', 'CANCELLED') AND discount > gmv THEN 1 ELSE 0 END) AS discount_gt_gmv,
    SUM(CASE WHEN delivery_fee < 0 THEN 1 ELSE 0 END) AS neg_delivery_fee,
    SUM(CASE WHEN promised_minutes <= 0 THEN 1 ELSE 0 END) AS nonpos_promised,
    SUM(CASE WHEN delivered_minutes < 0 THEN 1 ELSE 0 END) AS neg_delivered_min,
    SUM(CASE WHEN status = 'DELIVERED' AND delivered_minutes IS NULL THEN 1 ELSE 0 END) AS delivered_null_dm,
    SUM(CASE WHEN status IN ('CANCELLED', 'REFUNDED') AND delivered_minutes IS NOT NULL THEN 1 ELSE 0 END) AS non_deliv_with_dm
FROM raw_orders;


SELECT 'raw_test' AS scope, status, COUNT(*) AS rows_cnt, ROUND(SUM(gmv), 2) AS sum_gmv
FROM raw_orders WHERE is_test = 1
GROUP BY status
UNION ALL
SELECT 'dedup_test', status, COUNT(*), ROUND(SUM(gmv), 2)
FROM excluded_test_orders
GROUP BY status;


SELECT
    SUM(CASE WHEN f.created_at_ist < '2026-09-28 00:00:00' AND HOUR(f.created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END) AS pre_launch_night_delivered,
    SUM(CASE WHEN HOUR(f.created_at_ist) BETWEEN 0 AND 3 AND s.night_enabled = 0 THEN 1 ELSE 0 END) AS night_at_non_enabled_store_delivered
FROM fact_orders f
LEFT JOIN dim_stores s ON f.store_id = s.store_id;

SELECT delivery_fee, COUNT(*) AS orders_cnt
FROM fact_orders
GROUP BY delivery_fee
ORDER BY delivery_fee;

SELECT promised_minutes,
       COUNT(*) AS orders_cnt,
       MIN(delivered_minutes) AS min_dm,
       MAX(delivered_minutes) AS max_dm,
       ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END), 2) AS on_time_pct
FROM fact_orders
GROUP BY promised_minutes
ORDER BY promised_minutes;

SELECT
    ROUND((SELECT SUM(gmv) FROM fact_orders), 2) AS delivered_gmv_all,
    ROUND((SELECT SUM(ABS(gmv)) FROM fact_refunds), 2) AS refunded_gmv_all_abs,
    ROUND((SELECT SUM(gmv) FROM fact_orders) - (SELECT SUM(ABS(gmv)) FROM fact_refunds), 2) AS net_gmv_all;
