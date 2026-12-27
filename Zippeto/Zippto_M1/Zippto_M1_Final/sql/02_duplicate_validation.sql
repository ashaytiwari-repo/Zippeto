
SELECT row_cnt, COUNT(*) AS num_order_ids, SUM(row_cnt) AS total_rows, SUM(row_cnt - 1) AS excess_rows
FROM (
    SELECT order_id, COUNT(*) AS row_cnt
    FROM raw_orders
    GROUP BY order_id
    HAVING COUNT(*) > 1
) t
GROUP BY row_cnt
ORDER BY row_cnt;


SELECT SUM(cnt - 1) AS exact_duplicate_excess_rows
FROM (
    SELECT COUNT(*) AS cnt
    FROM raw_orders
    GROUP BY order_id, customer_id, store_id, rider_id, BINARY city,
             BINARY created_at, source_system, status, gmv, discount,
             delivery_fee, COALESCE(promo_code, ''), promised_minutes,
             COALESCE(delivered_minutes, -999), is_test
    HAVING COUNT(*) > 1
) e;


WITH normalized AS (
    SELECT
        order_id, customer_id, store_id, rider_id,
        CASE
            WHEN TRIM(LOWER(city)) IN ('bengaluru', 'bangalore', 'blr') THEN 'Bengaluru'
            WHEN TRIM(LOWER(city)) IN ('mumbai', 'bombay') THEN 'Mumbai'
            WHEN TRIM(LOWER(city)) IN ('gurugram', 'gurgaon') THEN 'Gurugram'
            WHEN TRIM(LOWER(city)) IN ('hyderabad', 'hyd') THEN 'Hyderabad'
        END AS city_norm,
        city AS city_raw,
        created_at AS created_at_raw,
        CASE
            WHEN source_system = 'legacy_pos' THEN
                DATE_ADD(STR_TO_DATE(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s'), INTERVAL 330 MINUTE)
            ELSE
                STR_TO_DATE(created_at, '%Y-%m-%d %H:%i:%s')
        END AS created_at_ist,
        source_system, status, gmv, discount, delivery_fee,
        COALESCE(promo_code, '') AS promo_norm,
        promised_minutes, delivered_minutes, is_test
    FROM raw_orders
),
dup_groups AS (
    SELECT
        order_id,
        COUNT(*) AS row_cnt,
        COUNT(*) - 1 AS excess_rows,
        COUNT(DISTINCT source_system) AS distinct_sources,
        COUNT(DISTINCT BINARY city_raw) AS distinct_raw_cities,
        COUNT(DISTINCT created_at_raw) AS distinct_raw_times,
        MAX(status) AS status,
        MAX(is_test) AS is_test,
        MAX(gmv) AS gmv,

        CASE WHEN COUNT(DISTINCT customer_id) > 1
               OR COUNT(DISTINCT store_id) > 1
               OR COUNT(DISTINCT rider_id) > 1
               OR COUNT(DISTINCT city_norm) > 1
               OR COUNT(DISTINCT created_at_ist) > 1
               OR COUNT(DISTINCT status) > 1
               OR COUNT(DISTINCT ROUND(gmv, 2)) > 1
               OR COUNT(DISTINCT ROUND(discount, 2)) > 1
               OR COUNT(DISTINCT ROUND(delivery_fee, 2)) > 1
               OR COUNT(DISTINCT promo_norm) > 1
               OR COUNT(DISTINCT promised_minutes) > 1
               OR COUNT(DISTINCT COALESCE(delivered_minutes, -999)) > 1
               OR COUNT(DISTINCT is_test) > 1
             THEN 1 ELSE 0 END AS has_conflict
    FROM normalized
    GROUP BY order_id
    HAVING COUNT(*) > 1
)
SELECT
    CASE
        WHEN distinct_sources > 1 THEN 'cross_system_app_legacy'
        WHEN distinct_raw_cities > 1 THEN 'same_system_city_variant'
        WHEN distinct_raw_times = 1 AND distinct_raw_cities = 1 AND has_conflict = 0 THEN 'exact_duplicate'
        ELSE 'other_same_system_variant'
    END AS duplicate_type,
    status,
    SUM(excess_rows) AS excess_rows,
    SUM(has_conflict) AS conflicting_groups
FROM dup_groups
GROUP BY duplicate_type, status
ORDER BY duplicate_type, status;


WITH dup_ids AS (
    SELECT order_id, status, is_test, MAX(gmv) AS gmv, COUNT(*) - 1 AS excess_rows
    FROM raw_orders
    GROUP BY order_id, status, is_test
    HAVING COUNT(*) > 1
)
SELECT
    SUM(CASE WHEN is_test = 0 AND status = 'DELIVERED' THEN excess_rows ELSE 0 END) AS non_test_deliv_excess,
    ROUND(SUM(CASE WHEN is_test = 0 AND status = 'DELIVERED' THEN gmv * excess_rows ELSE 0 END), 2) AS non_test_deliv_gmv_inflation,
    SUM(CASE WHEN is_test = 1 THEN excess_rows ELSE 0 END) AS test_dup_excess,
    SUM(CASE WHEN is_test = 1 AND status = 'DELIVERED' THEN excess_rows ELSE 0 END) AS test_deliv_dup_excess,
    SUM(CASE WHEN is_test = 1 AND status = 'CANCELLED' THEN excess_rows ELSE 0 END) AS test_canc_dup_excess
FROM dup_ids;


WITH app_rows AS (
    SELECT order_id, STR_TO_DATE(created_at, '%Y-%m-%d %H:%i:%s') AS app_wall
    FROM raw_orders WHERE source_system = 'app'
),
leg_rows AS (
    SELECT order_id, STR_TO_DATE(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s') AS leg_wall
    FROM raw_orders WHERE source_system = 'legacy_pos'
)
SELECT TIMESTAMPDIFF(MINUTE, l.leg_wall, a.app_wall) AS wall_diff_minutes, COUNT(*) AS pair_count
FROM app_rows a
INNER JOIN leg_rows l ON a.order_id = l.order_id
GROUP BY wall_diff_minutes
ORDER BY wall_diff_minutes;
