SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q2. Net GMV by city = delivered GMV - refunds, refunds attributed to the ORIGINAL order's city (one refund per original order -> no fan-out)
WITH g AS (SELECT city, SUM(gmv) AS delivered_gmv FROM fact_orders GROUP BY city),
     r AS (SELECT o.city, SUM(-f.gmv) AS refund_amount FROM fact_refunds f JOIN fact_orders o ON o.order_id = f.original_order_id GROUP BY o.city),
     n AS (SELECT g.city, g.delivered_gmv, COALESCE(r.refund_amount,0) AS refund_amount, g.delivered_gmv - COALESCE(r.refund_amount,0) AS net_gmv FROM g LEFT JOIN r ON r.city = g.city)
SELECT city, delivered_gmv, refund_amount, net_gmv, 100*net_gmv/SUM(net_gmv) OVER () AS share_pct, RANK() OVER (ORDER BY net_gmv DESC) AS `rank`
FROM n ORDER BY net_gmv DESC;
