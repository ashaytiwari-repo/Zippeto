# Zippto Night Owl: M3 Business Questions and SQL Analysis

Prepared for the CFO and Growth leadership. Data: M1 cleaned files (`fact_orders` 316,981 rows, `fact_refunds` 10,005 rows) and the raw `orders.csv`; cost inputs from the original dataset. Amounts in Indian rupees (Rs). Every result below was computed twice, in Python and in **MySQL 8.0.46 (executed)**, and the two agree on all 342 compared values (section 7).

## 1. M3 Executive summary

| # | Question | Answer |
|---|---|---|
| Q1 | Total delivered orders | **316,981**, equal to the M1 reconciliation |
| Q2 | City with the highest net GMV | **Bengaluru**: Rs 59,512,052 (33.76% of Rs 176,256,653 net GMV) |
| Q3 | Night share of orders | **9.26%** of all 16 weeks (29,343 of 316,981); **16.89%** of orders since the 28 Sep launch |
| Q4 | AOV night vs day (since launch) | Night **Rs 475.08** vs day **Rs 575.30**: -Rs 100.22 (-17.42%) |
| Q5 | On-time % night vs day (since launch) | Night **80.31%** vs day **66.58%** (+13.73 pp), but night promises 15 minutes and day 10; within 10 minutes: night 28.35% vs day 66.58% |
| Q6 | Contribution margin per order | Night **-Rs 21.52** (after fixed store cost; Rs 48.71 before) vs day **Rs 97.17**; gap Rs 118.70 |
| Q7 | Worst city for night CM per order | **Hyderabad** -Rs 52.14 (Gurugram -Rs 50.65, Mumbai -Rs 9.41, Bengaluru -Rs 1.77) |
| Q8 | Night repeat rate | **85.72%**: 7,687 of 8,968 night customers ordered at night two or more times |
| Q9 | Are night refunds higher? | **Yes.** Refund GMV rate 2.72% vs 1.81%; refunded-order rate 4.62% vs 2.99% |
| Q10 | Duplicate orders found | **3,702** excess rows (1.09% of 340,249 raw rows); 3,702 repeated order IDs, each appearing exactly twice |
| Q11 | Timestamps needing UTC to IST correction | **102,224** legacy POS rows (30.04%); 238,025 app rows already IST |
| Q12 | Did free delivery increase orders per customer? | **Yes**: night orders per assigned customer 0.7467 vs 0.6501 (+14.9%, 95% CI of the difference 0.067 to 0.126); **but** night contribution per customer fell Rs 12.48 (31.0%) |

**What the 12 answers say together.** Night is a small (16.9% of recent orders), lower-value (17.4% smaller baskets), structurally loss-making channel (**-Rs 631,513** since launch) whose loss is concentrated in Hyderabad and Gurugram. Night customers do come back (85.7% repeat), and free delivery raises order frequency, but it lowers contribution because the extra orders do not repay the Rs 25 fee. Night refunds are about 1.5 times day refunds in both measures. Two figures that look favourable (night on-time %, night repeat %) need the context given in Q5 and Q8.

**Cross-checks.** All 32 figures that M1 or M2 already reported were recomputed from the data and **all match**; no discrepancy between the M1 report, the M2 report and the cleaned files was found (section 7).

## 2. Dataset and scope

| Source | Rows | Used for |
|---|---:|---|
| `fact_orders.csv` (M1) | 316,981 | Delivered, de-duplicated, non-test orders with `created_at_ist`; Q1-Q9, Q11 impact, Q12 |
| `fact_refunds.csv` (M1) | 10,005 | Refund transactions linked by `original_order_id`; Q2, Q9 |
| `dim_stores.csv` | 28 | 16 night-enabled stores; fixed-cost calendar (Q6, Q7) |
| `dim_experiment_assignment.csv` | 42,000 | `free_delivery` / `control` (Q12); 21,098 and 20,902 customers, one row per customer |
| `cancelled_orders.csv`, `excluded_test_orders.csv` | 8,661 / 900 | Reconciliation only |
| `orders.csv` (raw) | 340,249 | Q10 and Q11, which are about the raw data |
| `cost_sheet.json`, `cost_rider_by_hour.csv` (raw dataset) | - | 22% margin, Rs 7 packaging per delivered order, Rs 2,300 per night-enabled store per night, Rs 58/42/34/42 rider cost per order by hour |

**Cost sheet inspected:** margin, packaging and rider cost are all **per delivered order**; the Rs 2,300 is a **fixed cost per night-enabled store per night**, charged for every night from launch (28 Sep) to the last observed day (2026-11-22): 16 stores x 56 nights = 896 store-nights, of which **0 had zero orders** (minimum 10 orders). Zero-order store-nights are nevertheless kept in the SQL and Python logic.

**Scope choices.** The night service exists only from 28 Sep 2026, so every night order falls in the last 8 weeks. For night-versus-day comparisons (Q4-Q9, Q12) the headline is **since launch** (like-for-like); the full 16-week figure is shown next to it. Q1-Q3, Q10 and Q11 follow the question's own scope. Night = 00:00-03:59 IST on `created_at_ist`; the band is recomputed from the timestamp, not copied from the M1 flag.

**A trap in the data.** `fact_refunds` has its own `is_night_ist` flag, computed from the *refund* time (refunds are stamped exactly 6 hours after the order). It disagrees with the original order's band on **4,303** of 10,005 refunds, so it is not used. Refunds take city, band and launch period from the original order.

## 3. Business definitions and metric formulas

| Metric | Formula |
|---|---|
| Delivered order | `fact_orders` row (M1: status DELIVERED, de-duplicated, non-test) |
| Net GMV | Delivered GMV - refund amount; refund amount = absolute value of the refund row's GMV, attributed to the original order's city |
| Night order share | Night delivered orders / total delivered orders x 100 |
| AOV | Delivered GMV / delivered orders (gross basket value) |
| On time | `delivered_minutes <= promised_minutes`; denominator = delivered orders with valid times |
| Net revenue / order | 0.22 x (GMV - discount) + delivery fee |
| Contribution before fixed cost (CBF) | Net revenue - rider cost (by order hour) - Rs 7 packaging |
| Contribution margin (CM) | CBF - allocated fixed store cost; allocated = Rs 2,300 / orders of that store-night, over **all** store-nights |
| Night repeat rate | Customers with >= 2 delivered night orders / customers with >= 1 delivered night order |
| Refund GMV rate / refunded-order rate | Refund GMV / delivered GMV; refunded orders / delivered orders, both by the original order's band |
| Intention to treat | All assigned customers, including those with zero orders |

