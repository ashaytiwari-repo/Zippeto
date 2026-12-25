# Zippto Night Owl: M2 Unit Economics and Contribution Margin Analysis

Prepared for the CFO. Window: night delivery since launch (28 Sep 2026 00:00 IST) to the last observed order (2026-11-22); 16-week dataset from 3 Aug 2026. All amounts in Indian rupees (Rs). Every figure is computed from the supplied M1 cleaned files by `code/m2_unit_economics.py`; labels used throughout: **[ACTUAL]** observed and calculated from the data, **[SCENARIO]** a what-if, **[LIMITATION]** something the data cannot establish.

## 1. Executive summary

**The night operation is contribution-negative.** Since launch, 29,343 night orders earned Rs 1,429,286.57 before fixed store cost (Rs 48.71 per order) but carry Rs 2,060,800 of night-store cost (16 stores x 56 nights x Rs 2,300), leaving **-Rs 631,513 (-Rs 21.52 per order, -18.93% of net revenue)**. Day orders contribute **Rs 97.17 per order**. That is a gap of Rs 118.70 per order.

- **Why:** a night order brings Rs 113.71 of net revenue against Rs 58.00 rider + Rs 7 packaging + Rs 70.23 allocated fixed cost. Fixed store cost is the largest night cost (51.9% of night costs; rider 42.9%, packaging 5.2%). Each night order earns -Rs 25.28 less net revenue than a day order and costs Rs 23.19 more in rider cost.
- **Where it works and where it does not:** break-even needs about **47.2 orders per store-night**; the network averages **32.7**. Only 15.7% of store-nights covered their cost. Bengaluru is closest (-Rs 1.77 per night order) while Hyderabad and Gurugram stores average 22-24 orders per store-night, about half of break-even.
- **Biggest controllable lever found:** night free delivery. The randomised experiment shows free delivery raised night orders per user by 14.9% but lowered night contribution per assigned user by Rs 12.48 (31.0%).
- **The business overall is healthy:** total contribution since launch is Rs 133.99 lakh; night's loss is 4.5% of day contribution. This is contribution, **not net profit** (section 3 lists what is excluded). Whether night creates lasting customer habits is outside M2.
- **Zero-order store-nights:** none. All 896 store-nights had orders (minimum 10), so unallocated fixed cost is Rs 0. The model includes them if they occur (tested, check 8).

## 2. Data sources and methodology

### 2.1 Inventory of the supplied ZIP (`cleaned_files.zip`)
| File | Rows | Content | Role in M2 |
|---|---|---|---|
| fact_orders.csv | 316,981 | One row per delivered, non-test, de-duplicated order (IST timestamps, standardised cities) | Primary source |
| fact_refunds.csv | 10,005 | Refund transactions linked by original_order_id | Used for a labelled scenario only (refunds are outside the brief formula) |
| cancelled_orders.csv | 8,661 | Cancelled orders | Reconciled, not in the delivered model |
| excluded_test_orders.csv | 900 | Test traffic kept for audit | Not used |
| dim_customers.csv / dim_riders.csv | 42,000 / 240 | Customer and rider dimensions | Customer key checked; riders not needed |
| dim_stores.csv | 28 | Store, city, night_enabled | Defines the 16 night-enabled stores |
| dim_experiment_assignment.csv | 42,000 | free_delivery / control assignment | Used for the experiment analysis |

**Not in the cleaned ZIP:** the cost inputs (`cost_sheet.json`, `cost_rider_by_hour.csv`). They were taken from the original raw dataset ZIP; the copies in `inputs/cost/` are byte-identical to it. **Not available anywhere:** store opening or closing dates, store location or service area, and operating-status data.

### 2.2 Integrity findings on the cleaned files [ACTUAL]
- `fact_orders`: 316,981 unique order IDs, all DELIVERED, no test rows, no missing values except blank `promo_code` (no promotion). Joins to stores, customers and the experiment table left the row count unchanged with 0 unmatched keys; order city equals store city on every row.
- The M1 timestamp rule was re-checked from the preserved raw strings: every `legacy_pos` row carries a `Z` and was shifted by exactly +05:30; app rows were not shifted (0 differences). The night flag recomputed here equals the M1 flag on every row.
- No night order exists before launch or at a non-night-enabled store.
- **Operating pattern [ACTUAL]:** there are no orders at all between 04:00 and 05:59 IST (first order each day is at 06:00). The Rs 42 rider rate for 04:00-05:59 therefore never applies.

### 2.3 Method
Order-level model (file `order_level_unit_economics.csv`, one row per delivered order): net revenue = 0.22 x (GMV - discount) + delivery fee; rider cost by order hour from the cost file; packaging Rs 7; fixed night-store cost Rs 2,300 per night-enabled store per night, allocated equally over that store-night's night orders. Contribution before fixed cost = net revenue - rider - packaging. Contribution margin (CM) = that minus allocated fixed cost. CM % = CM / net revenue. A night is the calendar date's 00:00-03:59 IST window; the store-night calendar is every night-enabled store x every night from 28 Sep to 2026-11-22 (16 x 56 = 896). **Scope:** night/day comparisons, hourly, city, store and break-even results cover orders since launch; section 4.1 also shows the full 16 weeks.

## 3. Financial rules and verification

The brief's rules were checked against the cost files: margin 22%, packaging Rs 7, night store cost Rs 2,300, and all 24 rider rates (Rs 58 hours 0-3, Rs 42 hours 4-5 and 22-23, Rs 34 hours 6-21) **match; no contradiction was found** (validation check "Cost files agree"). The cost-sheet note says the store cost applies "for every night since launch", consistent with our calendar.

**Assumption [LIMITATION]:** with no store activation or operating-status data, every night-enabled store is assumed to have operated every night since launch. Supporting evidence: every one of the 896 store-nights has at least 10 orders. If a store was in fact closed on some night, the model would overstate fixed cost for that night.

**Outside this model:** day-store fixed costs, rent, salaries, technology and marketing, customer acquisition, working capital, tax, supplier-funded discount mechanics beyond the 22% formula, and refund impact (see 11.6). Contribution margin is therefore not net profit.

## 4. Unit economics

