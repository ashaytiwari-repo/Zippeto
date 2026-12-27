
SELECT
    source_system,
    CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END AS ends_with_z,
    COUNT(*) AS raw_rows
FROM raw_orders
GROUP BY source_system, ends_with_z
ORDER BY source_system, ends_with_z;


SELECT
    MIN(ist_ts) AS min_created_at_ist,
    MAX(ist_ts) AS max_created_at_ist
FROM (
    SELECT
        CASE
            WHEN source_system = 'legacy_pos' THEN
                DATE_ADD(STR_TO_DATE(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s'), INTERVAL 330 MINUTE)
            ELSE
                STR_TO_DATE(created_at, '%Y-%m-%d %H:%i:%s')
        END AS ist_ts
    FROM raw_orders
) t;


SELECT
    DATE_FORMAT(STR_TO_DATE(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s'), '%H:%i') AS utc_hhmm,
    COUNT(*) AS raw_rows,
    MIN(created_at) AS sample_utc
FROM raw_orders
WHERE source_system = 'legacy_pos'
  AND DATE_FORMAT(STR_TO_DATE(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s'), '%H:%i')
      IN ('23:59', '00:00', '18:29', '18:30')
GROUP BY utc_hhmm
ORDER BY utc_hhmm;


WITH pl AS (
    SELECT
        order_id,
        created_at_ist,
        STR_TO_DATE(REPLACE(REPLACE(created_at_raw, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s') AS raw_wall_ts,
        CASE WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 1 ELSE 0 END AS true_night,
        CASE WHEN HOUR(STR_TO_DATE(REPLACE(REPLACE(created_at_raw, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%i:%s')) BETWEEN 0 AND 3 THEN 1 ELSE 0 END AS wrong_night
    FROM fact_orders
    WHERE created_at_ist >= '2026-09-28 00:00:00'
)
SELECT
    COUNT(*) AS post_launch_delivered,
    SUM(true_night) AS true_night_orders,
    ROUND(100.0 * SUM(true_night) / COUNT(*), 4) AS true_night_pct,
    SUM(wrong_night) AS wrong_night_orders,
    ROUND(100.0 * SUM(wrong_night) / COUNT(*), 4) AS wrong_night_pct,
    SUM(CASE WHEN true_night = 1 AND wrong_night = 0 THEN 1 ELSE 0 END) AS true_night_labelled_day,
    SUM(CASE WHEN true_night = 0 AND wrong_night = 1 THEN 1 ELSE 0 END) AS true_day_labelled_night
FROM pl;


SELECT 'fact_orders' AS tbl, COUNT(*) AS post_cutoff_rows
FROM fact_orders WHERE created_at_ist >= '2026-11-23 00:00:00'
UNION ALL
SELECT 'cancelled_orders', COUNT(*)
FROM cancelled_orders WHERE created_at_ist >= '2026-11-23 00:00:00'
UNION ALL
SELECT 'fact_refunds', COUNT(*)
FROM fact_refunds WHERE created_at_ist >= '2026-11-23 00:00:00';
