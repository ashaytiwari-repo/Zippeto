SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q7. Night contribution margin per order by city (fixed cost from all store-nights, zero-order included), ranked best to worst
WITH n AS (SELECT city, COUNT(*) AS night_orders, SUM(net_revenue) AS net_revenue, SUM(cbf) AS cbf FROM v_orders WHERE is_night AND since_launch GROUP BY city),
     s AS (SELECT city, COUNT(*) AS store_nights, SUM(night_orders = 0) AS zero_order_store_nights, SUM(fixed_cost) AS fixed_cost FROM v_store_night GROUP BY city),
     d AS (SELECT city, AVG(cbf) AS day_cm_per_order FROM v_orders WHERE NOT is_night AND since_launch GROUP BY city),
     g AS (SELECT city, SUM(gmv) AS city_gmv_all FROM fact_orders GROUP BY city)
SELECT n.city, n.night_orders, s.store_nights, s.zero_order_store_nights, n.night_orders/s.store_nights AS orders_per_store_night, n.net_revenue, n.cbf, n.cbf/n.night_orders AS cbf_per_order,
       s.fixed_cost, s.fixed_cost/n.night_orders AS fixed_per_order, n.cbf - s.fixed_cost AS cm, (n.cbf - s.fixed_cost)/n.night_orders AS cm_per_order,
       100*(n.cbf - s.fixed_cost)/n.net_revenue AS cm_pct, d.day_cm_per_order, g.city_gmv_all,
       RANK() OVER (ORDER BY (n.cbf - s.fixed_cost)/n.night_orders DESC) AS rank_best_to_worst
FROM n JOIN s USING (city) JOIN d USING (city) JOIN g USING (city) ORDER BY cm_per_order DESC;
