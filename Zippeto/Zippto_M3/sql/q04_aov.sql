SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q4. AOV = delivered GMV / delivered orders (gross basket value, not net revenue per order)
WITH s AS (
  SELECT 'all_16_weeks' AS scope, SUM(is_night) AS night_orders, SUM(is_night*gmv) AS night_gmv, SUM(1-is_night) AS day_orders, SUM((1-is_night)*gmv) AS day_gmv FROM v_orders
  UNION ALL SELECT 'since_launch', SUM(is_night), SUM(is_night*gmv), SUM(1-is_night), SUM((1-is_night)*gmv) FROM v_orders WHERE since_launch)
SELECT scope, night_orders, night_gmv, night_gmv/night_orders AS night_aov, day_orders, day_gmv, day_gmv/day_orders AS day_aov,
       night_gmv/night_orders - day_gmv/day_orders AS abs_diff, 100*((night_gmv/night_orders)/(day_gmv/day_orders) - 1) AS pct_diff FROM s;
