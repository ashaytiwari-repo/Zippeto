

SELECT '01_dup_order_id_in_fact_orders' AS check_name,
       COUNT(*) - COUNT(DISTINCT order_id) AS actual_value, 0 AS expected_value,
       CASE WHEN COUNT(*) - COUNT(DISTINCT order_id) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM fact_orders
UNION ALL
SELECT '02_non_delivered_in_fact_orders',
       SUM(CASE WHEN status <> 'DELIVERED' THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN status <> 'DELIVERED' THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders
UNION ALL
SELECT '03_test_rows_in_fact_orders',
       SUM(CASE WHEN is_test = 1 THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN is_test = 1 THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders
UNION ALL
SELECT '04_null_ist_ts_in_fact_orders',
       SUM(CASE WHEN created_at_ist IS NULL THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN created_at_ist IS NULL THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders
UNION ALL
SELECT '05_non_canonical_city_in_fact_orders',
       SUM(CASE WHEN BINARY city NOT IN ('Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai') THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN BINARY city NOT IN ('Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai') THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders
UNION ALL
SELECT '06_refund_rows_in_fact_orders',
       SUM(CASE WHEN status = 'REFUNDED' OR gmv < 0 THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN status = 'REFUNDED' OR gmv < 0 THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders
UNION ALL
SELECT '07_refunds_without_delivered_original',
       SUM(CASE WHEN o.order_id IS NULL THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN o.order_id IS NULL THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_refunds r LEFT JOIN fact_orders o ON r.original_order_id = o.order_id
UNION ALL
SELECT '08_dup_original_ids_in_fact_refunds',
       COUNT(*) - COUNT(DISTINCT original_order_id), 0,
       CASE WHEN COUNT(*) - COUNT(DISTINCT original_order_id) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_refunds
UNION ALL
SELECT '09_delivered_null_delivered_minutes',
       SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders
UNION ALL
SELECT '10_pre_launch_night_delivered',
       SUM(CASE WHEN created_at_ist < '2026-09-28 00:00:00' AND HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN created_at_ist < '2026-09-28 00:00:00' AND HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders
UNION ALL
SELECT '11_night_orders_non_night_enabled_stores',
       SUM(CASE WHEN HOUR(f.created_at_ist) BETWEEN 0 AND 3 AND s.night_enabled = 0 THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN HOUR(f.created_at_ist) BETWEEN 0 AND 3 AND s.night_enabled = 0 THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_orders f LEFT JOIN dim_stores s ON f.store_id = s.store_id
UNION ALL
SELECT '12_non_refund_orders_after_cutoff',
       (SELECT COUNT(*) FROM fact_orders WHERE created_at_ist >= '2026-11-23 00:00:00')
     + (SELECT COUNT(*) FROM cancelled_orders WHERE created_at_ist >= '2026-11-23 00:00:00'), 0,
       CASE WHEN (SELECT COUNT(*) FROM fact_orders WHERE created_at_ist >= '2026-11-23 00:00:00')
               + (SELECT COUNT(*) FROM cancelled_orders WHERE created_at_ist >= '2026-11-23 00:00:00') = 0
            THEN 'PASS' ELSE 'FAIL' END
UNION ALL
SELECT '13_refund_gt_original_gmv',
       SUM(CASE WHEN ABS(r.gmv) > o.gmv + 0.000001 THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN ABS(r.gmv) > o.gmv + 0.000001 THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_refunds r INNER JOIN fact_orders o ON r.original_order_id = o.order_id
UNION ALL
SELECT '14_refund_earlier_than_original',
       SUM(CASE WHEN r.created_at_ist < o.created_at_ist THEN 1 ELSE 0 END), 0,
       CASE WHEN SUM(CASE WHEN r.created_at_ist < o.created_at_ist THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM fact_refunds r INNER JOIN fact_orders o ON r.original_order_id = o.order_id
UNION ALL
SELECT '15_duplicate_experiment_assignments',
       COUNT(*) - COUNT(DISTINCT customer_id), 0,
       CASE WHEN COUNT(*) - COUNT(DISTINCT customer_id) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM dim_experiment_assignment
UNION ALL
SELECT '16_unreconciled_raw_rows',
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
                + (SELECT COUNT(*) FROM cancelled_orders)) = 0
            THEN 'PASS' ELSE 'FAIL' END;
