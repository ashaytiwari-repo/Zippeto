
WITH non_test AS (
    SELECT order_id, customer_id, store_id, rider_id, city, status FROM fact_orders
    UNION ALL
    SELECT order_id, customer_id, store_id, rider_id, city, status FROM fact_refunds
    UNION ALL
    SELECT order_id, customer_id, store_id, rider_id, city, status FROM cancelled_orders
)
SELECT
    'customer_id -> dim_customers' AS relationship,
    COUNT(*) AS rows_checked,
    SUM(CASE WHEN c.customer_id IS NULL THEN 1 ELSE 0 END) AS orphans,
    SUM(CASE WHEN c.customer_id IS NOT NULL AND n.city <> c.city THEN 1 ELSE 0 END) AS city_mismatches
FROM non_test n
LEFT JOIN dim_customers c ON n.customer_id = c.customer_id
UNION ALL
SELECT
    'store_id -> dim_stores',
    COUNT(*),
    SUM(CASE WHEN s.store_id IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN s.store_id IS NOT NULL AND n.city <> s.city THEN 1 ELSE 0 END)
FROM non_test n
LEFT JOIN dim_stores s ON n.store_id = s.store_id
UNION ALL
SELECT
    'rider_id -> dim_riders',
    COUNT(*),
    SUM(CASE WHEN r.rider_id IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN r.rider_id IS NOT NULL AND n.city <> r.city THEN 1 ELSE 0 END)
FROM non_test n
LEFT JOIN dim_riders r ON n.rider_id = r.rider_id
UNION ALL
SELECT
    'customer_id -> dim_experiment_assignment',
    COUNT(*),
    SUM(CASE WHEN e.customer_id IS NULL THEN 1 ELSE 0 END),
    NULL
FROM non_test n
LEFT JOIN dim_experiment_assignment e ON n.customer_id = e.customer_id;


    COUNT(*) AS test_rows,
    SUM(CASE WHEN c.customer_id IS NULL THEN 1 ELSE 0 END) AS cust_orphans,
    SUM(CASE WHEN s.store_id IS NULL THEN 1 ELSE 0 END) AS store_orphans,
    SUM(CASE WHEN r.rider_id IS NULL THEN 1 ELSE 0 END) AS rider_orphans,
    SUM(CASE WHEN e.customer_id IS NULL THEN 1 ELSE 0 END) AS exp_orphans
FROM excluded_test_orders t
LEFT JOIN dim_customers c ON t.customer_id = c.customer_id
LEFT JOIN dim_stores s ON t.store_id = s.store_id
LEFT JOIN dim_riders r ON t.rider_id = r.rider_id
LEFT JOIN dim_experiment_assignment e ON t.customer_id = e.customer_id;


SELECT 'customers_no_delivered' AS metric,
       COUNT(*) AS cnt
FROM dim_customers c
LEFT JOIN (SELECT DISTINCT customer_id FROM fact_orders) f ON c.customer_id = f.customer_id
WHERE f.customer_id IS NULL
UNION ALL
SELECT 'stores_no_delivered', COUNT(*)
FROM dim_stores s
LEFT JOIN (SELECT DISTINCT store_id FROM fact_orders) f ON s.store_id = f.store_id
WHERE f.store_id IS NULL
UNION ALL
SELECT 'riders_no_delivered', COUNT(*)
FROM dim_riders r
LEFT JOIN (SELECT DISTINCT rider_id FROM fact_orders) f ON r.rider_id = f.rider_id
WHERE f.rider_id IS NULL;
