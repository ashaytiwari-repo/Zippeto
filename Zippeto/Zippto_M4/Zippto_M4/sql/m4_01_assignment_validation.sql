SET SESSION div_precision_increment = 12;
-- Assignment integrity and sample ratio. Chi-square = sum((actual-expected)^2/expected) with expected = N/2, 1 df.
SELECT COUNT(*) AS assignment_rows, COUNT(DISTINCT customer_id) AS unique_customers, COUNT(*) - COUNT(DISTINCT customer_id) AS duplicate_rows,
       (SELECT COUNT(*) FROM (SELECT customer_id FROM dim_experiment_assignment GROUP BY customer_id HAVING COUNT(DISTINCT experiment_group) > 1) x) AS customers_in_both_groups,
       (SELECT COUNT(*) FROM dim_customers c LEFT JOIN dim_experiment_assignment a ON a.customer_id = c.customer_id WHERE a.customer_id IS NULL) AS unassigned_customers,
       (SELECT COUNT(*) FROM fact_orders o LEFT JOIN dim_experiment_assignment a ON a.customer_id = o.customer_id WHERE a.customer_id IS NULL) AS unmatched_orders,
       COUNT(DISTINCT assigned_at) AS distinct_assignment_dates, SUM(experiment_group = 'free_delivery') AS treatment, SUM(experiment_group = 'control') AS control,
       (POW(SUM(experiment_group='free_delivery') - COUNT(*)/2, 2) + POW(SUM(experiment_group='control') - COUNT(*)/2, 2)) / (COUNT(*)/2) AS srm_chi2
FROM dim_experiment_assignment;
