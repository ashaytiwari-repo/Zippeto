SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q8 (supplement). Same definition split by experiment group (note: conditioning on a night order is conditioning on an outcome of the treatment)
WITH c AS (SELECT customer_id, COUNT(*) AS n FROM v_orders WHERE is_night AND since_launch GROUP BY customer_id)
SELECT e.experiment_group AS `group`, COUNT(*) AS night_customers, SUM(c.n >= 2) AS two_plus, 100*SUM(c.n >= 2)/COUNT(*) AS repeat_rate_pct, AVG(c.n) AS orders_per_night_customer
FROM c JOIN dim_experiment_assignment e ON e.customer_id = c.customer_id GROUP BY e.experiment_group ORDER BY e.experiment_group;
