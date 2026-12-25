
SELECT
    SUM(CASE WHEN order_id IS NULL OR order_id = '' THEN 1 ELSE 0 END) AS null_order_id,
    SUM(CASE WHEN customer_id IS NULL OR customer_id = '' THEN 1 ELSE 0 END) AS null_customer_id,
    SUM(CASE WHEN store_id IS NULL OR store_id = '' THEN 1 ELSE 0 END) AS null_store_id,
    SUM(CASE WHEN rider_id IS NULL OR rider_id = '' THEN 1 ELSE 0 END) AS null_rider_id,
    SUM(CASE WHEN city IS NULL OR city = '' THEN 1 ELSE 0 END) AS null_city,
    SUM(CASE WHEN created_at IS NULL OR created_at = '' THEN 1 ELSE 0 END) AS null_created_at,
    SUM(CASE WHEN source_system IS NULL OR source_system = '' THEN 1 ELSE 0 END) AS null_source_system,
    SUM(CASE WHEN status IS NULL OR status = '' THEN 1 ELSE 0 END) AS null_status,
    SUM(CASE WHEN gmv IS NULL THEN 1 ELSE 0 END) AS null_gmv,
    SUM(CASE WHEN discount IS NULL THEN 1 ELSE 0 END) AS null_discount,
    SUM(CASE WHEN delivery_fee IS NULL THEN 1 ELSE 0 END) AS null_delivery_fee,
    SUM(CASE WHEN promo_code IS NULL OR promo_code = '' THEN 1 ELSE 0 END) AS null_promo_code,
    SUM(CASE WHEN promised_minutes IS NULL THEN 1 ELSE 0 END) AS null_promised_minutes,
    SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END) AS null_delivered_minutes,
    SUM(CASE WHEN is_test IS NULL THEN 1 ELSE 0 END) AS null_is_test
FROM raw_orders;


SELECT
    status,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN delivered_minutes IS NULL THEN 1 ELSE 0 END) AS null_dm,
    SUM(CASE WHEN delivered_minutes IS NOT NULL THEN 1 ELSE 0 END) AS non_null_dm
FROM raw_orders
GROUP BY status
ORDER BY status;



SELECT
    COALESCE(NULLIF(promo_code, ''), '<NULL>') AS promo_code_grp,
    COUNT(*) AS raw_rows,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 4) AS pct_of_raw,
    MIN(discount) AS min_discount,
    MAX(discount) AS max_discount,
    SUM(CASE WHEN discount = 0 THEN 1 ELSE 0 END) AS zero_discount_rows,
    SUM(CASE WHEN discount > 0 THEN 1 ELSE 0 END) AS pos_discount_rows
FROM raw_orders
GROUP BY promo_code_grp
ORDER BY raw_rows DESC;


SELECT 'raw_customers' AS tbl,
       SUM(CASE WHEN customer_id IS NULL OR city IS NULL OR signup_date IS NULL THEN 1 ELSE 0 END) AS rows_with_null
FROM raw_customers
UNION ALL
SELECT 'raw_stores',
       SUM(CASE WHEN store_id IS NULL OR city IS NULL OR night_enabled IS NULL THEN 1 ELSE 0 END)
FROM raw_stores
UNION ALL
SELECT 'raw_riders',
       SUM(CASE WHEN rider_id IS NULL OR city IS NULL THEN 1 ELSE 0 END)
FROM raw_riders
UNION ALL
SELECT 'raw_experiment_assignment',
       SUM(CASE WHEN customer_id IS NULL OR experiment_group IS NULL OR assigned_at IS NULL THEN 1 ELSE 0 END)
FROM raw_experiment_assignment;