## 4. Answers to the 12 business questions

### Q1. How many total orders were delivered?
**Answer: 316,981.**

*Audit trail:* `fact_orders` (316,981 rows, all unique order IDs) -> no further filter (M1 already removed duplicates, test, cancelled and refund rows) -> count -> 316,981.
*Reconciliation:* 340,249 raw rows - 3,702 duplicate excess - 900 test - 10,005 refunds - 8,661 cancelled = **316,981**. Python and SQL (`COUNT(*)` and the reconciliation computed from the raw, refund, cancelled and test tables) both give 316,981.
*Interpretation:* this is the base for every rate below. *Caveat:* a delivered order that was later refunded is still a delivered order; the refund is netted in Q2 and Q9.

### Q2. Which city generates the highest net GMV?
**Answer: Bengaluru, Rs 59,512,051.51 (33.76% of net GMV).**

| Rank | City | Delivered GMV | Refund amount | Net GMV | % of net GMV |
|---:|---|---:|---:|---:|---:|
| 1 | Bengaluru | Rs 60,680,176.29 | Rs 1,168,124.78 | Rs 59,512,051.51 | 33.76% |
| 2 | Mumbai | Rs 54,955,717.09 | Rs 1,033,065.82 | Rs 53,922,651.27 | 30.59% |
| 3 | Gurugram | Rs 32,270,773.85 | Rs 600,781.04 | Rs 31,669,992.81 | 17.97% |
| 4 | Hyderabad | Rs 31,724,538.97 | Rs 572,581.81 | Rs 31,151,957.16 | 17.67% |

Total delivered GMV Rs 179,631,206.20 - refunds Rs 3,374,553.45 = net GMV Rs 176,256,652.75. 
![Net GMV by city](../charts/q2_net_gmv_city.png)
*Method:* sum delivered GMV by city; join each refund once to its original order (`original_order_id`, one refund per order, so no duplication) and take its city; subtract. Refunds were never classified by the refund row's own city or time.
*Interpretation:* Bengaluru and Mumbai together provide 64.4% of net GMV with half the stores. Bengaluru is also the least loss-making night city (Q7), so the largest city is not the problem; the two cities with the smallest net GMV (17.97% and 17.67%) are the ones with the thinnest night stores (Q7). *Caveat:* 16-week figures; refunds are about 1.88% of GMV.

### Q3. What percentage of total orders happen during night hours?
**Answer: 9.26% of all 16 weeks; 16.89% since launch.**

| Scope | Night orders | Day orders | Total orders | Night share | Day share |
|---|---:|---:|---:|---:|---:|
| all_16_weeks | 29,343 | 287,638 | 316,981 | 9.26% | 90.74% |
| since_launch | 29,343 | 144,383 | 173,726 | 16.89% | 83.11% |

*Method:* hour of `created_at_ist` < 4 = night. All 29,343 night orders occur after launch, so the 16-week share (9.26%) is diluted by 8 weeks in which night delivery did not exist; the since-launch share is the better description of the service. *Interpretation:* about one order in six is now a night order. *Caveat:* correct timezone handling matters here (Q11): with raw UTC clocks read as IST the since-launch share would appear as 13.74%.

### Q4. What is the average order value (AOV) during night vs day?
**Answer (since launch): night Rs 475.08, day Rs 575.30; difference -Rs 100.22 (-17.42%).**

| scope | Night orders | Night GMV | Night AOV | Day orders | Day GMV | Day AOV | Difference | % difference |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all_16_weeks | 29,343 | Rs 13,940,154.26 | Rs 475.08 | 287,638 | Rs 165,691,051.94 | Rs 576.04 | -Rs 100.96 | -17.53% |
| since_launch | 29,343 | Rs 13,940,154.26 | Rs 475.08 | 144,383 | Rs 83,063,651.18 | Rs 575.30 | -Rs 100.22 | -17.42% |

*Method:* delivered GMV / delivered orders; gross of discounts and refunds. AOV is not net revenue per order (night net revenue per order is Rs 113.71, day Rs 138.99). *Interpretation:* night baskets are about 17.4% smaller, which matters because the night cost per order is higher (Q6) and small baskets barely cover it. *Caveat:* AOV says nothing about contribution on its own.

### Q5. What is the on-time delivery percentage during night vs day?
**Answer (since launch): night 80.31% on time (19.69% late), day 66.58% (33.42% late); night is 13.73 percentage points higher.**

| scope | segment | Valid orders (denominator) | On time | On time % | Late % | Promised min | Avg delivered min | Within 10 min % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| all_16_weeks | Night | 29,343 | 23,566 | 80.31% | 19.69% | 15 | 12.51 | 28.35% |
| all_16_weeks | Day | 287,638 | 191,420 | 66.55% | 33.45% | 10 | 9.12 | 66.55% |
| since_launch | Night | 29,343 | 23,566 | 80.31% | 19.69% | 15 | 12.51 | 28.35% |
| since_launch | Day | 144,383 | 96,136 | 66.58% | 33.42% | 10 | 9.12 | 66.58% |

*Denominator:* all delivered orders; **0 rows were excluded** because no delivered order has missing or negative times. *Important:* night orders carry a **15-minute** promise and day orders a **10-minute** promise, so the headline favours night only because its target is looser. Against a common 10-minute standard, only 28.35% of night orders arrive in time versus 66.58% by day, and night takes 3.39 minutes longer on average (12.51 vs 9.12). *Interpretation:* night service is slower in reality; whether the 15-minute promise is a deliberate service-level choice is a business question the data cannot answer. The 16-week day figure (66.55%) is the one M1 reported.

### Q6. What is the contribution margin per order during night vs day?
**Answer (since launch): night -Rs 21.52 per order after fixed store cost (Rs 48.71 before it); day Rs 97.17. Difference Rs 118.70 per order.**

| Item | Night | Day |
|---|---|---|
| Delivered orders | 29,343 | 144,383 |
| GMV | Rs 13,940,154 | Rs 83,063,651 |
| Discounts | Rs 318,079 | Rs 1,693,107 |
| Delivery fees | Rs 339,725 | Rs 2,165,745 |
| Net revenue | Rs 3,336,582 | Rs 20,067,265 |
| Rider cost | Rs 1,701,894 | Rs 5,026,270 |
| Packaging cost | Rs 205,401 | Rs 1,010,681 |
| Contribution before fixed cost | Rs 1,429,287 | Rs 14,030,314 |
| Fixed store cost (all store-nights) | Rs 2,060,800 | Rs 0 |
| Contribution margin | -Rs 631,513 | Rs 14,030,314 |
| Net revenue / order | Rs 113.71 | Rs 138.99 |
| Rider / order | Rs 58.00 | Rs 34.81 |
| Packaging / order | Rs 7.00 | Rs 7.00 |
| CBF / order | Rs 48.71 | Rs 97.17 |
| Fixed cost / order | Rs 70.23 | Rs 0.00 |
| CM / order | -Rs 21.52 | Rs 97.17 |
| CM % | -18.93% | 69.92% |

