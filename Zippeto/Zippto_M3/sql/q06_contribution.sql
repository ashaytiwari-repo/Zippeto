SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q6. Contribution margin per order, night vs day, since launch (M2 method).
-- Fixed cost = Rs 2,300 x EVERY night-enabled store-night (v_store_night keeps zero-order store-nights), charged to night only.
WITH o AS (
  SELECT IF(is_night,'Night','Day') AS segment, COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(discount) AS discount, SUM(delivery_fee) AS delivery_fee, SUM(net_revenue) AS net_revenue,
         SUM(rider_cost) AS rider, SUM(packaging_cost) AS packaging, SUM(cbf) AS cbf
  FROM v_orders WHERE since_launch GROUP BY is_night),
f AS (SELECT 'Night' AS segment, SUM(fixed_cost) AS fixed FROM v_store_night UNION ALL SELECT 'Day', 0)
SELECT o.segment, orders, gmv, discount, delivery_fee, net_revenue, rider, packaging, cbf, f.fixed AS fixed, cbf - f.fixed AS cm,
       net_revenue/orders AS net_rev_per_order, rider/orders AS rider_per_order, packaging/orders AS pack_per_order, cbf/orders AS cbf_per_order,
       f.fixed/orders AS fixed_per_order, (cbf - f.fixed)/orders AS cm_per_order, 100*(cbf - f.fixed)/net_revenue AS cm_pct
FROM o JOIN f ON f.segment = o.segment ORDER BY o.segment DESC;
