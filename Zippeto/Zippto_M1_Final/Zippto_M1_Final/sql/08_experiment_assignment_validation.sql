
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT customer_id) AS distinct_customers,
    COUNT(*) - COUNT(DISTINCT customer_id) AS duplicate_assignments,
    SUM(CASE WHEN experiment_group NOT IN ('control', 'free_delivery') THEN 1 ELSE 0 END) AS invalid_groups,
    SUM(CASE WHEN assigned_at IS NULL THEN 1 ELSE 0 END) AS null_assigned_at
FROM dim_experiment_assignment;


SELECT experiment_group, assigned_at, COUNT(*) AS customer_count
FROM dim_experiment_assignment
GROUP BY experiment_group, assigned_at
ORDER BY experiment_group, assigned_at;


SELECT c.city, e.experiment_group, COUNT(*) AS customer_count
FROM dim_experiment_assignment e
INNER JOIN dim_customers c ON e.customer_id = c.customer_id
GROUP BY c.city, e.experiment_group
ORDER BY c.city, e.experiment_group;


SELECT
    SUM(CASE WHEN f.created_at_ist < e.assigned_at THEN 1 ELSE 0 END) AS all_delivered_before_assign,
    SUM(CASE WHEN f.created_at_ist >= '2026-09-28 00:00:00' AND f.created_at_ist < e.assigned_at THEN 1 ELSE 0 END) AS post_launch_before_assign,
    SUM(CASE WHEN HOUR(f.created_at_ist) BETWEEN 0 AND 3 AND f.created_at_ist < e.assigned_at THEN 1 ELSE 0 END) AS night_before_assign
FROM fact_orders f
LEFT JOIN dim_experiment_assignment e ON f.customer_id = e.customer_id;


SELECT
    e.experiment_group,
    COUNT(DISTINCT e.customer_id) AS assigned_users,
    COUNT(f.order_id) AS post_launch_night_orders,
    ROUND(COUNT(f.order_id) / COUNT(DISTINCT e.customer_id), 6) AS night_orders_per_user
FROM dim_experiment_assignment e
LEFT JOIN fact_orders f
    ON e.customer_id = f.customer_id
   AND f.created_at_ist >= '2026-09-28 00:00:00'
   AND HOUR(f.created_at_ist) BETWEEN 0 AND 3
GROUP BY e.experiment_group
ORDER BY e.experiment_group;
