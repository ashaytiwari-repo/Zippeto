SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q8. Night repeat rate = customers with >= 2 delivered night orders / customers with >= 1 delivered night order (night = since launch by construction)
WITH c AS (SELECT customer_id, COUNT(*) AS n, COUNT(DISTINCT DATE(created_at_ist)) AS nights FROM v_orders WHERE is_night AND since_launch GROUP BY customer_id)
SELECT COUNT(*) AS unique_night_customers, SUM(n = 1) AS one_order, SUM(n >= 2) AS two_plus, 100*SUM(n >= 2)/COUNT(*) AS repeat_rate_pct, SUM(n) AS night_orders, SUM(n)/COUNT(*) AS orders_per_night_customer,
       SUM(nights >= 2) AS repeat_on_distinct_nights, 100*SUM(nights >= 2)/COUNT(*) AS repeat_rate_distinct_nights_pct,
       100*COUNT(*)/(SELECT COUNT(*) FROM dim_experiment_assignment) AS share_of_all_customers_pct FROM c;
