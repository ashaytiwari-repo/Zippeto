
SELECT 'raw_orders' AS dataset, COUNT(*) AS row_count, COUNT(DISTINCT order_id) AS distinct_pk,
       COUNT(*) - COUNT(DISTINCT order_id) AS dup_pk_excess
FROM raw_orders
UNION ALL
SELECT 'raw_customers', COUNT(*), COUNT(DISTINCT customer_id), COUNT(*) - COUNT(DISTINCT customer_id)
FROM raw_customers
UNION ALL
SELECT 'raw_stores', COUNT(*), COUNT(DISTINCT store_id), COUNT(*) - COUNT(DISTINCT store_id)
FROM raw_stores
UNION ALL
SELECT 'raw_riders', COUNT(*), COUNT(DISTINCT rider_id), COUNT(*) - COUNT(DISTINCT rider_id)
FROM raw_riders
UNION ALL
SELECT 'raw_experiment_assignment', COUNT(*), COUNT(DISTINCT customer_id), COUNT(*) - COUNT(DISTINCT customer_id)
FROM raw_experiment_assignment;


SELECT status, COUNT(*) AS raw_rows,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 4) AS pct_of_raw
FROM raw_orders
GROUP BY status
ORDER BY raw_rows DESC;

SELECT source_system, COUNT(*) AS raw_rows,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM raw_orders), 4) AS pct_of_raw
FROM raw_orders
GROUP BY source_system
ORDER BY raw_rows DESC;

ct
SELECT city AS city_raw,
       LENGTH(city) AS char_len,
       COUNT(*) AS raw_rows,
       CASE
           WHEN TRIM(LOWER(city)) IN ('bengaluru', 'bangalore', 'blr') THEN 'Bengaluru'
           WHEN TRIM(LOWER(city)) IN ('mumbai', 'bombay') THEN 'Mumbai'
           WHEN TRIM(LOWER(city)) IN ('gurugram', 'gurgaon') THEN 'Gurugram'
           WHEN TRIM(LOWER(city)) IN ('hyderabad', 'hyd') THEN 'Hyderabad'
           ELSE 'UNMAPPED'
       END AS canonical_city,
       CASE
           WHEN BINARY city IN ('Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad') THEN 0
           ELSE 1
       END AS requires_change
FROM raw_orders
GROUP BY BINARY city, LENGTH(city)
ORDER BY canonical_city, city_raw;


SELECT
    MIN(gmv) AS min_gmv, MAX(gmv) AS max_gmv, ROUND(AVG(gmv), 2) AS avg_gmv,
    MIN(discount) AS min_discount, MAX(discount) AS max_discount,
    MIN(delivery_fee) AS min_fee, MAX(delivery_fee) AS max_fee,
    MIN(promised_minutes) AS min_promised, MAX(promised_minutes) AS max_promised,
    MIN(delivered_minutes) AS min_delivered_min, MAX(delivered_minutes) AS max_delivered_min
FROM raw_orders;


SELECT night_enabled, COUNT(*) AS store_count
FROM raw_stores
GROUP BY night_enabled;

SELECT experiment_group, COUNT(*) AS customer_count
FROM raw_experiment_assignment
GROUP BY experiment_group;

SELECT 'raw_customers' AS dim_table, COUNT(DISTINCT city) AS distinct_cities FROM raw_customers
UNION ALL
SELECT 'raw_stores', COUNT(DISTINCT city) FROM raw_stores
UNION ALL
SELECT 'raw_riders', COUNT(DISTINCT city) FROM raw_riders;