*Method:* net revenue = 0.22 x (GMV - discount) + fee, per order; rider cost from the order's IST hour (Rs 58 for hours 0-3, Rs 34 for 06-21, Rs 42 for 22-23; hours 04-05 have no orders); packaging Rs 7. Fixed cost = Rs 2,300 x 896 store-nights = Rs 2,060,800, **including zero-order store-nights** (there are none, but the logic is kept), divided over the 29,343 night orders = Rs 70.23 each. Day orders carry no night-store cost.
*Bridge (night):* Rs 113.71 - Rs 58.00 - Rs 7.00 = **Rs 48.71 before fixed cost**; - Rs 70.23 = **-Rs 21.52**. Day: Rs 138.99 - Rs 34.81 - Rs 7.00 = Rs 97.17.
*Interpretation:* every night order is profitable before the store cost, but the fixed cost per order (Rs 70.23) is larger than that profit. Total night contribution is -Rs 631,513. This reproduces the M2 report exactly. *Caveat:* contribution margin, not net profit; day-store and overhead costs are outside the model; refunds are not deducted (M2 treats them as a scenario).

### Q7. Which city has the worst night contribution margin per order?
**Answer: Hyderabad, -Rs 52.14 per night order.**

| Rank | city | night_orders | Orders / store-night | CBF / order | Fixed cost | Fixed / order | Night CM | CM / order | CM % |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Bengaluru | 10,070 | 45.0 | Rs 49.39 | Rs 515,200 | Rs 51.16 | -Rs 17,816 | -Rs 1.77 | -1.55% |
| 2 | Mumbai | 8,973 | 40.1 | Rs 48.01 | Rs 515,200 | Rs 57.42 | -Rs 84,422 | -Rs 9.41 | -8.33% |
| 3 | Gurugram | 5,239 | 23.4 | Rs 47.68 | Rs 515,200 | Rs 98.34 | -Rs 265,380 | -Rs 50.65 | -44.95% |
| 4 | Hyderabad | 5,061 | 22.6 | Rs 49.65 | Rs 515,200 | Rs 101.80 | -Rs 263,896 | -Rs 52.14 | -45.48% |

![Night CM per order by city](../charts/q7_night_cm_city.png)
*Method:* same as Q6 per city; each city's fixed cost is 4 stores x 56 nights x Rs 2,300 = Rs 515,200, spread over that city's night orders; all 224 of each city's store-nights have orders. *Interpretation:* contribution before fixed cost is almost identical in every city (Rs 47.68 to Rs 49.65). The ranking is therefore a **density** ranking: Hyderabad and Gurugram have the same fixed cost but about half the orders per store-night (22.6 and 23.4 vs 45.0), so each order carries Rs 101.80 and Rs 98.34 of fixed cost instead of Rs 51.16. Together they lose Rs 529,276 of the Rs 631,513 night loss (84%). Hyderabad and Gurugram are within Rs 1.49 of each other, so treat them as jointly the weakest. No city is contribution-positive at night. *Caveat:* one store-night cost applies per store, so the result assumes every night-enabled store was open every night (no activation dates exist).

### Q8. What percentage of customers repeat orders during night hours?
**Answer: 85.72% (7,687 of 8,968 night customers placed 2+ delivered night orders).**

| Measure | Value |
|---|---:|
| Unique night customers (denominator) | 8,968 (21.4% of the 42,000 customers) |
| Customers with one night order | 1,281 (14.28%) |
| Customers with two or more | 7,687 |
| **Night repeat rate** | **85.72%** |
| Night orders / orders per night customer | 29,343 / 3.27 (median 3, max 11) |
| Repeat measured on two or more distinct nights (stricter) | 7,652 (85.33%) |

![Night orders per customer](../charts/q8_night_frequency.png)
*Definition and denominator:* customers with at least one delivered night order, so people who never ordered at night are not counted as non-repeaters; 2+ orders is the standard "came back" threshold. *Interpretation:* a high share of night customers return. Three cautions keep this from being read as proof that night "builds habits": (1) **the comparison group matters**: on the same threshold, day customers repeat at 80.2% over the same 8 weeks, and among customers whose first order of that type came in the first four weeks, night repeats at 91.2% vs 88.0% for day, so night is only modestly higher; (2) **time at risk**: customers who first ordered at night in the first four weeks repeat at 91.2%, those who started later at 57.6%, so the overall rate depends on when customers joined; (3) **these customers were already frequent buyers**: 86.3% also ordered by day, and their day order frequency (3.44 per customer) equals that of other customers (3.44). By group, the repeat rate is 88.1% (free delivery) vs 83.3% (control); this is not a clean comparison because it conditions on having ordered, which free delivery itself changes (Q12 gives the clean comparison). Rates by city are within 1.3 points. *Caveat:* 8-week window; no pre-launch night behaviour exists to compare against.

### Q9. Are refunds higher during night hours compared to day hours?
**Answer: Yes, on both measures (since launch). Refund GMV / delivered GMV: night 2.72% vs day 1.81% (+0.91 pp, 1.50x). Refunded orders / delivered orders: night 4.62% vs day 2.99% (+1.63 pp, 1.55x).**

| scope | segment | Delivered orders | Delivered GMV | Refunded orders | Refund GMV | Refund GMV rate | Refunded-order rate | Avg refunded order GMV | Avg refund | Avg refund % of order |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| since_launch | Night | 29,343 | Rs 13,940,154 | 1,357 | Rs 378,998 | 2.72% | 4.62% | Rs 466.63 | Rs 279.29 | 59.2% |
| since_launch | Day | 144,383 | Rs 83,063,651 | 4,320 | Rs 1,503,783 | 1.81% | 2.99% | Rs 578.48 | Rs 348.10 | 60.3% |
| all_16_weeks | Night | 29,343 | Rs 13,940,154 | 1,357 | Rs 378,998 | 2.72% | 4.62% | Rs 466.63 | Rs 279.29 | 59.2% |
| all_16_weeks | Day | 287,638 | Rs 165,691,052 | 8,648 | Rs 2,995,555 | 1.81% | 3.01% | Rs 576.07 | Rs 346.39 | 60.1% |

