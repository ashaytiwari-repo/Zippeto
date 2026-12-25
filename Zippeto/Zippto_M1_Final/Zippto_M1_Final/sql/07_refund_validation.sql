
SELECT
    COUNT(*) AS clean_refund_rows,
    ROUND(SUM(ABS(r.gmv)), 2) AS total_refunded_gmv_abs,
    SUM(CASE WHEN o.order_id IS NULL THEN 1 ELSE 0 END) AS orphans_no_delivered_orig,
    COUNT(*) - COUNT(DISTINCT r.original_order_id) AS dup_original_ids,
    SUM(CASE WHEN ABS(r.gmv) > o.gmv + 0.000001 THEN 1 ELSE 0 END) AS refund_gt_orig_gmv,
    SUM(CASE WHEN ABS(ABS(r.gmv) - o.gmv) < 0.000001 THEN 1 ELSE 0 END) AS full_refunds_100pct,
    ROUND(100.0 * MIN(ABS(r.gmv) / o.gmv), 2) AS min_refund_pct,
    ROUND(100.0 * MAX(ABS(r.gmv) / o.gmv), 2) AS max_refund_pct,
    SUM(CASE WHEN r.customer_id <> o.customer_id OR r.store_id <> o.store_id
               OR r.rider_id <> o.rider_id OR r.city <> o.city THEN 1 ELSE 0 END) AS attr_mismatches
FROM fact_refunds r
LEFT JOIN fact_orders o ON r.original_order_id = o.order_id;


SELECT
    TIMESTAMPDIFF(SECOND, o.created_at_ist, r.created_at_ist) / 3600.0 AS diff_hours,
    COUNT(*) AS refund_rows
FROM fact_refunds r
INNER JOIN fact_orders o ON r.original_order_id = o.order_id
GROUP BY diff_hours
ORDER BY diff_hours;


WITH pl_gmv AS (
    SELECT
        SUM(CASE WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN gmv ELSE 0 END) AS orig_night_gmv,
        SUM(CASE WHEN HOUR(created_at_ist) NOT BETWEEN 0 AND 3 THEN gmv ELSE 0 END) AS orig_day_gmv
    FROM fact_orders
    WHERE created_at_ist >= '2026-09-28 00:00:00'
),
pl_refs AS (
    SELECT
        SUM(CASE WHEN HOUR(o.created_at_ist) BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS ref_orig_night,
        SUM(CASE WHEN HOUR(o.created_at_ist) NOT BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS ref_orig_day,
        SUM(CASE WHEN HOUR(r.created_at_ist) BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS ref_evt_night,
        SUM(CASE WHEN HOUR(r.created_at_ist) NOT BETWEEN 0 AND 3 THEN ABS(r.gmv) ELSE 0 END) AS ref_evt_day
    FROM fact_refunds r
    INNER JOIN fact_orders o ON r.original_order_id = o.order_id
    WHERE o.created_at_ist >= '2026-09-28 00:00:00'
)
SELECT
    ROUND(100.0 * r.ref_orig_night / g.orig_night_gmv, 2) AS night_rate_orig_time_pct,
    ROUND(100.0 * r.ref_orig_day / g.orig_day_gmv, 2) AS day_rate_orig_time_pct,
    ROUND(100.0 * r.ref_evt_night / g.orig_night_gmv, 2) AS night_rate_evt_time_pct,
    ROUND(100.0 * r.ref_evt_day / g.orig_day_gmv, 2) AS day_rate_evt_time_pct
FROM pl_gmv g CROSS JOIN pl_refs r;
