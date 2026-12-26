SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q10 (categories). Keep the app row (else the earliest); classify each removed row against the kept row.
WITH x AS (SELECT raw_id, order_id, source_system, status, CONCAT_WS('|',customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test) AS sig,
                  ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY (source_system <> 'app'), raw_id) AS rn FROM raw_orders),
     c AS (SELECT r.status, CASE WHEN r.source_system <> k.source_system THEN 'Cross-system copy' WHEN r.sig = k.sig THEN 'Exact duplicate' ELSE 'Same-system city variant' END AS category
           FROM x r JOIN x k ON k.order_id = r.order_id AND k.rn = 1 WHERE r.rn > 1)
SELECT category, SUM(status='CANCELLED') AS CANCELLED, SUM(status='DELIVERED') AS DELIVERED, SUM(status='REFUNDED') AS REFUNDED, COUNT(*) AS Total FROM c GROUP BY category
UNION ALL SELECT 'Total', SUM(status='CANCELLED'), SUM(status='DELIVERED'), SUM(status='REFUNDED'), COUNT(*) FROM c ORDER BY category = 'Total', category;