### 4.1 Overall [ACTUAL]
| Metric | Since launch (8 weeks) | All 16 weeks |
|---|---|---|
| Delivered orders | 173,726 | 316,981 |
| GMV | Rs 97,003,805 | Rs 179,631,206 |
| Discounts | Rs 2,011,186 | Rs 3,707,361 |
| Delivery fees | Rs 2,505,470 | Rs 4,654,295 |
| Net revenue | Rs 23,403,846 | Rs 43,357,541 |
| Rider cost | Rs 6,728,164 | Rs 11,714,970 |
| Packaging cost | Rs 1,216,082 | Rs 2,218,867 |
| Contribution before fixed cost | Rs 15,459,600 | Rs 29,423,704 |
| Total fixed night-store cost | Rs 2,060,800 | Rs 2,060,800 |
| Allocated fixed cost | Rs 2,060,800 | Rs 2,060,800 |
| Unallocated fixed cost (zero-order store-nights) | Rs 0 | Rs 0 |
| Contribution margin (after all fixed) | Rs 13,398,800 | Rs 27,362,904 |
| Contribution margin per order | Rs 77.13 | Rs 86.32 |
| Contribution margin % | 57.25% | 63.11% |

Pre-launch (3 Aug-27 Sep) there was no night operation and no night-store cost: 143,255 orders at Rs 97.48 contribution per order. Contribution per order is a ratio of totals; "contribution before fixed cost" excludes the Rs 2,300 cost, "after fixed" includes it.

## 5. Night vs day [ACTUAL]
| Metric | Night | Day |
|---|---|---|
| Delivered orders | 29,343 | 144,383 |
| GMV | Rs 13,940,154 | Rs 83,063,651 |
| Discounts | Rs 318,079 | Rs 1,693,107 |
| Delivery fees | Rs 339,725 | Rs 2,165,745 |
| Net revenue | Rs 3,336,582 | Rs 20,067,265 |
| Rider cost | Rs 1,701,894 | Rs 5,026,270 |
| Packaging cost | Rs 205,401 | Rs 1,010,681 |
| Allocated fixed store cost | Rs 2,060,800 | Rs 0 |
| Contribution before fixed cost | Rs 1,429,287 | Rs 14,030,314 |
| Total contribution margin | -Rs 631,513 | Rs 14,030,314 |
| CM per order | -Rs 21.52 | Rs 97.17 |
| CM % | -18.93% | 69.92% |
| Average order value | Rs 475.08 | Rs 575.30 |
| Net revenue per order | Rs 113.71 | Rs 138.99 |

![Night vs day](../charts/01_night_vs_day_cm.png)

**Answers.** (1) Night orders are **contribution-negative** after fixed cost (-Rs 21.52 per order) but positive before it (Rs 48.71). (2) Each night order contributes -Rs 21.52; (3) each day order Rs 97.17; (4) the gap is Rs 118.70 per order. (5) **Not sustainable under the current cost structure:** the night loss is structural, because the fixed cost alone (Rs 70.23 per order) exceeds the Rs 48.71 the orders earn before it. Average order value is not the decisive factor: night AOV is Rs 475.08 vs Rs 575.30 (-17.4%), but the contribution gap comes mostly from the rider rate and the fixed cost.

Per-order bridge (night): net revenue Rs 113.71 - rider Rs 58.00 - packaging Rs 7.00 = Rs 48.71 before fixed; - fixed Rs 70.23 = **-Rs 21.52**. Day: Rs 138.99 - Rs 34.81 - Rs 7.00 = Rs 97.17.

![Cost breakdown](../charts/07_cost_breakdown_night.png)

## 6. Hourly profitability (since launch) [ACTUAL]
| hour | orders | AOV | Avg discount | Avg fee | Avg net rev | Rider/order | Fixed/order | Total CM | CM/order | CM % |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 00 | 12,281 | Rs 475.64 | Rs 10.69 | Rs 11.56 | Rs 113.85 | Rs 58.00 | Rs 70.09 | -Rs 260,846 | -Rs 21.24 | -18.7% |
| 01 | 8,796 | Rs 473.46 | Rs 10.93 | Rs 11.44 | Rs 113.20 | Rs 58.00 | Rs 70.04 | -Rs 192,128 | -Rs 21.84 | -19.3% |
| 02 | 5,303 | Rs 475.11 | Rs 11.02 | Rs 11.83 | Rs 113.93 | Rs 58.00 | Rs 70.49 | -Rs 114,295 | -Rs 21.55 | -18.9% |
| 03 | 2,963 | Rs 477.45 | Rs 10.86 | Rs 11.59 | Rs 114.24 | Rs 58.00 | Rs 70.92 | -Rs 64,243 | -Rs 21.68 | -19.0% |
| 04 | 0 |  |  |  |  |  |  | Rs 0 |  |  |
| 05 | 0 |  |  |  |  |  |  | Rs 0 |  |  |
| 06 | 1,407 | Rs 579.61 | Rs 13.13 | Rs 15.00 | Rs 139.63 | Rs 34.00 | Rs 0.00 | Rs 138,767 | Rs 98.63 | 70.6% |
| 07 | 2,922 | Rs 576.16 | Rs 10.90 | Rs 15.00 | Rs 139.36 | Rs 34.00 | Rs 0.00 | Rs 287,399 | Rs 98.36 | 70.6% |
| 08 | 4,297 | Rs 571.28 | Rs 12.06 | Rs 15.00 | Rs 138.03 | Rs 34.00 | Rs 0.00 | Rs 416,931 | Rs 97.03 | 70.3% |
| 09 | 5,903 | Rs 572.88 | Rs 11.42 | Rs 15.00 | Rs 138.52 | Rs 34.00 | Rs 0.00 | Rs 575,664 | Rs 97.52 | 70.4% |
| 10 | 7,253 | Rs 573.93 | Rs 11.69 | Rs 15.00 | Rs 138.69 | Rs 34.00 | Rs 0.00 | Rs 708,562 | Rs 97.69 | 70.4% |
| 11 | 8,763 | Rs 572.83 | Rs 11.52 | Rs 15.00 | Rs 138.49 | Rs 34.00 | Rs 0.00 | Rs 854,289 | Rs 97.49 | 70.4% |
| 12 | 8,742 | Rs 581.49 | Rs 11.83 | Rs 15.00 | Rs 140.32 | Rs 34.00 | Rs 0.00 | Rs 868,299 | Rs 99.32 | 70.8% |
| 13 | 7,191 | Rs 579.69 | Rs 11.71 | Rs 15.00 | Rs 139.96 | Rs 34.00 | Rs 0.00 | Rs 711,591 | Rs 98.96 | 70.7% |
| 14 | 7,345 | Rs 579.19 | Rs 11.53 | Rs 15.00 | Rs 139.88 | Rs 34.00 | Rs 0.00 | Rs 726,310 | Rs 98.88 | 70.7% |
| 15 | 7,226 | Rs 577.15 | Rs 12.35 | Rs 15.00 | Rs 139.26 | Rs 34.00 | Rs 0.00 | Rs 709,995 | Rs 98.26 | 70.6% |
| 16 | 8,931 | Rs 578.99 | Rs 11.30 | Rs 15.00 | Rs 139.89 | Rs 34.00 | Rs 0.00 | Rs 883,190 | Rs 98.89 | 70.7% |
| 17 | 10,199 | Rs 569.06 | Rs 11.70 | Rs 15.00 | Rs 137.62 | Rs 34.00 | Rs 0.00 | Rs 985,412 | Rs 96.62 | 70.2% |
| 18 | 11,572 | Rs 570.13 | Rs 12.01 | Rs 15.00 | Rs 137.79 | Rs 34.00 | Rs 0.00 | Rs 1,120,009 | Rs 96.79 | 70.2% |
| 19 | 13,255 | Rs 574.23 | Rs 11.55 | Rs 15.00 | Rs 138.79 | Rs 34.00 | Rs 0.00 | Rs 1,296,203 | Rs 97.79 | 70.5% |
| 20 | 13,008 | Rs 575.69 | Rs 11.87 | Rs 15.00 | Rs 139.04 | Rs 34.00 | Rs 0.00 | Rs 1,275,319 | Rs 98.04 | 70.5% |
| 21 | 11,713 | Rs 577.37 | Rs 11.74 | Rs 15.00 | Rs 139.44 | Rs 34.00 | Rs 0.00 | Rs 1,153,000 | Rs 98.44 | 70.6% |
| 22 | 8,833 | Rs 573.43 | Rs 11.47 | Rs 15.00 | Rs 138.63 | Rs 42.00 | Rs 0.00 | Rs 791,705 | Rs 89.63 | 64.7% |
| 23 | 5,823 | Rs 578.59 | Rs 12.15 | Rs 15.00 | Rs 139.62 | Rs 42.00 | Rs 0.00 | Rs 527,668 | Rs 90.62 | 64.9% |

