SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q10. Duplicates in the raw orders file. Groups (repeated order_ids) are NOT the same thing as excess rows (rows to remove).
SELECT COUNT(*) AS raw_rows, COUNT(DISTINCT order_id) AS unique_ids, COUNT(*) - COUNT(DISTINCT order_id) AS excess_rows,
       (SELECT COUNT(*) FROM (SELECT order_id FROM raw_orders GROUP BY order_id HAVING COUNT(*) > 1) g) AS repeated_id_groups,
       (SELECT SUM(n) FROM (SELECT COUNT(*) AS n FROM raw_orders GROUP BY order_id HAVING COUNT(*) > 1) g) AS rows_in_groups,
       (SELECT MAX(n) FROM (SELECT COUNT(*) AS n FROM raw_orders GROUP BY order_id) g) AS max_group,
       100*(COUNT(*) - COUNT(DISTINCT order_id))/COUNT(*) AS pct_removed,
       COUNT(*) - COUNT(DISTINCT CONCAT_WS('|',order_id,customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test)) AS exact_duplicate_rows
FROM raw_orders;
