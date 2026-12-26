SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q11. Timestamps needing UTC->IST correction: rows ending in Z. Impact: reading the raw clock as IST misclassifies night orders (post-launch delivered cohort held constant).
SELECT COUNT(*) AS total, SUM(created_at LIKE '%Z') AS utc_rows, SUM(created_at NOT LIKE '%Z') AS app_rows, 100*SUM(created_at LIKE '%Z')/COUNT(*) AS utc_pct,
       SUM(created_at LIKE '%Z' AND source_system = 'legacy_pos') = SUM(created_at LIKE '%Z') AS z_all_legacy,
       SUM(created_at NOT LIKE '%Z' AND source_system = 'app') = SUM(created_at NOT LIKE '%Z') AS unmarked_all_app FROM raw_orders;