Packaging is Rs 7 per order in every populated hour. Hours 04 and 05 have no orders, so their per-order values are undefined (blank), not zero.

![CM per order by hour](../charts/02_cm_per_order_by_hour.png)

- **Most profitable hour:** 12:00 (Rs 99.32 per order). **Least profitable:** 01:00 (-Rs 21.84).
- **Negative-contribution hours:** 00, 01, 02, 03, exactly the four night hours. They are nearly identical (-Rs 21.84 to -Rs 21.24), because rider cost, fee and basket do not change within the night; only the allocation of the fixed cost does.
- **High volume but weak contribution:** hours 00, 01, 22 (more orders than the median hour but CM per order more than Rs 5 below the median hour). Hour 00 is the busiest night hour (12,281 orders) and negative. Hour 22 is weaker only because of the Rs 42 rider rate. Hours 11, 17, 18 are below the median by under Rs 5 and are not treated as weak.
- **Low volume but strong:** hours 06, 07, 10, 13, 14, 15 (all in the morning or early afternoon), each Rs 97.69 to Rs 98.96 per order.
- Night demand falls steeply through the night: 12,281 orders at 00, 2,963 at 03. Hours are therefore not equal in volume, though equal in per-order economics.

## 7. City profitability (since launch) [ACTUAL]
| city | delivered_orders | night_orders | day_orders | night_share_pct | gmv | net_revenue | discounts | rider_cost | packaging_cost | fixed_night_store_cost | contribution_margin | cm_per_order | cm_pct |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bengaluru | 58,749 | 10,070 | 48,679 | 17.1% | Rs 32,768,929 | Rs 7,908,525 | Rs 677,726 | Rs 2,278,802 | Rs 411,243 | Rs 515,200 | Rs 4,703,280 | Rs 80.06 | 59.5% |
| Mumbai | 53,326 | 8,973 | 44,353 | 16.8% | Rs 29,750,190 | Rs 7,177,320 | Rs 612,237 | Rs 2,064,692 | Rs 373,282 | Rs 515,200 | Rs 4,224,146 | Rs 79.21 | 58.9% |
| Gurugram | 31,009 | 5,239 | 25,770 | 16.9% | Rs 17,351,667 | Rs 4,183,615 | Rs 363,302 | Rs 1,200,930 | Rs 217,063 | Rs 515,200 | Rs 2,250,422 | Rs 72.57 | 53.8% |
| Hyderabad | 30,642 | 5,061 | 25,581 | 16.5% | Rs 17,133,020 | Rs 4,134,387 | Rs 357,921 | Rs 1,183,740 | Rs 214,494 | Rs 515,200 | Rs 2,220,953 | Rs 72.48 | 53.7% |

| city | night_cm_total | night_cm_per_order | night_cm_pct | day_cm_per_order | Night CBF/order | Fixed cost per night order | night_aov |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bengaluru | -Rs 17,816 | -Rs 1.77 | -1.5% | Rs 96.98 | Rs 49.39 | Rs 51.16 | Rs 477.32 |
| Mumbai | -Rs 84,422 | -Rs 9.41 | -8.3% | Rs 97.14 | Rs 48.01 | Rs 57.42 | Rs 472.94 |
| Gurugram | -Rs 265,380 | -Rs 50.65 | -45.0% | Rs 97.63 | Rs 47.68 | Rs 98.34 | Rs 471.39 |
| Hyderabad | -Rs 263,896 | -Rs 52.14 | -45.5% | Rs 97.14 | Rs 49.65 | Rs 101.80 | Rs 478.21 |

![City CM](../charts/03_cm_per_order_by_city.png)
![City night vs day](../charts/04_city_night_vs_day.png)

- **Most profitable city:** Bengaluru (Rs 80.06 per order, all orders). **Least profitable:** Hyderabad (Rs 72.48); Gurugram is within Rs 0.09 of it, so treat them as tied.
- **Most negative night contribution per order:** Hyderabad (-Rs 52.14), then Gurugram (-Rs 50.65). **Highest night volume:** Bengaluru (10,070 night orders). **Highest fixed-cost burden per night order:** Hyderabad (Rs 101.80).
- Every city has the same fixed cost (Rs 515,200) because each has four night stores, yet night order volume differs by 2.0x. Night contribution before fixed cost per order is similar everywhere (Rs 47.68-Rs 49.65); **the city difference is entirely volume per store**, not margin.
- **Expansion:** no city is contribution-positive at night today. Bengaluru is closest (-Rs 1.77 per night order) and has the highest share of store-nights covering their cost (43.8%; Mumbai 18.8%, Hyderabad 0.4%, Gurugram 0.0%). It is a candidate to **optimise, not expand**. **Restructuring needed:** Hyderabad and Gurugram (-Rs 52.14 and -Rs 50.65), where stores average 22.6 and 23.4 orders per night against break-even of 46.3 and 48.2. Mumbai (-Rs 9.41) is in between.