![Refund rates](../charts/q9_refund_rates.png)
*Method:* join each refund once to its original order; the band, city and launch period come from that order. Numerators use absolute refund values. *Is the difference driven by order value or refund frequency?* **Frequency.** GMV rate = order rate x (average refund / AOV). Night: 4.62% x 0.588 = 2.72%. Day: 2.99% x 0.605 = 1.81%. The average refund is a similar share of the order at night (59.2% vs 60.3%), and night baskets are smaller, so the larger night GMV rate comes from refunds being more frequent (1.55x). The order-rate difference is statistically clear (z = 14.3, p < 0.0001). 
*Caveats:* using the refund-event timestamp instead would have shown night 3.63% vs day 1.66%, wrongly inflating the night gap because evening orders are refunded after midnight. The data record neither refund reasons nor who initiated refunds, so cause cannot be stated (late delivery at night is one hypothesis, not a finding; night deliveries are slower, Q5). Rates by city (see `extra_refund_by_city.csv`): night order-rate is higher than day in every city (Hyderabad smallest, 4.15%).

### Q10. How many duplicate orders were found during data cleaning?
**Answer: 3,702 duplicate excess rows, 1.09% of the 340,249 raw rows.**

| Measure | Value |
|---|---:|
| Raw order rows | 340,249 |
| Unique order IDs | 336,547 |
| **Duplicate excess rows (removed)** | **3,702** (= raw rows - unique IDs) |
| Repeated order IDs ("duplicate groups") | 3,702 |
| Rows belonging to those groups | 7,404 (largest group: 2 rows) |
| Exact duplicate raw rows | 1,133 |
| Percentage of raw rows removed | 1.0880% |

**Groups are not rows.** There are 3,702 repeated IDs; because each appears exactly twice, each contributes one excess row, so groups and excess rows are numerically equal here, but 7,404 rows are *involved* and only 3,702 are removed.
| Duplicate category (removed row) | CANCELLED | DELIVERED | REFUNDED | Total |
|---|---:|---:|---:|---:|
| Cross-system copy | 38 | 1,459 | 50 | 1,547 |
| Exact duplicate | 38 | 1,053 | 42 | 1,133 |
| Same-system city variant | 26 | 965 | 31 | 1,022 |
| Total | 102 | 3,477 | 123 | 3,702 |

*Categories* (mutually exclusive, sum to 3,702): cross-system copies (same order in `app` and `legacy_pos`, timestamps 5h30m apart before correction), exact duplicates, and same-system copies that differ only in city spelling. No repeated ID has conflicting business values. *Interpretation:* duplicates would have inflated order counts and GMV by about 1.1% had they not been removed. *Caveat:* the 3,702 includes 17 duplicated test rows (removed before test exclusion); M1's reconciliation is exact.

### Q11. How many timestamps required UTC-to-IST correction?
**Answer: 102,224 raw rows (30.04%) from the legacy POS system; the other 238,025 app rows were already IST.**

| Source system | Timestamp format | Raw rows | Share | Treatment |
|---|---|---|---|---|
| legacy_pos | ends in Z (UTC) | 102,224 | 30.04% | converted: +05:30 |
| app | no marker (IST) | 238,025 | 69.96% | unchanged |

*Method:* count `created_at` ending in `Z` in the raw file (340,249 rows, duplicates and test rows included, as in M1); every `Z` row is `legacy_pos` and every unmarked row is `app` (both checked). In the final delivered file 94,603 rows were converted, and the conversion was verified as exactly +330 minutes for UTC rows and 0 for app rows on all 316,981 orders.
![Impact on night classification](../charts/q11_night_misclassification.png)
*Impact:* in the post-launch delivered cohort (173,726 orders, held constant) the correct night count is 29,343 (16.89%); reading the UTC clock as IST gives 23,876 (13.74%). That mislabels **8,769 true night orders as day and 3,302 day orders as night**. Over all 16 weeks 15,484 delivered orders change band. The affected legacy rows are those stamped 18:30-22:29 UTC (true night orders, which read as evening) and 00:00-03:59 UTC (morning orders, which read as night); 18:30 UTC is 00:00 IST. *Caveat:* the "legacy POS = UTC" mapping is inferred from the `Z` marker and the exact 330-minute offset between app and legacy copies of the same order (M1 evidence), not from system documentation.

### Q12. Did free delivery increase orders per customer?
**Answer: Yes. Night orders per assigned customer were 0.7467 (free delivery) vs 0.6501 (control): +0.0966 (+14.85%; 95% CI of the lift 10.0% to 19.7%; p < 0.0001). Profitability fell: night contribution per customer Rs 27.82 vs Rs 40.30 (-Rs 12.48, -31.0%).**

| metric | Free: total | Control: total | Free: per customer | Control: per customer | Difference | Lift | CI low | CI high | z | p-value |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| night_orders | 15,754.00 | 13,589.00 | 0.7467 | 0.6501 | 0.0966 | 14.9% | 0.0670 | 0.1262 | 6.39 | <0.0001 |
| all_orders_since_launch | 88,625.00 | 85,101.00 | 4.2006 | 4.0714 | 0.1292 | 3.2% | 0.0635 | 0.1949 | 3.86 | 0.0001 |
| day_orders | 72,871.00 | 71,512.00 | 3.4539 | 3.4213 | 0.0326 | 1.0% | -0.0260 | 0.0912 | 1.09 | 0.2752 |
| night_cbf | 586,968.58 | 842,317.99 | 27.8211 | 40.2984 | -12.4774 | -31.0% | -14.1554 | -10.7993 | -14.57 | <0.0001 |
| total_cbf | 7,687,491.46 | 7,772,108.87 | 364.3706 | 371.8357 | -7.4650 | -2.0% | -13.7720 | -1.1580 | -2.32 | 0.0203 |
| pre_launch_orders | 71,893.00 | 71,362.00 | 3.4076 | 3.4141 | -0.0065 | -0.2% | -0.0648 | 0.0517 | -0.22 | 0.8257 |

