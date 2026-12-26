-- Zippto Night Owl M4: MySQL 8.0 setup. Run from the project root: mysql --local-infile=1 -u root < sql/m4_00_setup.sql
-- WARNING: drops and recreates database zippto_m4.
DROP DATABASE IF EXISTS zippto_m4; CREATE DATABASE zippto_m4 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin; USE zippto_m4;
CREATE TABLE fact_orders (order_id VARCHAR(20) PRIMARY KEY, customer_id VARCHAR(20), store_id VARCHAR(10), rider_id VARCHAR(10), city VARCHAR(20), city_raw VARCHAR(30), created_at_ist DATETIME, created_at_raw VARCHAR(25),
  was_utc_converted VARCHAR(5), source_system VARCHAR(12), status VARCHAR(12), gmv DECIMAL(12,2), discount DECIMAL(12,2), delivery_fee DECIMAL(12,2), promo_code VARCHAR(12), promised_minutes INT, delivered_minutes DECIMAL(6,1), is_test VARCHAR(5), KEY ix_c (customer_id));
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/fact_orders.csv' INTO TABLE fact_orders FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES
 (order_id,customer_id,store_id,rider_id,city,city_raw,created_at_ist,created_at_raw,was_utc_converted,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,@dm,is_test,@s1,@s2,@s3,@s4,@s5) SET delivered_minutes = NULLIF(@dm,'');
CREATE TABLE fact_refunds (original_order_id VARCHAR(20) PRIMARY KEY, refund_id VARCHAR(24), gmv DECIMAL(12,2));
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/fact_refunds.csv' INTO TABLE fact_refunds FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES
 (original_order_id,refund_id,@s1,@s2,@s3,@s4,@s5,@s6,@s7,@s8,@s9,@s10,gmv,@s11,@s12,@s13,@s14,@s15,@s16,@s17,@s18,@s19,@s20,@s21);
CREATE TABLE dim_customers (customer_id VARCHAR(20) PRIMARY KEY, city VARCHAR(20), signup_date DATE);
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/dim_customers.csv' INTO TABLE dim_customers FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (customer_id,city,signup_date);
CREATE TABLE dim_experiment_assignment (customer_id VARCHAR(20), experiment_group VARCHAR(20), assigned_at DATE);   -- deliberately NO primary key: uniqueness is tested, not enforced
LOAD DATA LOCAL INFILE 'inputs/m1_cleaned/dim_experiment_assignment.csv' INTO TABLE dim_experiment_assignment FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (customer_id,experiment_group,assigned_at);
CREATE TABLE cost_params (margin DECIMAL(5,4), packaging DECIMAL(8,2), launch_date DATE); INSERT INTO cost_params VALUES (0.22, 7.00, '2026-09-28');   -- values from inputs/cost/cost_sheet.json
CREATE TABLE cost_rider_by_hour (hr INT PRIMARY KEY, rider_cost DECIMAL(8,2));
LOAD DATA LOCAL INFILE 'inputs/cost/cost_rider_by_hour.csv' INTO TABLE cost_rider_by_hour FIELDS TERMINATED BY ',' LINES TERMINATED BY '\n' IGNORE 1 LINES (hr,rider_cost);
-- one row per delivered order with IST band, exposure week, M2 economics and the refund (joined once: one refund per original order)
CREATE VIEW v_orders AS
SELECT o.order_id, o.customer_id, o.city, o.created_at_ist, o.gmv, o.discount, o.delivery_fee, HOUR(o.created_at_ist) AS hr, (HOUR(o.created_at_ist) < 4) AS is_night, (DATE(o.created_at_ist) >= p.launch_date) AS post,
       FLOOR(DATEDIFF(DATE(o.created_at_ist), p.launch_date)/7) + 1 AS wk, p.margin*(o.gmv-o.discount)+o.delivery_fee AS net_revenue, r.rider_cost, p.packaging AS packaging_cost,
       p.margin*(o.gmv-o.discount)+o.delivery_fee - r.rider_cost - p.packaging AS vc, (f.original_order_id IS NOT NULL) AS refunded, COALESCE(-f.gmv,0) AS refund_amount
FROM fact_orders o CROSS JOIN cost_params p JOIN cost_rider_by_hour r ON r.hr = HOUR(o.created_at_ist) LEFT JOIN fact_refunds f ON f.original_order_id = o.order_id;