## 8. Store-level profitability (16 night-enabled stores, 56 nights) [ACTUAL]
| store_id | city | store_nights | zero_order_store_nights | night_orders | Avg orders/active night | Min orders/night | fixed_cost_total | unallocated_fixed_cost | net_revenue | variable_costs | contribution_before_fixed | contribution_after_fixed | cm_per_night_order | fixed_cost_per_night_order | Nights CM>=0 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SBEN01 | Bengaluru | 56 | 0 | 2,588 | 46.2 | 26 | Rs 128,800 | Rs 0 | Rs 297,657 | Rs 168,220 | Rs 129,437 | Rs 637 | Rs 0.25 | Rs 49.77 | 29 |
| SBEN03 | Bengaluru | 56 | 0 | 2,471 | 44.1 | 28 | Rs 128,800 | Rs 0 | Rs 283,771 | Rs 160,615 | Rs 123,156 | -Rs 5,644 | -Rs 2.28 | Rs 52.12 | 25 |
| SBEN00 | Bengaluru | 56 | 0 | 2,517 | 44.9 | 33 | Rs 128,800 | Rs 0 | Rs 286,452 | Rs 163,605 | Rs 122,847 | -Rs 5,953 | -Rs 2.36 | Rs 51.17 | 23 |
| SBEN02 | Bengaluru | 56 | 0 | 2,494 | 44.5 | 24 | Rs 128,800 | Rs 0 | Rs 284,054 | Rs 162,110 | Rs 121,944 | -Rs 6,856 | -Rs 2.75 | Rs 51.64 | 21 |
| SMUM02 | Mumbai | 56 | 0 | 2,311 | 41.3 | 21 | Rs 128,800 | Rs 0 | Rs 264,477 | Rs 150,215 | Rs 114,262 | -Rs 14,538 | -Rs 6.29 | Rs 55.73 | 16 |
| SMUM00 | Mumbai | 56 | 0 | 2,169 | 38.7 | 26 | Rs 128,800 | Rs 0 | Rs 247,952 | Rs 140,985 | Rs 106,967 | -Rs 21,833 | -Rs 10.07 | Rs 59.38 | 9 |
| SMUM01 | Mumbai | 56 | 0 | 2,248 | 40.1 | 24 | Rs 128,800 | Rs 0 | Rs 252,930 | Rs 146,120 | Rs 106,810 | -Rs 21,990 | -Rs 9.78 | Rs 57.30 | 11 |
| SMUM03 | Mumbai | 56 | 0 | 2,245 | 40.1 | 30 | Rs 128,800 | Rs 0 | Rs 248,664 | Rs 145,925 | Rs 102,739 | -Rs 26,061 | -Rs 11.61 | Rs 57.37 | 6 |
| SHYD03 | Hyderabad | 56 | 0 | 1,298 | 23.2 | 13 | Rs 128,800 | Rs 0 | Rs 150,178 | Rs 84,370 | Rs 65,808 | -Rs 62,992 | -Rs 48.53 | Rs 99.23 | 0 |
| SGUR02 | Gurugram | 56 | 0 | 1,308 | 23.4 | 10 | Rs 128,800 | Rs 0 | Rs 149,585 | Rs 85,020 | Rs 64,565 | -Rs 64,235 | -Rs 49.11 | Rs 98.47 | 0 |
| SHYD01 | Hyderabad | 56 | 0 | 1,263 | 22.6 | 12 | Rs 128,800 | Rs 0 | Rs 144,825 | Rs 82,095 | Rs 62,730 | -Rs 66,070 | -Rs 52.31 | Rs 101.98 | 0 |
| SGUR03 | Gurugram | 56 | 0 | 1,322 | 23.6 | 13 | Rs 128,800 | Rs 0 | Rs 148,438 | Rs 85,930 | Rs 62,508 | -Rs 66,292 | -Rs 50.14 | Rs 97.43 | 0 |
| SHYD02 | Hyderabad | 56 | 0 | 1,240 | 22.1 | 14 | Rs 128,800 | Rs 0 | Rs 142,379 | Rs 80,600 | Rs 61,779 | -Rs 67,021 | -Rs 54.05 | Rs 103.87 | 1 |
| SGUR00 | Gurugram | 56 | 0 | 1,269 | 22.7 | 14 | Rs 128,800 | Rs 0 | Rs 143,868 | Rs 82,485 | Rs 61,383 | -Rs 67,417 | -Rs 53.13 | Rs 101.50 | 0 |
| SGUR01 | Gurugram | 56 | 0 | 1,340 | 23.9 | 12 | Rs 128,800 | Rs 0 | Rs 148,463 | Rs 87,100 | Rs 61,363 | -Rs 67,437 | -Rs 50.33 | Rs 96.12 | 0 |
| SHYD00 | Hyderabad | 56 | 0 | 1,260 | 22.5 | 15 | Rs 128,800 | Rs 0 | Rs 142,887 | Rs 81,900 | Rs 60,987 | -Rs 67,813 | -Rs 53.82 | Rs 102.22 | 0 |

![Store ranking](../charts/05_store_ranking.png)

- **Highest contribution:** SBEN01 (Rs 637); it is the **only** store above zero (1 of 16). **Lowest:** SHYD00 (-Rs 67,813). **Highest volume:** SBEN01 (2,588); **lowest:** SHYD02 (1,240). **Highest fixed cost per order:** SHYD02 (Rs 103.87).
- **Zero-order store-nights: none at any store**, so ranking by zero-order frequency gives a tie at 0%. The data cannot distinguish "zero demand" from "store unavailable" because there are no zero-order nights and no operating-status field.
- **Consistently underutilised:** all eight Hyderabad and Gurugram stores average 22.1-23.9 orders per night (about half the break-even level) and cover their cost on 1 of 448 store-nights. The four Bengaluru stores average 45.0.

