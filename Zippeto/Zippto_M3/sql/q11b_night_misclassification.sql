SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q11 (impact) on the cleaned delivered orders: created_at_raw is the untouched string, created_at_ist the corrected time.
WITH t AS (SELECT was_utc_converted, DATE(created_at_ist) >= '2026-09-28' AS since_launch, HOUR(created_at_ist) < 4 AS true_night,
                  HOUR(STR_TO_DATE(REPLACE(TRIM(TRAILING 'Z' FROM created_at_raw),'T',' '),'%Y-%m-%d %H:%i:%s')) < 4 AS wrong_night FROM fact_orders)
SELECT SUM(was_utc_converted = 'True') AS delivered_utc_rows, SUM(was_utc_converted = 'False') AS delivered_app_rows, SUM(since_launch) AS cohort, SUM(since_launch AND true_night) AS true_night,
       SUM(since_launch AND wrong_night) AS wrong_night, SUM(since_launch AND true_night AND NOT wrong_night) AS night_as_day, SUM(since_launch AND NOT true_night AND wrong_night) AS day_as_night,
       100*SUM(since_launch AND true_night)/SUM(since_launch) AS true_share, 100*SUM(since_launch AND wrong_night)/SUM(since_launch) AS wrong_share, SUM(true_night <> wrong_night) AS all_period_changed_class FROM t;
