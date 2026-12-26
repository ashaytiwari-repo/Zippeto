SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q9. Refund rates by the ORIGINAL order's band (never the refund timestamp). Absolute refund values. One refund per original order, so no GMV duplication.
WITH d AS (SELECT 'since_launch' AS scope, IF(is_night,'Night','Day') AS segment, COUNT(*) AS delivered_orders, SUM(gmv) AS delivered_gmv FROM v_orders WHERE since_launch GROUP BY is_night
           UNION ALL SELECT 'all_16_weeks', IF(is_night,'Night','Day'), COUNT(*), SUM(gmv) FROM v_orders GROUP BY is_night),
     r AS (SELECT 'since_launch' AS scope, IF(o.is_night,'Night','Day') AS segment, COUNT(*) AS refunded_orders, SUM(-f.gmv) AS refund_gmv, AVG(o.gmv) AS avg_refunded_order_gmv, AVG(-f.gmv) AS avg_refund_amount,
                  100*AVG(-f.gmv/o.gmv) AS avg_refund_share_of_order_pct, SUM(-f.gmv >= o.gmv - 0.005) AS full_refunds FROM fact_refunds f JOIN v_orders o ON o.order_id = f.original_order_id WHERE o.since_launch GROUP BY o.is_night
           UNION ALL SELECT 'all_16_weeks', IF(o.is_night,'Night','Day'), COUNT(*), SUM(-f.gmv), AVG(o.gmv), AVG(-f.gmv), 100*AVG(-f.gmv/o.gmv), SUM(-f.gmv >= o.gmv - 0.005) FROM fact_refunds f JOIN v_orders o ON o.order_id = f.original_order_id GROUP BY o.is_night)
SELECT d.scope, d.segment, d.delivered_orders, d.delivered_gmv, r.refunded_orders, r.refund_gmv, 100*r.refund_gmv/d.delivered_gmv AS refund_gmv_rate_pct, 100*r.refunded_orders/d.delivered_orders AS refund_order_rate_pct,
       d.delivered_gmv/d.delivered_orders AS aov, r.avg_refunded_order_gmv, r.avg_refund_amount, r.avg_refund_share_of_order_pct, r.full_refunds
FROM d JOIN r ON r.scope = d.scope AND r.segment = d.segment ORDER BY d.scope DESC, d.segment DESC;