## 9. Break-even analysis [DERIVED from observed unit economics; not a forecast]
Break-even orders per store-night = Rs 2,300 / average contribution before fixed cost per night order (store-specific). Overall: Rs 2,300 / Rs 48.71 = **47.2 orders**, against an actual average of 32.7: a gap of **14.5 additional orders per store-night (+44%)**. Contribution before fixed cost is positive everywhere, so a break-even exists.
| level | key | avg_orders_per_store_night | cbf_per_night_order | break_even_orders_per_store_night | Extra orders needed | Store-nights CM>=0 | Store-nights at/above store break-even |
|---|---|---:|---:|---:|---:|---:|---:|
| overall | all night-enabled stores | 32.7 | Rs 48.71 | 47.2 | 14.5 | 15.7% | 13.1% |
| city | Bengaluru | 45.0 | Rs 49.39 | 46.6 | 1.6 | 43.8% | 39.7% |
| city | Gurugram | 23.4 | Rs 47.68 | 48.2 | 24.8 | 0.0% | 0.0% |
| city | Hyderabad | 22.6 | Rs 49.65 | 46.3 | 23.7 | 0.4% | 0.0% |
| city | Mumbai | 40.1 | Rs 48.01 | 47.9 | 7.9 | 18.8% | 12.5% |

- **Percentage of store-nights reaching break-even: 15.7%** (141 of 896) judged on actual night contribution; 13.1% judged by the store-specific order threshold (the two differ because basket mix varies by night).
- Store break-evens range 45.4-50.3 orders; the largest gaps are SGUR01 (26.3 short), SGUR03 (25.0 short), SHYD00 (25.0 short). Full per-store table: `break_even_analysis.csv`; per store-night: `store_night_economics.csv`.
![Actual vs break-even](../charts/08_actual_vs_breakeven.png)

## 10. Sensitivity analysis [SCENARIOS; none is an actual result]
| scenario | label | Night orders | Night CM | Night CM/order | Overall CM since launch | Change in night CM |
|---|---|---:|---:|---:|---:|---:|
| Current fixed cost | Actual | 29,343 | -Rs 631,513 | -Rs 21.52 | Rs 13,398,800 | Rs 0 |
| Fixed store cost -10% | Scenario | 29,343 | -Rs 425,433 | -Rs 14.50 | Rs 13,604,880 | Rs 206,080 |
| Fixed store cost -20% | Scenario | 29,343 | -Rs 219,353 | -Rs 7.48 | Rs 13,810,960 | Rs 412,160 |
| Fixed store cost -30% | Scenario | 29,343 | -Rs 13,273 | -Rs 0.45 | Rs 14,017,040 | Rs 618,240 |
| Fixed cost at break-even level | Scenario | 29,343 | Rs 0 | Rs 0.00 | Rs 14,030,314 | Rs 631,513 |
| Close 1 lowest-contribution night store(s) | Scenario | 28,083 | -Rs 563,700 | -Rs 20.07 | Rs 13,466,614 | Rs 67,813 |
| Close 2 lowest-contribution night store(s) | Scenario | 26,743 | -Rs 496,263 | -Rs 18.56 | Rs 13,534,051 | Rs 135,250 |
| Close 3 lowest-contribution night store(s) | Scenario | 25,474 | -Rs 428,846 | -Rs 16.83 | Rs 13,601,467 | Rs 202,667 |
| Close 4 lowest-contribution night store(s) | Scenario | 24,234 | -Rs 361,826 | -Rs 14.93 | Rs 13,668,488 | Rs 269,688 |
| Close 5 lowest-contribution night store(s) | Scenario | 22,912 | -Rs 295,534 | -Rs 12.90 | Rs 13,734,780 | Rs 335,979 |
| Close 6 lowest-contribution night store(s) | Scenario | 21,649 | -Rs 229,464 | -Rs 10.60 | Rs 13,800,850 | Rs 402,049 |
| Close 7 lowest-contribution night store(s) | Scenario | 20,341 | -Rs 165,229 | -Rs 8.12 | Rs 13,865,085 | Rs 466,284 |
| Close 8 lowest-contribution night store(s) | Scenario | 19,043 | -Rs 102,237 | -Rs 5.37 | Rs 13,928,076 | Rs 529,276 |
| Close all 15 stores with negative night contribution | Scenario | 2,588 | Rs 637 | Rs 0.25 | Rs 14,030,950 | Rs 632,150 |
| Remove free-delivery waiver at night (fee Rs25 for all night orders) | Scenario | 29,343 | -Rs 237,663 | -Rs 8.10 | Rs 13,792,650 | Rs 393,850 |
| Night rider cost -10% (separate scenario) | Scenario | 29,343 | -Rs 461,324 | -Rs 15.72 | Rs 13,568,990 | Rs 170,189 |
| Night rider cost -20% (separate scenario) | Scenario | 29,343 | -Rs 291,135 | -Rs 9.92 | Rs 13,739,179 | Rs 340,379 |
| Revert free-delivery group to control terms (Rs25 fee; volume falls to control per-user rate) | Scenario | 27,305 | -Rs 368,266 | -Rs 13.49 | Rs 13,662,048 | Rs 263,248 |

![Sensitivity](../charts/09_sensitivity.png)

- **Fixed cost alone:** cuts of 10/20/30% improve night CM by Rs 206,080, Rs 412,160 and Rs 618,240; night is still -Rs 13,273 at -30%. Break-even needs a cut of **30.6%** (to Rs 1,595.19 per store-night).
- **Store count (orders at closed stores assumed lost; no location data to model re-routing):** each closure helps because every store has negative CM, but closing stores forfeits their before-fixed contribution; closing the 15 negative stores leaves night CM at Rs 637 on 2,588 orders, i.e. effectively one store. This shows how little contribution the weak stores generate, not that the network should shrink to one store.
- **Fee waiver:** removing the night waiver improves night CM by Rs 393,850 only if volume is unchanged. Using the experiment's measured response instead (volume falls to the control rate), the gain is Rs 263,248, leaving night CM at -Rs 368,266.
- **Rider cost** (separate scenario): -10% / -20% improves night CM by Rs 170,189 / Rs 340,379.
- No single lever reaches break-even except a ~31% fixed-cost cut or a ~44% volume increase; combinations are needed.

## 11. Additional insights

