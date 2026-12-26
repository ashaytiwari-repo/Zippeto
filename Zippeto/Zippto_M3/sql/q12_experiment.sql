SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q12. Intention to treat: every assigned customer (LEFT JOIN keeps zero-order customers). Contribution = before fixed store cost (fixed cost does not vary with a customer's orders).
WITH pc AS (
  SELECT e.customer_id, e.experiment_group AS grp,
         COALESCE(SUM(o.is_night AND o.since_launch),0) AS night_orders, COALESCE(SUM(o.since_launch),0) AS all_orders_since_launch, COALESCE(SUM(o.since_launch AND NOT o.is_night),0) AS day_orders,
         COALESCE(SUM(CASE WHEN o.is_night AND o.since_launch THEN o.cbf END),0) AS night_cbf, COALESCE(SUM(CASE WHEN o.since_launch THEN o.cbf END),0) AS total_cbf, COALESCE(SUM(NOT o.since_launch),0) AS pre_launch_orders
  FROM dim_experiment_assignment e LEFT JOIN v_orders o ON o.customer_id = e.customer_id GROUP BY e.customer_id, e.experiment_group),
st AS (
  SELECT 'night_orders' AS metric, grp, COUNT(*) AS n, SUM(night_orders) AS tot, AVG(night_orders) AS m, VAR_SAMP(night_orders) AS v FROM pc GROUP BY grp
  UNION ALL SELECT 'all_orders_since_launch', grp, COUNT(*), SUM(all_orders_since_launch), AVG(all_orders_since_launch), VAR_SAMP(all_orders_since_launch) FROM pc GROUP BY grp
  UNION ALL SELECT 'day_orders', grp, COUNT(*), SUM(day_orders), AVG(day_orders), VAR_SAMP(day_orders) FROM pc GROUP BY grp
  UNION ALL SELECT 'night_cbf', grp, COUNT(*), SUM(night_cbf), AVG(night_cbf), VAR_SAMP(night_cbf) FROM pc GROUP BY grp
  UNION ALL SELECT 'total_cbf', grp, COUNT(*), SUM(total_cbf), AVG(total_cbf), VAR_SAMP(total_cbf) FROM pc GROUP BY grp
  UNION ALL SELECT 'pre_launch_orders', grp, COUNT(*), SUM(pre_launch_orders), AVG(pre_launch_orders), VAR_SAMP(pre_launch_orders) FROM pc GROUP BY grp),
w AS (SELECT metric, MAX(CASE WHEN grp='free_delivery' THEN n END) AS free_customers, MAX(CASE WHEN grp='control' THEN n END) AS control_customers,
             MAX(CASE WHEN grp='free_delivery' THEN tot END) AS free_total, MAX(CASE WHEN grp='control' THEN tot END) AS control_total,
             MAX(CASE WHEN grp='free_delivery' THEN m END) AS free_per_customer, MAX(CASE WHEN grp='control' THEN m END) AS control_per_customer,
             MAX(CASE WHEN grp='free_delivery' THEN v/n END) AS free_var_of_mean, MAX(CASE WHEN grp='control' THEN v/n END) AS control_var_of_mean FROM st GROUP BY metric)
SELECT metric, free_customers, control_customers, free_total, control_total, free_per_customer, control_per_customer, free_per_customer - control_per_customer AS abs_diff,
       100*(free_per_customer/control_per_customer - 1) AS lift_pct,
       (free_per_customer - control_per_customer) - 1.96*SQRT(free_var_of_mean + control_var_of_mean) AS ci_low, (free_per_customer - control_per_customer) + 1.96*SQRT(free_var_of_mean + control_var_of_mean) AS ci_high,
       (free_per_customer - control_per_customer)/SQRT(free_var_of_mean + control_var_of_mean) AS z
FROM w ORDER BY FIELD(metric,'night_orders','all_orders_since_launch','day_orders','night_cbf','total_cbf','pre_launch_orders');
