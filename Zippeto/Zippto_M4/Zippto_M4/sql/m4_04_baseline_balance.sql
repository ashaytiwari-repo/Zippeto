SET SESSION div_precision_increment = 12;
-- Pre-assignment covariates by group (strictly before 2026-09-28): tenure, pre-launch orders, GMV, share with >= 1 order
WITH pre AS (SELECT customer_id, COUNT(*) AS pre_orders, SUM(gmv) AS pre_gmv FROM v_orders WHERE NOT post GROUP BY customer_id)
SELECT e.experiment_group AS `group`, COUNT(*) AS customers, AVG(DATEDIFF('2026-09-28', c.signup_date)) AS tenure_days, AVG(COALESCE(p.pre_orders,0)) AS pre_orders, AVG(COALESCE(p.pre_gmv,0)) AS pre_gmv, AVG(p.pre_orders IS NOT NULL) AS share_pre_order,
       SUM(COALESCE(p.pre_orders,0)) AS pre_orders_total
FROM dim_experiment_assignment e JOIN dim_customers c ON c.customer_id = e.customer_id LEFT JOIN pre p ON p.customer_id = e.customer_id GROUP BY e.experiment_group ORDER BY e.experiment_group;