### 11.1 Utilisation: low order density is the main driver [ACTUAL]
Night orders per store-night: mean 32.7, median 31, range 10-66. Zero-order 0.0%; 1-5 orders 0.0%; 6-10 0.11%; more than 10 99.89%.
| volume_bucket | store_nights | pct_store_nights | orders | cm_after_fixed | cm_per_store_night | cm_per_order |
|---|---:|---:|---:|---:|---:|---:|
| 0 (zero-order) | 0 | 0.0% | 0 | Rs 0 |  |  |
| 1-5 | 0 | 0.0% | 0 | Rs 0 |  |  |
| 6-10 | 1 | 0.1% | 10 | -Rs 1,824 | -Rs 1,823.97 | -Rs 182.40 |
| 11-19 | 110 | 12.3% | 1,884 | -Rs 162,896 | -Rs 1,480.88 | -Rs 86.46 |
| 20-29 | 310 | 34.6% | 7,490 | -Rs 346,818 | -Rs 1,118.77 | -Rs 46.30 |
| 30-39 | 184 | 20.5% | 6,379 | -Rs 116,742 | -Rs 634.47 | -Rs 18.30 |
| 40-49 | 213 | 23.8% | 9,389 | -Rs 26,513 | -Rs 124.48 | -Rs 2.82 |
| 50+ | 78 | 8.7% | 4,191 | Rs 23,280 | Rs 298.46 | Rs 5.55 |

![Distribution](../charts/06_store_night_distribution.png)
CM per order turns positive only in the 50+ bucket (8.7% of store-nights). Costs are spread over too few orders: the fixed cost per night order is Rs 70.23 on average, but Rs 103.87 at the thinnest store and Rs 49.77 at the busiest. Demand is concentrated by **city**, not by weekday: Bengaluru and Mumbai generate 64.9% of night orders with half the stores. Top stores: the top 4 stores (25% of stores) generate 34.3% of night orders (top 10% rounds up to 2 stores: 17.4%; top 20% and 25% both round up to 4 stores because there are only 16); the top four stores are all in Bengaluru.

### 11.2 Weekday vs weekend
| weekday | orders | orders_per_store_night | cm_after_fixed | cm_per_order |
|---|---:|---:|---:|---:|
| Monday | 4,134 | 32.3 | -Rs 90,543 | -Rs 21.90 |
| Tuesday | 4,240 | 33.1 | -Rs 94,555 | -Rs 22.30 |
| Wednesday | 4,308 | 33.7 | -Rs 84,593 | -Rs 19.64 |
| Thursday | 4,076 | 31.8 | -Rs 96,305 | -Rs 23.63 |
| Friday | 4,210 | 32.9 | -Rs 86,853 | -Rs 20.63 |
| Saturday | 4,166 | 32.5 | -Rs 92,431 | -Rs 22.19 |
| Sunday | 4,209 | 32.9 | -Rs 86,235 | -Rs 20.49 |

![Weekday](../charts/10_night_by_weekday.png)
Weekday nights average 32.8 orders per store-night and weekend nights 32.7; CM per order is -Rs 21.60 vs -Rs 21.33. **There is no meaningful weekday effect**; no day of the week is profitable. (Calendar date of the order is used; a Friday-evening order placed after midnight counts as Saturday.)

### 11.3 Discount dependency
| segment | orders | avg_gmv | avg_discount | discount_pct_gmv | net_revenue_per_order | cm_per_order |
|---|---:|---:|---:|---:|---:|---:|
| Day / no discount | 118,551 | Rs 575.46 | Rs 0.00 | 0.0% | Rs 141.60 | Rs 99.79 |
| Day / discounted | 25,832 | Rs 574.57 | Rs 65.54 | 11.4% | Rs 126.99 | Rs 85.18 |
| Night / no discount | 24,026 | Rs 475.68 | Rs 0.00 | 0.0% | Rs 116.21 | -Rs 19.00 |
| Night / discounted | 5,317 | Rs 472.33 | Rs 59.82 | 12.7% | Rs 102.41 | -Rs 32.91 |

Discounts are 18.1% of night orders and 17.9% of day orders; the night code is NIGHT15 and the day code SAVE15 (never crossed). Across all orders discounts are about 2.1% of GMV in every city. Because net revenue is 22% x (GMV - discount), a discount reduces net revenue by only 22% of its face value in this model: the average night discount of Rs 10.84 costs Rs 2.38 per order, Rs 69,977 in total, or 11.1% of the night loss. Discounted night orders earn Rs 37.41 before fixed cost against Rs 51.21 for non-discounted ones. **Baskets are not larger with discounts:** average GMV is Rs 557.12 discounted vs Rs 558.65 not. The Spearman correlation between GMV and discount among discounted orders (0.93) is mechanical (the discount is a share of basket value, capped) and says nothing about causation. Discounts are a minor driver of night losses.

### 11.4 Delivery fee impact
| segment | orders | avg_fee | Fee % of net rev | Fee covers % of rider cost | 22% goods margin/order | rider_cost_per_order |
|---|---:|---:|---:|---:|---:|---:|
| Night | 29,343 | Rs 11.58 | 10.2% | 20.0% | Rs 102.13 | Rs 58.00 |
| Day | 144,383 | Rs 15.00 | 10.8% | 43.1% | Rs 123.99 | Rs 34.81 |
| Night / control | 13,589 | Rs 25.00 | 19.7% | 43.1% | Rs 101.99 | Rs 58.00 |
| Night / free_delivery | 15,754 | Rs 0.00 | 0.0% | 0.0% | Rs 102.26 | Rs 58.00 |

Fees offset only 20.0% of night rider cost (day: 43.1%). The data show the control group paying Rs 25 at night and the free-delivery group paying Rs 0, versus Rs 15 for every day order.

### 11.5 Free-delivery experiment (random assignment, so effects can be read as causal for this experiment) [ACTUAL]
| group | assigned_users | night_orders | night_orders_per_user | day_orders_per_user | avg_night_fee | night_cbf_per_order | night_cbf_per_assigned_user |
|---|---:|---:|---:|---:|---:|---:|---:|
| free_delivery | 21,098 | 15,754 | 0.7467 | 3.4539 | Rs 0.00 | Rs 37.26 | Rs 27.82 |
| control | 20,902 | 13,589 | 0.6501 | 3.4213 | Rs 25.00 | Rs 61.99 | Rs 40.30 |

![Experiment](../charts/11_experiment_groups.png)
Free delivery lifted night orders per assigned user by **14.9%** (difference 0.097, 95% interval 0.067 to 0.126, so clearly positive), but contribution before fixed cost per assigned user fell **31.0%** (Rs 27.82 vs Rs 40.30): the extra orders do not make up for the Rs 25 fee given up (15,754 waived orders = Rs 393,850). Fixed cost does not change with order count, so the comparison before fixed cost is the right one. Day orders per user rose 1.0%, not distinguishable from zero (95% interval -0.026 to 0.091), so no day spillover is evident in these 8 weeks. Habit formation beyond the window (repeat behaviour) is not measured here.