![Experiment](../charts/q12_experiment.png)
*Design checks:* 21,098 free-delivery and 20,902 control customers (labels confirmed: `free_delivery`, `control`); one assignment row per customer, one assignment date (2026-09-28), every ordering customer is assigned. **Intention to treat:** all 42,000 customers are included; 16,556 free-delivery (78.5%) and 16,476 control (78.8%) customers placed no night order and stay in the denominators. **Randomisation check:** orders per customer *before* launch are 3.4076 vs 3.4141 (p = 0.83), so the groups were balanced. Because assignment was random, the differences can be read as causal for this experiment. *Test:* difference in means per customer with a normal-approximation 95% interval (Welch standard error).
*Order lift vs profitability:* the free-delivery group ordered 15,754 night orders against 13,589, but each free-delivery night order earns Rs 37.26 before fixed cost against Rs 61.99 (the Rs 25 fee is waived on all 15,754 of them, Rs 393,850). To break even on contribution per customer, order frequency would have had to rise by about 66%; it rose 14.9%. Contribution (before fixed cost, since a customer's orders do not change the stores' fixed cost) per assigned customer is -Rs 12.48 lower at night and -Rs 7.47 lower including day orders (p = 0.020). Day orders per customer did not change measurably (+1.0%, CI -0.026 to 0.091), so there is no sign of day orders moving to night or of a day spillover in these 8 weeks. Total orders per customer (night plus day) since launch rose 3.2% (p = 0.0001), so the extra night orders were not offset by fewer day orders. *Caveats:* eight weeks only (no long-run habit effect), contribution excludes the fixed store cost and refunds, and the result applies to the Rs 25 fee tested.

## 5. SQL queries for all 12 questions (MySQL 8.0, executed)

Run from the project root: `mysql --local-infile=1 -u root < sql/00_setup.sql`, then run each `sql/qNN_*.sql` against database `zippto_m3`. Binary collation is used so raw labels compare exactly; `div_precision_increment` is raised to 12 so quotients are not rounded to 4 places. All queries use the actual table and column names of the cleaned files. Results of each run are in `tables/sql_results/`.

### Setup, tables and shared views (`00_setup.sql`, view definitions)
```sql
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
```
Table definitions and `LOAD DATA` statements for the CSVs are in the file `sql/00_setup.sql`.

### Q1 (`q01_total_delivered.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q1. Total delivered orders, reconciled to M1: 340,249 = duplicates + test + delivered + refunds + cancelled
SELECT COUNT(*) AS delivered, COUNT(DISTINCT order_id) AS `unique`,
       (SELECT COUNT(*) FROM raw_orders)
       - (SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders)
       - (SELECT COUNT(*) FROM excluded_test_orders) - (SELECT COUNT(*) FROM fact_refunds) - (SELECT COUNT(*) FROM cancelled_orders) AS m1_reconciliation
FROM fact_orders;
```

### Q2 (`q02_net_gmv_by_city.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q2. Net GMV by city = delivered GMV - refunds, refunds attributed to the ORIGINAL order's city (one refund per original order -> no fan-out)
WITH g AS (SELECT city, SUM(gmv) AS delivered_gmv FROM fact_orders GROUP BY city),
     r AS (SELECT o.city, SUM(-f.gmv) AS refund_amount FROM fact_refunds f JOIN fact_orders o ON o.order_id = f.original_order_id GROUP BY o.city),
     n AS (SELECT g.city, g.delivered_gmv, COALESCE(r.refund_amount,0) AS refund_amount, g.delivered_gmv - COALESCE(r.refund_amount,0) AS net_gmv FROM g LEFT JOIN r ON r.city = g.city)
SELECT city, delivered_gmv, refund_amount, net_gmv, 100*net_gmv/SUM(net_gmv) OVER () AS share_pct, RANK() OVER (ORDER BY net_gmv DESC) AS `rank`
FROM n ORDER BY net_gmv DESC;
```

### Q3 (`q03_night_share.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q3. Night (00:00-03:59 IST) share of delivered orders; all 16 weeks and since launch
SELECT 'all_16_weeks' AS scope, SUM(is_night) AS night_orders, SUM(1-is_night) AS day_orders, COUNT(*) AS total_orders, 100*SUM(is_night)/COUNT(*) AS night_share_pct, 100*SUM(1-is_night)/COUNT(*) AS day_share_pct FROM v_orders
UNION ALL
SELECT 'since_launch', SUM(is_night), SUM(1-is_night), COUNT(*), 100*SUM(is_night)/COUNT(*), 100*SUM(1-is_night)/COUNT(*) FROM v_orders WHERE since_launch;
```

### Q4 (`q04_aov.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q4. AOV = delivered GMV / delivered orders (gross basket value, not net revenue per order)
WITH s AS (
  SELECT 'all_16_weeks' AS scope, SUM(is_night) AS night_orders, SUM(is_night*gmv) AS night_gmv, SUM(1-is_night) AS day_orders, SUM((1-is_night)*gmv) AS day_gmv FROM v_orders
  UNION ALL SELECT 'since_launch', SUM(is_night), SUM(is_night*gmv), SUM(1-is_night), SUM((1-is_night)*gmv) FROM v_orders WHERE since_launch)
SELECT scope, night_orders, night_gmv, night_gmv/night_orders AS night_aov, day_orders, day_gmv, day_gmv/day_orders AS day_aov,
       night_gmv/night_orders - day_gmv/day_orders AS abs_diff, 100*((night_gmv/night_orders)/(day_gmv/day_orders) - 1) AS pct_diff FROM s;
```

### Q5 (`q05_on_time.sql`)
```sql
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
```

### Q6 (`q06_contribution.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q6. Contribution margin per order, night vs day, since launch (M2 method).
-- Fixed cost = Rs 2,300 x EVERY night-enabled store-night (v_store_night keeps zero-order store-nights), charged to night only.
WITH o AS (
  SELECT IF(is_night,'Night','Day') AS segment, COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(discount) AS discount, SUM(delivery_fee) AS delivery_fee, SUM(net_revenue) AS net_revenue,
         SUM(rider_cost) AS rider, SUM(packaging_cost) AS packaging, SUM(cbf) AS cbf
  FROM v_orders WHERE since_launch GROUP BY is_night),
f AS (SELECT 'Night' AS segment, SUM(fixed_cost) AS fixed FROM v_store_night UNION ALL SELECT 'Day', 0)
SELECT o.segment, orders, gmv, discount, delivery_fee, net_revenue, rider, packaging, cbf, f.fixed AS fixed, cbf - f.fixed AS cm,
       net_revenue/orders AS net_rev_per_order, rider/orders AS rider_per_order, packaging/orders AS pack_per_order, cbf/orders AS cbf_per_order,
       f.fixed/orders AS fixed_per_order, (cbf - f.fixed)/orders AS cm_per_order, 100*(cbf - f.fixed)/net_revenue AS cm_pct
