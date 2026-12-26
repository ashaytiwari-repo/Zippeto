-- Zippto Night Owl M3: MySQL 8.0 setup. Run from the project root:
--   mysql --local-infile=1 -u root < sql/00_setup.sql
-- WARNING: drops and recreates the database zippto_m3. Binary collation so that raw labels compare exactly.
DROP DATABASE IF EXISTS zippto_m3;
CREATE DATABASE zippto_m3 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
USE zippto_m3;

CREATE TABLE fact_orders (
  order_id VARCHAR(20) PRIMARY KEY, customer_id VARCHAR(20), store_id VARCHAR(10), rider_id VARCHAR(10), city VARCHAR(20), city_raw VARCHAR(30),
  created_at_ist DATETIME, created_at_raw VARCHAR(25), was_utc_converted VARCHAR(5), source_system VARCHAR(12), status VARCHAR(12),
  gmv DECIMAL(12,2), discount DECIMAL(12,2), delivery_fee DECIMAL(12,2), promo_code VARCHAR(12), promised_minutes INT, delivered_minutes DECIMAL(6,1), is_test VARCHAR(5),
  KEY ix_cust (customer_id), KEY ix_store (store_id));
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/fact_orders.csv' INTO TABLE fact_orders FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES
 (order_id,customer_id,store_id,rider_id,city,city_raw,created_at_ist,created_at_raw,was_utc_converted,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,@dm,is_test,@s1,@s2,@s3,@s4,@s5)
 SET delivered_minutes = NULLIF(@dm,'');

-- refunds: order_id is the refund id ('<order>-R'); gmv is negative; created_at_ist is the REFUND time (never used for banding)
CREATE TABLE fact_refunds (original_order_id VARCHAR(20) PRIMARY KEY, refund_id VARCHAR(24), customer_id VARCHAR(20), city VARCHAR(20), refunded_at_ist DATETIME, gmv DECIMAL(12,2));
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/fact_refunds.csv' INTO TABLE fact_refunds FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES
 (original_order_id,refund_id,customer_id,@s1,@s2,city,@s3,refunded_at_ist,@s4,@s5,@s6,@s7,gmv,@s8,@s9,@s10,@s11,@s12,@s13,@s14,@s15,@s16,@s17,@s18);

CREATE TABLE dim_stores (store_id VARCHAR(10) PRIMARY KEY, city VARCHAR(20), night_enabled VARCHAR(5));
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/dim_stores.csv' INTO TABLE dim_stores FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (store_id,city,night_enabled);
CREATE TABLE dim_experiment_assignment (customer_id VARCHAR(20) PRIMARY KEY, experiment_group VARCHAR(20), assigned_at DATE);
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/dim_experiment_assignment.csv' INTO TABLE dim_experiment_assignment FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (customer_id,experiment_group,assigned_at);
CREATE TABLE cancelled_orders (order_id VARCHAR(20) PRIMARY KEY);
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/cancelled_orders.csv' INTO TABLE cancelled_orders FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (order_id,@s1,@s2,@s3,@s4,@s5,@s6,@s7,@s8,@s9,@s10,@s11,@s12,@s13,@s14,@s15,@s16,@s17,@s18,@s19,@s20,@s21,@s22);
CREATE TABLE excluded_test_orders (order_id VARCHAR(20) PRIMARY KEY);
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/excluded_test_orders.csv' INTO TABLE excluded_test_orders FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (order_id,@s1,@s2,@s3,@s4,@s5,@s6,@s7,@s8,@s9,@s10,@s11,@s12,@s13,@s14,@s15,@s16,@s17,@s18,@s19,@s20,@s21,@s22);

-- raw orders (all text, exactly as supplied) for Q10 / Q11
CREATE TABLE raw_orders (raw_id INT AUTO_INCREMENT PRIMARY KEY, order_id VARCHAR(20), customer_id VARCHAR(20), store_id VARCHAR(10), rider_id VARCHAR(10), city VARCHAR(30), created_at VARCHAR(25),
  source_system VARCHAR(12), status VARCHAR(12), gmv VARCHAR(12), discount VARCHAR(12), delivery_fee VARCHAR(12), promo_code VARCHAR(12), promised_minutes VARCHAR(6), delivered_minutes VARCHAR(8), is_test VARCHAR(8), KEY ix_o (order_id));
LOAD DATA LOCAL INFILE 'inputs/raw/orders.csv' INTO TABLE raw_orders FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES
 (order_id,customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,delivered_minutes,@t) SET is_test = TRIM(TRAILING '\r' FROM @t);

-- cost inputs: values from inputs/cost/cost_sheet.json and cost_rider_by_hour.csv (the runner asserts they match the files)
CREATE TABLE cost_params (margin DECIMAL(5,4), packaging DECIMAL(8,2), night_store_cost DECIMAL(10,2), launch_date DATE);
INSERT INTO cost_params VALUES (0.22, 7.00, 2300.00, '2026-09-28');
CREATE TABLE cost_rider_by_hour (hr INT PRIMARY KEY, rider_cost DECIMAL(8,2));
LOAD DATA LOCAL INFILE 'inputs/cost/cost_rider_by_hour.csv' INTO TABLE cost_rider_by_hour FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (hr,rider_cost);

-- shared definitions -------------------------------------------------------------------------------
-- v_orders: one row per delivered order with IST band, launch flag and M2 unit economics
CREATE VIEW v_orders AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.created_at_ist, o.gmv, o.discount, o.delivery_fee, o.promised_minutes, o.delivered_minutes,
       HOUR(o.created_at_ist) AS hr, (HOUR(o.created_at_ist) < 4) AS is_night, (DATE(o.created_at_ist) >= p.launch_date) AS since_launch,
       p.margin*(o.gmv-o.discount)+o.delivery_fee AS net_revenue, r.rider_cost, p.packaging AS packaging_cost,
       p.margin*(o.gmv-o.discount)+o.delivery_fee - r.rider_cost - p.packaging AS cbf
FROM fact_orders o CROSS JOIN cost_params p JOIN cost_rider_by_hour r ON r.hr = HOUR(o.created_at_ist);

-- v_store_night: every night-enabled store x every night from launch to the last observed day, INCLUDING zero-order store-nights
CREATE VIEW v_store_night AS
WITH RECURSIVE nights(night_date) AS (
  SELECT (SELECT launch_date FROM cost_params)
  UNION ALL SELECT night_date + INTERVAL 1 DAY FROM nights WHERE night_date < (SELECT MAX(DATE(created_at_ist)) FROM fact_orders)),
cal AS (SELECT s.store_id, s.city, n.night_date FROM dim_stores s CROSS JOIN nights n WHERE s.night_enabled = 'True'),
agg AS (SELECT store_id, DATE(created_at_ist) AS night_date, COUNT(*) AS night_orders, SUM(cbf) AS cbf FROM v_orders WHERE is_night AND since_launch GROUP BY store_id, DATE(created_at_ist))
SELECT c.store_id, c.city, c.night_date, COALESCE(a.night_orders,0) AS night_orders, COALESCE(a.cbf,0) AS cbf, p.night_store_cost AS fixed_cost
FROM cal c LEFT JOIN agg a ON a.store_id = c.store_id AND a.night_date = c.night_date CROSS JOIN cost_params p;