### 11.6 Refunds (outside the brief formula) [SCENARIO]
The contribution formula ignores refunds. Assuming refunded GMV loses the 22% goods margin (an assumption, not stated in the cost sheet), since-launch night refunds of Rs 378,998 would reduce night contribution by Rs 83,380 (to -Rs 714,893) and day contribution by Rs 330,832. Refunds are attributed to the original order's night/day band. This does not change any conclusion.

### 11.7 Basket size [ACTUAL]
Quartile cut-offs (since launch, all orders): Rs 370 / Rs 504 / Rs 684.
| day_part | basket_band | orders | avg_gmv | net_revenue_per_order | CBF/order | cm_per_order | % orders with negative CBF |
|---|---|---:|---:|---:|---:|---:|---:|
| Day | Q1 (<= Rs370) | 32,497 | Rs 291.75 | Rs 77.43 | Rs 35.60 | Rs 35.60 | 0.4% |
| Day | Q2 (to Rs504) | 35,603 | Rs 436.76 | Rs 108.52 | Rs 66.72 | Rs 66.72 | 0.0% |
| Day | Q3 (to Rs684) | 37,272 | Rs 586.42 | Rs 141.10 | Rs 99.28 | Rs 99.28 | 0.0% |
| Day | Q4 (> Rs684) | 39,011 | Rs 927.32 | Rs 216.05 | Rs 174.25 | Rs 174.25 | 0.0% |
| Night | Q1 (<= Rs370) | 10,936 | Rs 278.96 | Rs 71.32 | Rs 6.32 | -Rs 63.92 | 36.5% |
| Night | Q2 (to Rs504) | 7,828 | Rs 433.66 | Rs 104.37 | Rs 39.37 | -Rs 30.92 | 0.0% |
| Night | Q3 (to Rs684) | 6,158 | Rs 582.61 | Rs 136.80 | Rs 71.80 | Rs 1.52 | 0.0% |
| Night | Q4 (> Rs684) | 4,421 | Rs 883.75 | Rs 202.94 | Rs 137.94 | Rs 67.90 | 0.0% |

Low-value baskets are disproportionately weak at night: the lowest quartile (10,936 night orders, 37.3% of night volume) earns Rs 6.32 before fixed cost and 36.5% of them lose money even before fixed cost. Night variable cost is Rs 65 per order, so (with no discount) a basket needs GMV of about Rs 182 with a Rs 25 fee, or Rs 295 with a free-delivery fee, just to cover rider and packaging (derived from the formula).

### 11.8 Operational efficiency
| segment | orders | On-time % | Avg delivered min | % promised 10 min |
|---|---:|---:|---:|---:|
| Night | 29,343 | 80.3% | 12.5 | 0% |
| Day | 144,383 | 66.6% | 9.1 | 100% |
| Night / Bengaluru | 10,070 | 80.3% | 12.5 | 0% |
| Night / Gurugram | 5,239 | 79.9% | 12.6 | 0% |
| Night / Hyderabad | 5,061 | 80.1% | 12.5 | 0% |
| Night / Mumbai | 8,973 | 80.7% | 12.5 | 0% |

Night delivery looks "more on time" (80.3% vs 66.6%) only because the night orders carry a 15-minute promise and day orders a 10-minute promise; night deliveries take longer (12.5 vs 9.1 minutes). On time is unrelated to contribution (night CBF Rs 48.72 on time vs Rs 48.65 late). City, delivery time or store do not explain weak contribution beyond volume per store; no causal claim is made.

### 11.9 Store consolidation: a hypothesis, not a finding [SCENARIO / LIMITATION]
No location or service-area data exists, so re-routing cannot be tested. **If** Hyderabad and Gurugram night demand could be served from two stores each with no order loss, the arithmetic would be: Hyderabad 45.2 orders per store-night (break-even 46.3), Gurugram 46.8 (break-even 48.2), fixed cost saved Rs 515,200, leaving night CM in those two cities at -Rs 6,296 and -Rs 7,780 (about break-even). Needs operational validation (delivery radius, 10-minute promise, rider capacity).

## 12. Business recommendations
1. **Restructure the night footprint in Hyderabad and Gurugram** (test two-store coverage in a pilot). These two cities lose Rs 529,276 of the Rs 631,513 night loss (84%). Do not expand night stores anywhere until a city reaches about 47 orders per store-night.
2. **End or restructure the night free-delivery waiver.** The experiment shows it lowers contribution per user by Rs 12.48; reverting is worth about Rs 263,248 (volume-adjusted) to Rs 393,850 (volume held). Consider a minimum basket for free night delivery instead of a blanket waiver.
3. **Fix the small-basket economics and rider cost at night.** About 37% of night orders (baskets up to Rs 370) barely cover variable cost; a night minimum basket or a small-order fee, and a review of the Rs 58 night rider rate, address the second-largest cost (each 10% cut in night rider cost is worth Rs 170,189).
4. Keep measuring whether night creates habits (M3): the contribution loss here is only worth carrying if repeat behaviour justifies it; M2 cannot show that.

## 13. Limitations
- **Fixed-cost scope:** only night-store cost (Rs 2,300) is modelled; no activation dates exist, so all 16 stores are assumed active on all 56 nights (supported by minimum 10 orders per store-night).
- Contribution margin excludes overheads, marketing, day-store fixed costs and refunds (scenario only). Not net profit.
- Cost inputs are taken as given; discount funding beyond the 22% formula, rider incentives and wastage are unknown.
- Scenarios (sections 10, 11.6, 11.9) are arithmetic what-ifs that assume no behavioural response unless stated; closed-store scenarios assume lost orders.
- Observation window is 8 weeks post-launch; no seasonality or maturation curve can be assessed. The experiment's cross-group comparison is randomised; all other comparisons (city, hour, discount) are observational.
- Night demand collapses after hour 00; no data on whether shorter night hours would help (store hours are not modelled).

