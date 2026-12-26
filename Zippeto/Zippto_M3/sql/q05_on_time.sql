SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q5. On time = delivered_minutes <= promised_minutes. Denominator = delivered orders with valid (non-null, non-negative) times.
SELECT scope, segment, COUNT(*) AS valid_orders, SUM(delivered_minutes <= promised_minutes) AS on_time_orders,
       100*AVG(delivered_minutes <= promised_minutes) AS on_time_pct, 100*(1-AVG(delivered_minutes <= promised_minutes)) AS late_pct,
       GROUP_CONCAT(DISTINCT promised_minutes ORDER BY promised_minutes) AS promise_minutes, AVG(delivered_minutes) AS avg_delivered_minutes,
       100*AVG(delivered_minutes <= 10) AS within_10min_pct, AVG(CASE WHEN delivered_minutes > promised_minutes THEN delivered_minutes - promised_minutes END) AS avg_minutes_late
FROM (SELECT 'all_16_weeks' AS scope, IF(is_night,'Night','Day') AS segment, delivered_minutes, promised_minutes FROM v_orders
      UNION ALL SELECT 'since_launch', IF(is_night,'Night','Day'), delivered_minutes, promised_minutes FROM v_orders WHERE since_launch) x
WHERE delivered_minutes IS NOT NULL AND promised_minutes IS NOT NULL AND delivered_minutes >= 0
GROUP BY scope, segment ORDER BY scope, segment DESC;
