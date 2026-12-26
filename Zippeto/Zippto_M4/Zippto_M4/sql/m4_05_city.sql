SET SESSION div_precision_increment = 12;
-- City x group ITT metrics (city = customer city, which equals the order city on every order)
WITH n AS (SELECT customer_id, COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(vc) AS vc FROM v_orders WHERE is_night AND post GROUP BY customer_id)
SELECT c.city, e.experiment_group AS `group`, COUNT(*) AS customers, 100*AVG(COALESCE(n.orders,0) > 0) AS conv_pct, AVG(COALESCE(n.orders,0)) AS orders_pc, AVG(COALESCE(n.gmv,0)) AS gmv_pc, AVG(COALESCE(n.vc,0)) AS vc_pc
FROM dim_experiment_assignment e JOIN dim_customers c ON c.customer_id = e.customer_id LEFT JOIN n ON n.customer_id = e.customer_id GROUP BY c.city, e.experiment_group ORDER BY c.city, e.experiment_group;