FROM o JOIN f ON f.segment = o.segment ORDER BY o.segment DESC;
```

### Q7 (`q07_night_cm_by_city.sql`)
```sql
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
```

### Q8 (`q08_night_repeat.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q8. Night repeat rate = customers with >= 2 delivered night orders / customers with >= 1 delivered night order (night = since launch by construction)
WITH c AS (SELECT customer_id, COUNT(*) AS n, COUNT(DISTINCT DATE(created_at_ist)) AS nights FROM v_orders WHERE is_night AND since_launch GROUP BY customer_id)
SELECT COUNT(*) AS unique_night_customers, SUM(n = 1) AS one_order, SUM(n >= 2) AS two_plus, 100*SUM(n >= 2)/COUNT(*) AS repeat_rate_pct, SUM(n) AS night_orders, SUM(n)/COUNT(*) AS orders_per_night_customer,
       SUM(nights >= 2) AS repeat_on_distinct_nights, 100*SUM(nights >= 2)/COUNT(*) AS repeat_rate_distinct_nights_pct,
       100*COUNT(*)/(SELECT COUNT(*) FROM dim_experiment_assignment) AS share_of_all_customers_pct FROM c;
```

### Q8 by group (`q08b_night_repeat_by_group.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q8 (supplement). Same definition split by experiment group (note: conditioning on a night order is conditioning on an outcome of the treatment)
WITH c AS (SELECT customer_id, COUNT(*) AS n FROM v_orders WHERE is_night AND since_launch GROUP BY customer_id)
SELECT e.experiment_group AS `group`, COUNT(*) AS night_customers, SUM(c.n >= 2) AS two_plus, 100*SUM(c.n >= 2)/COUNT(*) AS repeat_rate_pct, AVG(c.n) AS orders_per_night_customer
FROM c JOIN dim_experiment_assignment e ON e.customer_id = c.customer_id GROUP BY e.experiment_group ORDER BY e.experiment_group;
```

### Q9 (`q09_refunds.sql`)
```sql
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
```

### Q10 (`q10_duplicates.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q10. Duplicates in the raw orders file. Groups (repeated order_ids) are NOT the same thing as excess rows (rows to remove).
SELECT COUNT(*) AS raw_rows, COUNT(DISTINCT order_id) AS unique_ids, COUNT(*) - COUNT(DISTINCT order_id) AS excess_rows,
       (SELECT COUNT(*) FROM (SELECT order_id FROM raw_orders GROUP BY order_id HAVING COUNT(*) > 1) g) AS repeated_id_groups,
       (SELECT SUM(n) FROM (SELECT COUNT(*) AS n FROM raw_orders GROUP BY order_id HAVING COUNT(*) > 1) g) AS rows_in_groups,
       (SELECT MAX(n) FROM (SELECT COUNT(*) AS n FROM raw_orders GROUP BY order_id) g) AS max_group,
       100*(COUNT(*) - COUNT(DISTINCT order_id))/COUNT(*) AS pct_removed,
       COUNT(*) - COUNT(DISTINCT CONCAT_WS('|',order_id,customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test)) AS exact_duplicate_rows
FROM raw_orders;
```

### Q10 categories (`q10b_duplicate_categories.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q10 (categories). Keep the app row (else the earliest); classify each removed row against the kept row.
WITH x AS (SELECT raw_id, order_id, source_system, status, CONCAT_WS('|',customer_id,store_id,rider_id,city,created_at,source_system,status,gmv,discount,delivery_fee,promo_code,promised_minutes,delivered_minutes,is_test) AS sig,
                  ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY (source_system <> 'app'), raw_id) AS rn FROM raw_orders),
     c AS (SELECT r.status, CASE WHEN r.source_system <> k.source_system THEN 'Cross-system copy' WHEN r.sig = k.sig THEN 'Exact duplicate' ELSE 'Same-system city variant' END AS category
           FROM x r JOIN x k ON k.order_id = r.order_id AND k.rn = 1 WHERE r.rn > 1)
SELECT category, SUM(status='CANCELLED') AS CANCELLED, SUM(status='DELIVERED') AS DELIVERED, SUM(status='REFUNDED') AS REFUNDED, COUNT(*) AS Total FROM c GROUP BY category
UNION ALL SELECT 'Total', SUM(status='CANCELLED'), SUM(status='DELIVERED'), SUM(status='REFUNDED'), COUNT(*) FROM c ORDER BY category = 'Total', category;
```

### Q11 (`q11_utc_rows.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q11. Timestamps needing UTC->IST correction: rows ending in Z. Impact: reading the raw clock as IST misclassifies night orders (post-launch delivered cohort held constant).
SELECT COUNT(*) AS total, SUM(created_at LIKE '%Z') AS utc_rows, SUM(created_at NOT LIKE '%Z') AS app_rows, 100*SUM(created_at LIKE '%Z')/COUNT(*) AS utc_pct,
       SUM(created_at LIKE '%Z' AND source_system = 'legacy_pos') = SUM(created_at LIKE '%Z') AS z_all_legacy,
       SUM(created_at NOT LIKE '%Z' AND source_system = 'app') = SUM(created_at NOT LIKE '%Z') AS unmarked_all_app FROM raw_orders;
```

### Q11 impact (`q11b_night_misclassification.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q11 (impact) on the cleaned delivered orders: created_at_raw is the untouched string, created_at_ist the corrected time.
WITH t AS (SELECT was_utc_converted, DATE(created_at_ist) >= '2026-09-28' AS since_launch, HOUR(created_at_ist) < 4 AS true_night,
                  HOUR(STR_TO_DATE(REPLACE(TRIM(TRAILING 'Z' FROM created_at_raw),'T',' '),'%Y-%m-%d %H:%i:%s')) < 4 AS wrong_night FROM fact_orders)
SELECT SUM(was_utc_converted = 'True') AS delivered_utc_rows, SUM(was_utc_converted = 'False') AS delivered_app_rows, SUM(since_launch) AS cohort, SUM(since_launch AND true_night) AS true_night,
       SUM(since_launch AND wrong_night) AS wrong_night, SUM(since_launch AND true_night AND NOT wrong_night) AS night_as_day, SUM(since_launch AND NOT true_night AND wrong_night) AS day_as_night,
       100*SUM(since_launch AND true_night)/SUM(since_launch) AS true_share, 100*SUM(since_launch AND wrong_night)/SUM(since_launch) AS wrong_share, SUM(true_night <> wrong_night) AS all_period_changed_class FROM t;
