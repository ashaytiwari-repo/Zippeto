

WITH counts AS (
    SELECT
        (SELECT COUNT(*) FROM raw_orders) AS raw_rows,
        (SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders) AS dup_excess_rows,
        (SELECT COUNT(*) FROM excluded_test_orders) AS unique_test_orders,
        (SELECT COUNT(*) FROM fact_orders) AS delivered_orders,
        (SELECT COUNT(*) FROM fact_refunds) AS refund_rows,
        (SELECT COUNT(*) FROM cancelled_orders) AS cancelled_orders
)
SELECT
    raw_rows,
    dup_excess_rows,
    unique_test_orders,
    delivered_orders,
    refund_rows,
    cancelled_orders,
    (dup_excess_rows + unique_test_orders + delivered_orders + refund_rows + cancelled_orders) AS reconciled_total,
    raw_rows - (dup_excess_rows + unique_test_orders + delivered_orders + refund_rows + cancelled_orders) AS diff
FROM counts;


SELECT
    ROUND((SELECT SUM(gmv) FROM fact_orders), 2) AS clean_delivered_gmv,
    ROUND((SELECT SUM(ABS(gmv)) FROM fact_refunds), 2) AS clean_refunded_gmv_abs,
    ROUND((SELECT SUM(gmv) FROM fact_orders) - (SELECT SUM(ABS(gmv)) FROM fact_refunds), 2) AS clean_net_gmv,
    ROUND((SELECT SUM(gmv) FROM excluded_test_orders WHERE status = 'DELIVERED'), 2) AS excluded_test_deliv_gmv;
