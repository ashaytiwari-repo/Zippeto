SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q3. Night (00:00-03:59 IST) share of delivered orders; all 16 weeks and since launch
SELECT 'all_16_weeks' AS scope, SUM(is_night) AS night_orders, SUM(1-is_night) AS day_orders, COUNT(*) AS total_orders, 100*SUM(is_night)/COUNT(*) AS night_share_pct, 100*SUM(1-is_night)/COUNT(*) AS day_share_pct FROM v_orders
UNION ALL
SELECT 'since_launch', SUM(is_night), SUM(1-is_night), COUNT(*), 100*SUM(is_night)/COUNT(*), 100*SUM(1-is_night)/COUNT(*) FROM v_orders WHERE since_launch;