```

### Q12 (`q12_experiment.sql`)
```sql
SET SESSION div_precision_increment = 12;  -- MySQL default (4) rounds quotients
-- Q12. Intention to treat: every assigned customer (LEFT JOIN keeps zero-order customers). Contribution = before fixed store cost (fixed cost does not vary with a customer's orders).
WITH pc AS (
  SELECT e.customer_id, e.experiment_group AS grp,
         COALESCE(SUM(o.is_night AND o.since_launch),0) AS night_orders, COALESCE(SUM(o.since_launch),0) AS all_orders_since_launch, COALESCE(SUM(o.since_launch AND NOT o.is_night),0) AS day_orders,
         COALESCE(SUM(CASE WHEN o.is_night AND o.since_launch THEN o.cbf END),0) AS night_cbf, COALESCE(SUM(CASE WHEN o.since_launch THEN o.cbf END),0) AS total_cbf, COALESCE(SUM(NOT o.since_launch),0) AS pre_launch_orders
  FROM dim_experiment_assignment e LEFT JOIN v_orders o ON o.customer_id = e.customer_id GROUP BY e.customer_id, e.experiment_group),
st AS (
  SELECT 'night_orders' AS metric, grp, COUNT(*) AS n, SUM(night_orders) AS tot, AVG(night_orders) AS m, VAR_SAMP(night_orders) AS v FROM pc GROUP BY grp
  UNION ALL SELECT 'all_orders_since_launch', grp, COUNT(*), SUM(all_orders_since_launch), AVG(all_orders_since_launch), VAR_SAMP(all_orders_since_launch) FROM pc GROUP BY grp
  UNION ALL SELECT 'day_orders', grp, COUNT(*), SUM(day_orders), AVG(day_orders), VAR_SAMP(day_orders) FROM pc GROUP BY grp
  UNION ALL SELECT 'night_cbf', grp, COUNT(*), SUM(night_cbf), AVG(night_cbf), VAR_SAMP(night_cbf) FROM pc GROUP BY grp
  UNION ALL SELECT 'total_cbf', grp, COUNT(*), SUM(total_cbf), AVG(total_cbf), VAR_SAMP(total_cbf) FROM pc GROUP BY grp
  UNION ALL SELECT 'pre_launch_orders', grp, COUNT(*), SUM(pre_launch_orders), AVG(pre_launch_orders), VAR_SAMP(pre_launch_orders) FROM pc GROUP BY grp),
w AS (SELECT metric, MAX(CASE WHEN grp='free_delivery' THEN n END) AS free_customers, MAX(CASE WHEN grp='control' THEN n END) AS control_customers,
             MAX(CASE WHEN grp='free_delivery' THEN tot END) AS free_total, MAX(CASE WHEN grp='control' THEN tot END) AS control_total,
             MAX(CASE WHEN grp='free_delivery' THEN m END) AS free_per_customer, MAX(CASE WHEN grp='control' THEN m END) AS control_per_customer,
             MAX(CASE WHEN grp='free_delivery' THEN v/n END) AS free_var_of_mean, MAX(CASE WHEN grp='control' THEN v/n END) AS control_var_of_mean FROM st GROUP BY metric)
SELECT metric, free_customers, control_customers, free_total, control_total, free_per_customer, control_per_customer, free_per_customer - control_per_customer AS abs_diff,
       100*(free_per_customer/control_per_customer - 1) AS lift_pct,
       (free_per_customer - control_per_customer) - 1.96*SQRT(free_var_of_mean + control_var_of_mean) AS ci_low, (free_per_customer - control_per_customer) + 1.96*SQRT(free_var_of_mean + control_var_of_mean) AS ci_high,
       (free_per_customer - control_per_customer)/SQRT(free_var_of_mean + control_var_of_mean) AS z
FROM w ORDER BY FIELD(metric,'night_orders','all_orders_since_launch','day_orders','night_cbf','total_cbf','pre_launch_orders');
```

## 6. Cross-question business insights

1. **Biggest is not best, but density decides.** Bengaluru is the largest city (Q2: 33.8% of net GMV) and the least loss-making at night (-Rs 1.77); Hyderabad and Gurugram are the smallest and lose about Rs 52 per night order (Q7). Because night contribution before fixed cost is the same everywhere (Q7), the gap is entirely orders per store-night (45.0 vs 22.6 and 23.4) against a fixed Rs 2,300 cost. Low density with high fixed-cost allocation explains the poor-performing cities; the data show no other difference between them.
2. **Night volume does not by itself prove habit.** 85.7% of night customers repeat (Q8), but they are existing frequent customers who also order by day, day customers repeat nearly as often, and customer repeat depends on time in the window. The night channel is not yet shown to create customers; it serves people who already order a lot.
3. **The night refund problem is about frequency, not basket size (Q9).** Night baskets are smaller and refunds take a similar share of each order, yet more night orders are refunded (4.62% vs 2.99%). With night service also slower than day against a common 10-minute yardstick (Q5), a link between slower night delivery and refunds is a hypothesis worth testing, not something this data can confirm.
4. **Free delivery buys orders at the wrong price (Q12 + Q6).** It added 14.9% more night orders per customer but cost Rs 12.48 contribution per customer; the extra orders do help the fixed-cost spread, but the stores' Rs 2,300 does not change with orders, so what matters is the contribution the orders bring: Rs 37.26 each against Rs 61.99.
5. **Service looks better than it is (Q5).** The 13.7-point on-time advantage at night is created by the 15-minute promise; measured on a 10-minute standard night is far worse.
6. **Timezone correctness changes the story (Q11, Q3).** Without the conversion the night share would read 13.74% instead of 16.89% and 8,769 night orders would be booked as day, hiding part of the night loss in day numbers.

## 7. Data validation and reconciliation

**Executed checks**

| Check | Result |
|---|---|
| Python vs MySQL 8.0.46: every answer table recomputed by the SQL files and compared with the Python results | **342 values compared across 124 result columns, 0 mismatches** (tolerance 1e-6 relative) |
| Q1 count reconciles to M1: 340,249 - 3,702 - 900 - 10,005 - 8,661 | 316,981 = 316,981 |
| Refund join: each refund matches exactly one delivered order; no order has two refunds; refund count = 10,005 | passed (asserted in the Python run) |
| Night/day orders sum to total; all 4 cities sum to totals; 24-hour and city GMV tie to `fact_orders` | passed |
| Store-nights: 16 stores x 56 nights = 896 rows, Rs 2,060,800 fixed cost, zero-order store-nights 0 | passed |
| Q12: one assignment per customer, two group labels, all 42,000 customers included | passed |
| Timestamp rule: created_at_ist = raw clock + 05:30 for Z rows, + 0 for app rows, on all 316,981 orders | passed |

**Cross-check against the M1 and M2 reports (32 of 32 match)**

| Item | Reported in | Reported value | Recomputed here | Status |
|---|---|---:|---:|---|
| Q1 delivered orders | M1 reconciliation | 316,981.0 | 316,981.0 | MATCH |
| Q3 night share since launch % | M1 (16.89%) | 16.89 | 16.89 | MATCH |
| Q4 night AOV (since launch) | M2 (475.08) | 475.08 | 475.08 | MATCH |
| Q4 day AOV (since launch) | M2 (575.30) | 575.3 | 575.3 | MATCH |
| Q5 night on-time % (since launch) | M2 (80.3%) | 80.3 | 80.3 | MATCH |
| Q5 day on-time % (all 16 wks) | M1 (66.55%) | 66.55 | 66.55 | MATCH |
| Q5 day on-time % (since launch) | M2 (66.6%) | 66.6 | 66.6 | MATCH |
| Q6 night contribution before fixed (INR) | M2 (1,429,287) | 1,429,287.0 | 1,429,287.0 | MATCH |
| Q6 night fixed cost (INR) | M2 (2,060,800) | 2,060,800.0 | 2,060,800.0 | MATCH |
| Q6 night CM total (INR) | M2 (-631,513) | -631,513.0 | -631,513.0 | MATCH |
| Q6 night CM per order | M2 (-21.52) | -21.52 | -21.52 | MATCH |
| Q6 day CM per order | M2 (97.17) | 97.17 | 97.17 | MATCH |
| Q9 night refund GMV rate % | M1/M2 (2.72%) | 2.72 | 2.72 | MATCH |
| Q9 day refund GMV rate % | M1 (1.81%) | 1.81 | 1.81 | MATCH |
| Q9 night rate if refund timestamp used % | M1 (3.63%) | 3.63 | 3.63 | MATCH |
| Q9 day rate if refund timestamp used % | M1 (1.66%) | 1.66 | 1.66 | MATCH |
| Q10 duplicate excess rows | M1 (3,702) | 3,702.0 | 3,702.0 | MATCH |
| Q10 unique order IDs | M1 (336,547) | 336,547.0 | 336,547.0 | MATCH |
| Q11 UTC rows | M1 (102,224) | 102,224.0 | 102,224.0 | MATCH |
| Q11 app rows | M1 (238,025) | 238,025.0 | 238,025.0 | MATCH |
| Q11 night orders if UTC read as IST | M1 (23,876) | 23,876.0 | 23,876.0 | MATCH |
| Q11 true night labelled day | M1 (8,769) | 8,769.0 | 8,769.0 | MATCH |
| Q11 day labelled night | M1 (3,302) | 3,302.0 | 3,302.0 | MATCH |
| Q12 night orders/customer, free | M2 (0.7467) | 0.7467 | 0.7467 | MATCH |
| Q12 night orders/customer, control | M2 (0.6501) | 0.6501 | 0.6501 | MATCH |
| Q12 lift % | M2 (14.9%) | 14.9 | 14.9 | MATCH |
| Q12 night CBF per customer, free | M2 (27.82) | 27.82 | 27.82 | MATCH |
| Q12 night CBF per customer, control | M2 (40.30) | 40.3 | 40.3 | MATCH |
| Q7 Bengaluru night CM/order | M2 (-1.77) | -1.77 | -1.77 | MATCH |
| Q7 Mumbai night CM/order | M2 (-9.41) | -9.41 | -9.41 | MATCH |
| Q7 Gurugram night CM/order | M2 (-50.65) | -50.65 | -50.65 | MATCH |
| Q7 Hyderabad night CM/order | M2 (-52.14) | -52.14 | -52.14 | MATCH |

*Discrepancy review:* no figure differs. Two apparent differences are scope, not error: M1 quotes day on-time of 66.55% over 16 weeks, M2 66.6% since launch (both reproduced, Q5); and night AOV equals Rs 475.08 in both scopes because all night orders are post-launch. One data-structure issue worth knowing: `fact_refunds.is_night_ist` is based on refund time and differs from the original order's band on 4,303 rows; it was not used.

## 8. Limitations and assumptions

- **Store operating status is not in the data.** The model assumes all 16 night-enabled stores were open on all 56 nights (supported by at least 10 orders in every store-night). If any night was closed, fixed cost in Q6/Q7 is overstated. This assumption is carried from M2.
- **Contribution margin is not net profit.** Only the stated per-order costs and the night-store fixed cost are included; refunds, overheads, marketing and day-store costs are excluded.
- **Eight weeks of night data.** Repeat behaviour (Q8) is cut off by the end of the window; long-run habit effects of free delivery (Q12) are not measured.
- **Q8 and Q9 are observational.** Only the free-delivery assignment is randomised. Refund reasons and customer cohorts are not recorded, so no cause is claimed.
- **Timezone mapping is inferred.** `legacy_pos` = UTC and `app` = IST rests on the `Z` marker and exact cross-system matches, not on system documentation (M1 assumption, retained).
- **Q5 depends on promise policy.** The 15-minute night promise vs 10-minute day promise is observed in the data; the reason is not.
- **Python-only supporting numbers** (day-repeat benchmark, censoring split, refund rates by city, lift confidence interval on the relative lift, p-values) are computed in `code/m3_extras.py` and `code/m3_answers.py` and are not part of the SQL comparison. MySQL has no error function, so p-values are Python-only; the SQL checks the z-scores and intervals.
- No question was unanswerable; no data was missing for the 12 questions.

## 9. Final business takeaways

1. **Night loses money because stores are too thin, not because orders are unprofitable.** Each night order earns Rs 48.71 before store cost; the fixed cost is Rs 70.23 per order; break-even is about 1.4x current volume per store.
2. **Fix Hyderabad and Gurugram first.** They hold 84% of the night loss with half of Bengaluru's orders per store.
3. **End or restructure the blanket night free-delivery offer.** It lifts night orders 14.9% but lowers contribution per customer 31.0%; the break-even lift would have been about 66%.
4. **Investigate night refunds and night delivery time together.** Night refunds are 1.55x as frequent as day refunds and night is 3.4 minutes slower on average.
5. **Do not read repeat rate or on-time % at face value.** Both look good for reasons the context explains (existing frequent customers; looser promise).
6. **Keep the data pipeline as is.** The M1 cleaning, M2 economics and this M3 analysis reconcile to each other on every figure tested.
