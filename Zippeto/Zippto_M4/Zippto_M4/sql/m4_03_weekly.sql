SET SESSION div_precision_increment = 12;
-- Weekly metrics on the SAME 42,000-customer cohort every week (weeks since the common assignment date 2026-09-28; week 8 ends 2026-11-22)
WITH RECURSIVE weeks(wk) AS (SELECT 1 UNION ALL SELECT wk + 1 FROM weeks WHERE wk < 8),
 w AS (SELECT customer_id, wk, COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(vc) AS vc FROM v_orders WHERE is_night AND post GROUP BY customer_id, wk)
SELECT weeks.wk AS week, e.experiment_group AS `group`, COUNT(*) AS customers, SUM(COALESCE(w.orders,0) > 0) AS converters, 100*AVG(COALESCE(w.orders,0) > 0) AS conv_pct, SUM(COALESCE(w.orders,0)) AS orders, AVG(COALESCE(w.orders,0)) AS orders_per_cust,
       SUM(COALESCE(w.gmv,0)) AS gmv, AVG(COALESCE(w.gmv,0)) AS gmv_per_cust, SUM(COALESCE(w.vc,0)) AS vc, AVG(COALESCE(w.vc,0)) AS vc_per_cust
FROM dim_experiment_assignment e CROSS JOIN weeks LEFT JOIN w ON w.customer_id = e.customer_id AND w.wk = weeks.wk GROUP BY weeks.wk, e.experiment_group ORDER BY weeks.wk, e.experiment_group;