## 14. Validation and reconciliation (all executed by the script)
| Check | Expected | Actual | Result |
|---|---|---|---|
| Cost files agree with the financial rules stated in the brief | margin .22, packaging 7, night store 2300, 24 rider rates | 0.22, 7.0, 2300.0, rates equal=True | PASS |
| fact_orders: unique order_id, all DELIVERED, no test rows | unique, DELIVERED, False | True, ['DELIVERED'], [np.False_] | PASS |
| M1 timestamp rule re-verified: created_at_ist = raw clock (+05:30 only for UTC rows); UTC rows are exactly the Z / legacy_pos rows | 0 differences | 0 differences | PASS |
| Join row counts unchanged; no unmatched store/customer keys | 316981 | 316981 | PASS |
| Zero-order store-nights are retained with the full fixed cost (function test on a modified copy) | row kept, orders 0, unallocated 2300 | rows 896, orders 0, unallocated 2300 | PASS |
| 1 Every delivered order exactly once | 316981 unique | 316981 unique of 316981 | PASS |
| 2 Order counts match before/after every join | 316981 | 316981 | PASS |
| 3 GMV reconciles to fact_orders (also night+day, hourly, city) | 179631206.20 | 179631206.20 / 179631206.20 | PASS |
| 4 Discounts reconcile to fact_orders | 3707360.81 | 3707360.81 | PASS |
| 5 Net revenue = 22% x (GMV - discount) + fee (independent recompute, every order) | max abs diff < 1e-9 | 0.00e+00 | PASS |
| 6 Rider cost matches the brief's hour bands (hours 3, 21, 22 spot-checked; hours 4-5 have no orders so the Rs42 morning rate is never applied) | 0 mismatches | 0 mismatches | PASS |
| 7 Packaging = Rs7 x delivered orders | 2,218,867 | 2,218,867 | PASS |
| 8 Fixed cost covers every eligible store-night (incl. zero-order) | 896 store-nights = Rs2,060,800 | 896 rows = Rs2,060,800; zero-order rows 0 | PASS |
| 9 Allocated + unallocated = total fixed cost | 2,060,800.00 | 2,060,800.00 (order-level allocated 2,060,800.00) | PASS |
| 10 Night + day orders = delivered orders | 316981 | 29343+287638 | PASS |
| 11 24 hourly order counts sum to total (since launch and all period) | 173726 / 316981 | 173726 / 316981 | PASS |
| 12 City totals reconcile (orders, GMV, net revenue, CM) | 173726, 23403846.33 | 173726, 23403846.33 | PASS |
| 13 Store totals reconcile to the night operation | 29343, CM -631,513.43 | 29343, CM -631,513.43 | PASS |
| 14 No negative / impossible monetary values | all zero | {'gmv_le0': 0, 'disc_lt0': 0, 'disc_gt_gmv': 0, 'fee_lt0': 0, 'rider_le0': 0, 'nr_le0': 0} | PASS |
| 15 Division-by-zero guards: no order has net revenue <= 0; empty hours and zero-order store-nights are handled without division | 0 undefined order-level CM%; empty hours show NaN (not 0/inf) | 0 undefined; empty hours [4, 5] with per-order metrics NaN=True; zero-order store-nights 0 | PASS |
| 16 No duplicate order_id after joins / in order-level output | 0 | 0 | PASS |
| 17 No missing cost assignments | 0 | 0 | PASS |
| 18 Night = [00:00,04:00) IST: recomputed flag equals M1 flag, boundary hours 3 vs 4 correct, no pre-launch night orders, no night order at non-night store | 0 differences | 0 diff; hr3 night=True, hr4 night=False; pre-launch night 0; non-enabled 0 | PASS |
| 19 Allocation: each store-night with orders allocates exactly Rs2,300 across its orders | 0 store-nights off | 0 off | PASS |
| 20 Contribution identity: CM = net revenue - rider - packaging - fixed (aggregate) | 13,398,800.33 | 13,398,800.33 | PASS |
| 21 Cancelled and refund rows excluded from the delivered model | 0 overlap | 0 cancelled, 0 refund-id overlaps | PASS |
| 22 Source files unmodified during run | hashes equal | equal | PASS |

Passed: 27 of 27. Source files were hash-compared before and after the run.

## CFO summary
1. **Is night contribution-positive?** No. -Rs 631,513 since launch (-Rs 21.52 per order; Rs 48.71 per order before fixed store cost).
2. **Best city:** Bengaluru (Rs 80.06 per order overall; night -Rs 1.77). 3. **Worst city:** Hyderabad (Rs 72.48 overall; night -Rs 52.14), tied with Gurugram; worst night city is Hyderabad.
4. **Underutilised stores:** all eight Hyderabad and Gurugram stores (22-24 orders per night); none had a zero-order night.
5. **Biggest cost driver:** the fixed night-store cost (51.9% of night costs; Rs 70.23 per night order), then rider cost (Rs 58.00).
6. **Break-even:** about 47 orders per store-night (store range 45-50) vs 33 today.
7. **Top three actions:** (a) restructure Hyderabad and Gurugram night stores; (b) end the blanket night free-delivery waiver; (c) address small night baskets and the Rs 58 night rider rate.

## Appendix A: Data dictionary (fields used in M2)
| Field | Meaning | Source |
|---|---|---|
| fact_orders.order_id / customer_id / store_id / city | Order, customer, store keys and standardised city | M1 |
| fact_orders.created_at_ist, order_date_ist, order_hour_ist | Order timestamp, date and hour in IST | M1 (re-verified) |
| fact_orders.gmv, discount, delivery_fee | Basket value, discount applied, fee charged (Rs) | M1 |
| fact_orders.promised_minutes, delivered_minutes | Promised and actual delivery minutes (for on-time) | M1 |
| dim_stores.night_enabled | Whether the store runs the night operation | M1 |
| dim_experiment_assignment.experiment_group | free_delivery or control | M1 |
| cost_sheet.json | 22% margin, Rs 7 packaging, Rs 2,300 night store cost | Raw dataset |
| cost_rider_by_hour.csv | Rider cost per order by hour | Raw dataset |
| net_revenue (derived) | 0.22 x (gmv - discount) + delivery_fee | M2 |
| rider_cost, packaging_cost (derived) | Hourly rider rate; Rs 7 | M2 |
| fixed_store_cost_alloc (derived) | Rs 2,300 / night orders of that store that night | M2 |
| contribution_before_fixed, contribution_margin, cm_pct (derived) | Net revenue - rider - packaging; minus allocated fixed; CM / net revenue | M2 |

Output files are in `datasets/`: order_level_unit_economics, hourly_unit_economics, city_unit_economics, store_unit_economics, store_night_economics, break_even_analysis, sensitivity_analysis, validation_results, plus supporting tables.
