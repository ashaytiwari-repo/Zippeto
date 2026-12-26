SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q1. Total delivered orders, reconciled to M1: 340,249 = duplicates + test + delivered + refunds + cancelled
SELECT COUNT(*) AS delivered, COUNT(DISTINCT order_id) AS `unique`,
       (SELECT COUNT(*) FROM raw_orders)
       - (SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders)
       - (SELECT COUNT(*) FROM excluded_test_orders) - (SELECT COUNT(*) FROM fact_refunds) - (SELECT COUNT(*) FROM cancelled_orders) AS m1_reconciliation
FROM fact_orders;
