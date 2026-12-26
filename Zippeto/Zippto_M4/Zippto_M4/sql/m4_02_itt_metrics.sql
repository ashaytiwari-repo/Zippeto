SET SESSION div_precision_increment = 12;
-- ITT metrics per group over all assigned customers (LEFT JOIN keeps zero-order customers). Night = hour < 4 IST, since assignment.
WITH n AS (SELECT customer_id, COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(net_revenue) AS net_rev, SUM(delivery_fee) AS fee_rev, SUM(rider_cost) AS rider, SUM(packaging_cost) AS pack, SUM(vc) AS vc, SUM(refunded) AS ref_orders, SUM(refund_amount) AS ref_amt
           FROM v_orders WHERE is_night AND post GROUP BY customer_id),
     d AS (SELECT customer_id, COUNT(*) AS day_orders FROM v_orders WHERE NOT is_night AND post GROUP BY customer_id),
     pc AS (SELECT e.experiment_group AS grp, e.customer_id, COALESCE(n.orders,0) AS orders, COALESCE(n.gmv,0) AS gmv, COALESCE(n.net_rev,0) AS net_rev, COALESCE(n.fee_rev,0) AS fee_rev, COALESCE(n.rider,0) AS rider, COALESCE(n.pack,0) AS pack,
                   COALESCE(n.vc,0) AS vc, COALESCE(n.ref_orders,0) AS ref_orders, COALESCE(n.ref_amt,0) AS ref_amt, COALESCE(d.day_orders,0) AS day_orders
            FROM dim_experiment_assignment e LEFT JOIN n ON n.customer_id = e.customer_id LEFT JOIN d ON d.customer_id = e.customer_id)
SELECT grp AS `group`, COUNT(*) AS customers, SUM(orders > 0) AS converters, 100*AVG(orders > 0) AS conversion, SUM(orders) AS orders, AVG(orders) AS orders_per_customer, 100*AVG(orders >= 2) AS two_plus_pct, 100*AVG(orders >= 3) AS three_plus_pct,
       SUM(gmv) AS gmv, SUM(gmv)/SUM(orders) AS aov, AVG(gmv) AS gmv_per_customer, SUM(net_rev) AS net_revenue, SUM(fee_rev) AS fee_revenue, SUM(rider) AS rider_cost, SUM(pack) AS packaging_cost, SUM(vc) AS vc, AVG(vc) AS vc_per_customer,
       SUM(vc)/SUM(orders) AS vc_per_order, 100*SUM(vc)/SUM(net_rev) AS vc_margin_pct, SUM(ref_orders) AS refunded_orders, SUM(ref_amt) AS refund_amount, AVG(fee_rev) AS fee_per_customer, AVG(day_orders) AS day_orders_per_customer
FROM pc GROUP BY grp ORDER BY grp;
