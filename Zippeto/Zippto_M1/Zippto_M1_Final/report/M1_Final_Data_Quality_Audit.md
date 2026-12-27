# Zippto Night Owl — Independent M1 Data Quality Audit & Revalidation Report

**Dataset:** Zippto Night Owl v1.1 (`zippto_night_owl_v1.1.zip`, SHA-256: `51695f151f55...`)  
**Analysis Window:** 3 August 2026 (`06:00:31 IST`) to 23 November 2026 (`05:03:47 IST`) — 16 weeks; Night Owl Launch: `2026-09-28 00:00:00 IST`  
**Audit Execution Date:** 2026-12-22 (UTC)  
**Validation Engines:** Python `3.12.16` (`pandas`, `numpy`) + DuckDB SQL (`v2.0.1`) | MySQL 8.0-compatible scripts supplied separately (not executed)  
**Audit Status:** **COMPLETE** — **103/103 reported metrics VERIFIED (0 MISMATCH)** | **30 PASS, 0 FAIL, 2 INFO/INFO_ISOLATED**

---

## 1. Executive Summary

This report presents a **fully independent re-audit, revalidation, and final documentation** of the Zippto Night Owl M1 Data Quality Audit. Every figure, ratio, cleaning rule, assumption, and validation check in the prior M1 draft was treated as **unverified** and independently recomputed directly from the immutable raw CSV source files in `data/raw/`.

### Key Verified Findings

- **Exact raw-to-clean reconciliation (`diff = 0`):** From **`340,249` raw rows** in `orders.csv` (`336,547` distinct `order_id`), deterministic cleaning produces **`316,981` delivered orders** (`fact_orders`), **`10,005` refund transactions** (`fact_refunds`), **`8,661` cancelled orders** (`cancelled_orders`), **`900` unique test orders** isolated (`excluded_test_orders`), and **`3,702` duplicate excess rows** removed.
- **100% numeric agreement with original M1 report:** All **103 of 103** independently audited numerical statements from the supplied M1 report match both independent **Python** and **DuckDB SQL** calculations with **0 mismatches** (see full register in **Section 15.1**).
- **Important new findings uncovered by independent Phase 5 & Phase 6 auditing:**
  1. **QA artifact `discount > gmv` (`171` raw / `168` deduplicated rows):** Every row where `discount > gmv` belongs to `is_test = True` (`C_TEST_QA`, GMV fixed at ₹1.00 with promo discounts up to ₹75.00, creating up to 7,500% effective discounts). **Zero non-test rows** violate `discount <= gmv`. Thus, the original draft's "0 field-level validity failures" holds only for its stated non-negativity rule, not for the stricter commercial rule `discount <= gmv`.
  2. **Overlapping duplicate defect types:** Of the `1,547` cross-system duplicate pairs (`app` + `legacy_pos`), **`772` pairs (49.9%)** *also* differ in raw city spelling. Mutually exclusive prioritization retains the `1,547 + 1,133 + 1,022 = 3,702` total cleanly.
  3. **Upgraded statistical proof of timezone convention (`legacy_pos = UTC`, `app = IST`):** Beyond the trailing-`Z` pattern and 1,547 exact +330-min duplicate matches, the 24-hour demand profile Pearson correlation jumps from **`r = -0.0423`** (raw UTC) to **`r = +0.9995`** (converted IST). In addition, **100.0%** of `NIGHT15` promo rows occur during `00:00–03:59 IST` post-launch, **0** pre-launch delivered/cancelled orders occur at night, and **0** delivered/cancelled orders occur during `04:00–05:59 IST` (all `899` rows in those two hours are +6-hour refund events).
  4. **Experiment integrity verified (`SRM p = 0.3389`, 100% fee compliance):** All `42,000` assigned customers (`21,098` `free_delivery`, `20,902` `control`) were assigned on `2026-09-28` with zero duplicates, zero post-launch orders preceding assignment, and **100.00% delivery-fee compliance** (post-launch night: `control = ₹25.00`, `free_delivery = ₹0.00`; post-launch day: both `₹15.00`).
  5. **Refund row structure & lag edge case:** All `10,005` cleaned refund rows carry `discount = ₹0.00`, `delivery_fee = ₹0.00`, `promo_code = NULL`, exact `6.0`-hour lag, and `0` attribute mismatches against their original delivered orders. Because of the 6-hour lag, **`33` refunds of pre-launch orders** post *after* launch, and **`36` refunds of post-launch orders** post *after* the 16-week cutoff (`2026-11-23 00:00 IST`).
  6. **Inactive customer denominator (ITT safeguard):** **`1,666` of `42,000` assigned customers (3.97%)** have zero delivered orders (`68` placed cancelled orders only; `1,598` placed zero orders of any kind). All `42,000` must remain in the Intent-to-Treat (ITT) denominator for M2 experiment evaluation.
  7. **Test-order orphan specificity:** All `900` excluded test orders fail FK lookup on `customer_id` (`C_TEST_QA`) and `experiment_assignment`, while **`900/900` resolve cleanly** on `store_id` and `rider_id`.

> **SQL Execution Transparency Note:** A live **MySQL 8.0** server was **not available** in this execution environment. Accordingly, no MySQL execution is claimed. Instead, all 10 validation suites (**32 SQL queries**) were executed independently using **DuckDB `v2.0.1`** directly against the preserved raw and cleaned CSVs (`audit_evidence/sql_execution_report.md`). Ten separate **MySQL 8.0-compatible** `.sql` scripts are supplied under `sql/` for downstream execution on MySQL 8.0.

---

## 2. Project Scope and Dataset Overview

Zippto Night Owl evaluates the launch of late-night quick-commerce delivery (`00:00–03:59 IST`, launched week 9 on `2026-09-28 00:00:00 IST`) alongside a randomized free-delivery experiment across four Indian cities (`Bengaluru`, `Gurugram`, `Hyderabad`, `Mumbai`). Milestone **M1** establishes a clean, reconciled, audited analytical layer prior to **M2** unit-economics and experiment readout.

### 2.1 Source Files Profiled

The v1.1 archive contains 9 files: 5 analytical CSVs profiled in M1, 2 cost reference files retained for M2 (`cost_sheet.json`, `cost_rider_by_hour.csv`), and 2 documentation files (`README.md`, `questions.md`).

| Source File | Raw Rows | Cols | Key Candidate | Distinct PK | Dup Excess | Null Cells | SHA-256 (first 12 hex) |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| `orders.csv` | 340,249 | 15 | `order_id` | 336,547 | 3,702 | 299,820 | `edc4f4fe3445` |
| `customers.csv` | 42,000 | 3 | `customer_id` | 42,000 | 0 | 0 | `27f8a912c857` |
| `stores.csv` | 28 | 3 | `store_id` | 28 | 0 | 0 | `1cb786716e2d` |
| `riders.csv` | 240 | 2 | `rider_id` | 240 | 0 | 0 | `08f1467ad0ae` |
| `experiment_assignment.csv` | 42,000 | 3 | `customer_id` | 42,000 | 0 | 0 | `93f293de82d9` |

### 2.2 Orders Schema (`orders.csv`)

| Column | Raw Type | Role / Treatment |
| --- | --- | --- |
| `order_id` | string | Business key after deduplication; refund rows end in `-R`; test IDs begin with `T` |
| `customer_id` | string | FK → `customers.customer_id` & `experiment_assignment.customer_id` (`C_TEST_QA` for test) |
| `store_id` | string | FK → `stores.store_id` |
| `rider_id` | string | FK → `riders.rider_id` |
| `city` | string | Standardized to 4 canonical names; raw string preserved in `city_raw` |
| `created_at` | string | Preserved in `created_at_raw`; normalized IST timestamp written to `created_at_ist` |
| `source_system` | string | `app` (naive IST) or `legacy_pos` (ISO-8601 UTC ending in `Z`) |
| `status` | string | `DELIVERED`, `REFUNDED`, or `CANCELLED` |
| `gmv` | float64 | Positive for delivered/cancelled; negative for refunds; ₹1.00 for QA test rows |
| `discount` | float64 | Non-negative; capped at ₹75.00; ₹0.00 when `promo_code` is NULL |
| `delivery_fee` | float64 | Non-negative; observed values: `₹0`, `₹15`, `₹25` |
| `promo_code` | string | Optional (`SAVE15`, `NIGHT15`, or NULL = no promo cross-checked against discount) |
| `promised_minutes` | int64 | Observed values: `10` (day) and `15` (night) |
| `delivered_minutes` | float64 | Populated on 100% of `DELIVERED` rows; NULL on `CANCELLED`/`REFUNDED` |
| `is_test` | bool | QA/internal traffic flag; excluded from analytical facts after deduplication |

### 2.3 Dimension Tables Overview

- **`customers.csv`:** `42,000` unique customers (`Bengaluru`: `14,374`; `Mumbai`: `12,641`; `Gurugram`: `7,527`; `Hyderabad`: `7,458`). Signup dates range from **`2025-06-30`** to **`2026-08-03`**. Zero nulls; canonical city names only.
- **`stores.csv`:** `28` unique stores (`7` per city: **`4` `night_enabled=True`** and **`3` `night_enabled=False`** in every city → `16` night-enabled, `12` day-only). Zero nulls; canonical city names only.
- **`riders.csv`:** `240` unique riders (`60` per city). Zero nulls; canonical city names only.
- **`experiment_assignment.csv`:** `42,000` unique assigned customers (**`21,098` `free_delivery`**, **`20,902` `control`**), all with `assigned_at = 2026-09-28`. Zero duplicates; zero nulls.

---

## 3. Data Profiling

### 3.1 Raw Order Distributions

| Dimension | Category | Raw Rows | Share of Raw (%) |
| --- | --- | ---: | ---: |
| Status | `DELIVERED` | 321,328 | 94.44% |
| Status | `REFUNDED` | 10,128 | 2.98% |
| Status | `CANCELLED` | 8,793 | 2.58% |
| Source system | `app` (naive timestamp, no `Z`) | 238,025 | 69.96% |
| Source system | `legacy_pos` (ISO-8601 UTC, ends `Z`) | 102,224 | 30.04% |
| Promo code | `<NULL>` | 280,899 | 82.56% |
| Promo code | `SAVE15` | 53,726 | 15.79% |
| Promo code | `NIGHT15` | 5,624 | 1.65% |
| Test flag | `is_test = False` | 339,332 | 99.73% |
| Test flag | `is_test = True` | 917 | 0.27% |
| Promised SLA | `10` minutes | 307,854 | 90.48% |
| Promised SLA | `15` minutes | 32,395 | 9.52% |

### 3.2 Numeric Distributions & IQR Outlier Profile (Cleaned Analytical Layer)

Extreme values were profiled using percentiles and Tukey's `1.5 × IQR` rule. **No valid outliers were removed automatically**, because high-basket orders (up to ₹4,088.40) and longer delivery times (up to 27 min) reflect legitimate operational tail behavior rather than data corruption.

| Field | n | Min | P25 | Median | Mean | P75 | P99 | Max | > IQR Upper | % Outside IQR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fact_orders.gmv | 316,981 | 53.51 | 376.34 | 511.17 | 566.69 | 694.10 | 1,472.09 | 4,088.40 | 10,777 | 3.40% |
| fact_orders.discount | 316,981 | 0.00 | 0.00 | 0.00 | 11.70 | 0.00 | 75.00 | 75.00 | 56,990 | 17.98% |
| fact_orders.delivery_fee | 316,981 | 0.00 | 15.00 | 15.00 | 14.68 | 15.00 | 25.00 | 25.00 | 13,589 | 9.26% |
| fact_orders.delivered_minutes | 316,981 | 4.00 | 7.00 | 9.00 | 9.44 | 12.00 | 18.00 | 27.00 | 1,053 | 0.33% |
| fact_refunds.abs_gmv | 10,005 | 24.55 | 180.45 | 286.62 | 337.29 | 432.38 | 1,094.25 | 3,166.67 | 384 | 3.84% |
| fact_refunds.refund_pct_of_orig_gmv | 10,005 | 20.00 | 40.00 | 60.00 | 60.01 | 80.00 | 99.00 | 100.00 | 0 | 0.00% |

> **Interpretation notes:** `discount` and `delivery_fee` show high "% outside IQR" purely because their IQRs are zero (`P25 = P75 = ₹0` for discount; `P25 = P75 = ₹15` for delivery fee). In `fact_orders`, **`29,513` raw rows** hit the exact `₹75.00` promotional discount cap. All delivery fees take exactly three legitimate values: `₹0.00` (`15,754` free-delivery night orders), `₹15.00` (`287,638` day orders), and `₹25.00` (`13,589` control night orders).

---

## 4. Data Quality Findings and Cleaning Decisions

A summary audit log of all eight identified issues (`DQ-01` through `DQ-08`) is shown below (`audit_evidence/data_quality_audit.csv`).

| ID | Issue | Checked | Affected | Changed | Removed/Isolated | Remaining | Treatment | Severity |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| DQ-01 | Duplicate order records | 340,249 | 7,404 | 0 | 3,702 | 336,547 | Deterministic deduplication (app > legacy_pos, then earliest row) | High |
| DQ-02 | Non-canonical city labels | 340,249 | 102,359 | 102,359 | 0 | 340,249 | Strip/lowercase explicit map to 4 canonical cities; retain city_raw | Medium |
| DQ-03 | Mixed UTC/IST timestamps | 340,249 | 102,224 | 102,224 | 0 | 340,249 | Convert legacy_pos (trailing Z) from UTC to IST (+05:30); retain created_at_raw | Critical |
| DQ-04 | Refund rows mixed with orders | 335,647 | 10,005 | 0 | 10,005 | 325,642 | Separate into fact_refunds.csv linked via original_order_id | High |
| DQ-05 | Cancelled orders mixed with delivered | 335,647 | 8,661 | 0 | 8,661 | 316,981 | Separate into cancelled_orders.csv | Medium |
| DQ-06 | Test/QA traffic (is_test=True) | 336,547 | 900 | 0 | 900 | 335,647 | Exclude from analytical facts; preserve in excluded_test_orders.csv | Medium |
| DQ-07 | Conditional NULL delivered_minutes | 340,249 | 18,921 | 0 | 0 | 340,249 | Retain NULL for CANCELLED/REFUNDED; never impute 0 | Low |
| DQ-08 | Optional NULL promo_code | 340,249 | 280,899 | 0 | 0 | 340,249 | Retain NULL; interpret as no promotion (100% discount=0 cross-check) | Low |

### 4.1 Duplicate Order Records (`DQ-01`)

- **Finding:** **`3,702` repeated `order_id`s** appear **exactly twice each** (`7,404` raw rows total; `3,702` excess rows to remove). **`1,133`** are exact duplicates across all 15 raw columns.
- **Additional overlap finding:** Among the `1,547` cross-system copies (`app` + `legacy_pos`), **`772` pairs (49.90%)** *also* carry differing raw city spellings (e.g., `'BLR'` vs `'Bengaluru'`). Under mutually exclusive classification, these are reported under `cross_system_app_legacy`.

| Duplicate Type | Delivered | Refunded | Cancelled | Total Excess | Share (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cross-system copy (`app` + `legacy_pos`)* | 1,459 | 50 | 38 | 1,547 | 41.8% |
| Exact duplicate (all 15 raw columns identical) | 1,053 | 42 | 38 | 1,133 | 30.6% |
| Same-system city spelling variant | 965 | 31 | 26 | 1,022 | 27.6% |
| **Total** | **3,477** | **123** | **102** | **3,702** | **100.0%** |

*\*Includes 772 pairs that also differ in raw city spelling.*

- **Conflict audit & deduplication policy:** After normalizing city labels and timestamps, **0 of 3,702 duplicate groups** exhibit any conflict across all 13 compared business attributes (`customer_id`, `store_id`, `rider_id`, `city`, `created_at_ist`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`). The pipeline fails immediately if future feeds contain conflicting duplicate attributes.
- **Deterministic tie-breaker:** Retain `app` over `legacy_pos` (same business content in v1.1; `app` is natively IST), then earliest raw occurrence for same-system duplicates.
- **Note on duplicate test rows:** **`17`** of the `3,702` duplicate excess rows are test orders (`16` delivered, `1` cancelled). Because deduplication executes *before* test exclusion, those `17` rows are counted once inside `3,702` and never double-counted.

![Duplicate Order Excess Rows by Category and Status](charts/02_duplicate_breakdown.png)

### 4.2 City Label Standardization (`DQ-02`)

`orders.csv` contains **`13` raw city labels** mapping to **4 canonical cities**. **`102,359` of `340,249` raw rows (30.08%)** require spelling, casing, or trailing-whitespace normalization (note trailing spaces on `'bengaluru '` and `'hyderabad '`). Zero rows are removed, and raw labels are preserved in `city_raw`. Before standardization, **`95,205` delivered rows** failed exact string matching against `dim_customers.city`; after standardization, **0 mismatches remain**.

| Raw Label | Standardized City | Raw Rows | Share (%) | Changed? |
| --- | --- | ---: | ---: | --- |
| BLR | Bengaluru | 11,501 | 3.38% | Yes |
| Bangalore | Bengaluru | 11,578 | 3.40% | Yes |
| Bengaluru | Bengaluru | 80,300 | 23.60% | No |
| `bengaluru ` | Bengaluru | 11,624 | 3.42% | Yes |
| Gurgaon | Gurugram | 9,228 | 2.71% | Yes |
| Gurugram | Gurugram | 42,640 | 12.53% | No |
| gurugram | Gurugram | 9,088 | 2.67% | Yes |
| Hyd | Hyderabad | 9,035 | 2.66% | Yes |
| Hyderabad | Hyderabad | 42,111 | 12.38% | No |
| `hyderabad ` | Hyderabad | 9,041 | 2.66% | Yes |
| Bombay | Mumbai | 15,687 | 4.61% | Yes |
| Mumbai | Mumbai | 72,839 | 21.41% | No |
| mumbai | Mumbai | 15,577 | 4.58% | Yes |

![City Label Standardization](charts/03_city_standardization.png)

### 4.3 Mixed UTC and IST Timestamps (`DQ-03`)

`README.md` states UTC and IST timestamps are mixed by `source_system`, without specifying which system uses which timezone. Our independent audit establishes **`legacy_pos = UTC`** and **`app = IST`** through **four independent lines of evidence**:

1. **100% deterministic format/marker separation:** All **`102,224/102,224`** `legacy_pos` rows use ISO-8601 `T...Z` format; **`0/238,025`** `app` rows contain `T` or `Z`.
2. **Exact cross-system match:** Across all **`1,547/1,547`** cross-system duplicate pairs, raw `app` wall-clock time minus raw `legacy_pos` wall-clock time equals **exactly `+330` minutes (`+05:30`)**.
3. **24-hour demand profile correlation:** Comparing hourly row-share distributions across all 24 hours, Pearson correlation between `app` and `legacy_pos` jumps from **`r = -0.0423`** (raw UTC clock) to **`r = +0.9995`** (converted `+05:30` IST) — see **Figure 4**.
4. **Operating-window & promo coherence:** After conversion, there are **`0`** pre-launch night orders (`00:00–03:59 IST`), **`0`** delivered/cancelled orders during `04:00–05:59 IST`, and **`100.0%`** of `NIGHT15` promo rows fall in `00:00–03:59 IST` post-launch.

![Hourly Demand Profile Proof: UTC vs IST](charts/04_utc_vs_ist_hourly_profile.png)

**Midnight-boundary verification (raw `legacy_pos` UTC rows):**

| Raw UTC Clock Minute | Raw Row Count | Verified Example UTC | Converted IST | Night Owl? |
| --- | ---: | --- | --- | --- |
| `23:59` | 2 | `2026-09-19T23:59:53Z` | `2026-09-20 05:29:53` | No |
| `00:00` | 1 | `2026-08-07T00:00:40Z` | `2026-08-07 05:30:40` | No |
| `18:29` | 65 | `2026-10-20T18:29:37Z` | `2026-10-20 23:59:37` | No |
| `18:30` | 70 | `2026-10-22T18:30:08Z` | `2026-10-23 00:00:08` | **Yes** |

**Measured classification impact (constant post-launch delivered cohort of `173,726` orders):**

- **Correct IST:** **`29,343` night orders (`16.89%`)**
- **Wrong UTC-as-IST:** **`23,876` night orders (`13.74%`)**
- **Misclassifications:** **`8,769` true night orders labelled day** and **`3,302` true day orders labelled night**.
- **Normalized IST range (all raw rows):** `2026-08-03 06:00:31` to `2026-11-23 05:03:47`.

> See **Assumption `ASM-01`** in Section 11 for contract-confirmation status.

### 4.4 Refund Transaction Separation (`DQ-04`)

Refunds are negative-GMV financial reversals (`status = 'REFUNDED'`) stored inside `orders.csv`. They are **not deleted** — they are separated into `fact_refunds.csv` with `original_order_id` (stripping the `-R` suffix) so they do not double-count order volume, distort AOV, or corrupt delivery-time/night-share metrics.

| Refund Integrity Check | Result |
| --- | ---: |
| Raw refund rows → dup excess removed → clean rows | `10,128` → `123` → **`10,005`** |
| Total refunded GMV (absolute value) | **₹3,374,553.45** |
| Linked to a delivered original / orphans / duplicate original IDs | **`10,005 / 10,005`** / `0` / `0` |
| Refund amount > original delivered GMV | **`0`** (`max diff = ₹0.00`) |
| Full refunds (100% of original GMV) | **`66`** (range: **`20.00%` to `100.00%`**, mean `60.01%`) |
| Refund `customer_id`, `store_id`, `rider_id`, `city` mismatches | **`0`** across all 4 attributes |
| Refund row `discount`, `delivery_fee`, non-null `promo_code` | **`₹0.00`**, **`₹0.00`**, **`0`** |
| Refund timestamp − original order timestamp | **Exactly `6.0` hours** for all `10,005` rows |
| Pre-launch order refunds landing post-launch (+6 hr lag) | **`33`** |
| Post-launch order refund events past 16-week cutoff (`2026-11-23`) | **`36`** |

### 4.5 Cancelled Orders (`DQ-05`)

After deduplication and test exclusion, **`8,661` cancelled orders** (`8,793` raw − `102` duplicate excess − `30` unique test cancelled) are isolated in `cancelled_orders.csv`. All have positive GMV, NULL `delivered_minutes`, and `0` night orders at non-night-enabled stores.

### 4.6 Test / QA Traffic Isolation (`DQ-06`)

| Test Traffic View | Delivered | Cancelled | Refunded | Total |
| --- | ---: | ---: | ---: | ---: |
| Raw `is_test = True` rows | 886 | 31 | 0 | **917** |
| Duplicate test excess rows removed in `DQ-01` | 16 | 1 | 0 | **17** |
| Unique test orders isolated (`excluded_test_orders.csv`) | **870** | **30** | **0** | **900** |

All `900` unique test orders share `customer_id = 'C_TEST_QA'`, `order_id` prefix `'T'`, and `gmv = ₹1.00` (`₹870` delivered GMV; `₹30` cancelled GMV). Crucially, **`171` raw (`168` deduplicated) test rows carry promo discounts up to ₹75.00 on a ₹1.00 GMV** (`discount > gmv`). No non-test orders begin with `'T'` or use `'C_TEST_QA'`. Test rows are excluded from analytical facts and preserved in `excluded_test_orders.csv`.

### 4.7 Missing Values and Conditional NULLs (`DQ-07`, `DQ-08`)

Total null cells in `orders.csv` = **`299,820`** (`280,899` in `promo_code` + `18,921` in `delivered_minutes`). All 13 required fields have **0 nulls**, and all 4 dimension tables have **0 nulls**.

- **`delivered_minutes` (`18,921` NULLs = 5.56%):** Occurs **exclusively** on `CANCELLED` (`8,793`) and `REFUNDED` (`10,128`) rows; **0** `DELIVERED` rows are null. **Treatment:** Retain NULL; never impute zero.
- **`promo_code` (`280,899` NULLs = 82.56%; fill rate 17.44%):** **100%** of NULL `promo_code` rows have `discount = ₹0.00`, and **100%** of populated rows (`SAVE15`: `53,726`; `NIGHT15`: `5,624`) have `discount > ₹0.00`. **Treatment:** Retain NULL and interpret as no promotion (see **Assumption `ASM-02`**).

![Missing-Value Structure and Refund Ratio Integrity Check](charts/07_missing_values_and_refund_ratios.png)

---

## 5. Additional Business-Rule & Phase 6 Validation

Beyond the original M1 checks, the following additional data-quality and experiment-integrity checks were executed:

1. **Refund ≤ Original Order GMV (`NEW-01`):** **`0`** violations across `10,005` refunds (`max(abs_refund − orig_gmv) = ₹0.00`).
2. **Refund Timestamp Ordering (`NEW-02`):** **`0`** refunds precede their original order; exact `6.0`-hour lag on all `10,005` rows.
3. **Refund Entity Mirroring (`NEW-03`):** **`0`** mismatches in `customer_id`, `store_id`, `rider_id`, or `city` between refund and original order.
4. **Commercial Discount Rule `discount ≤ gmv` (`NEW-04`, `NEW-05`):** **`0`** non-test violations; **`171` raw (`168` deduped) test rows** exceed GMV (`₹1.00` QA GMV vs up to `₹75.00` promo discount).
5. **Operating Hours Coherence (`04:00–05:59 IST`):** **`0`** delivered, cancelled, or test orders occur between `04:00` and `05:59 IST`. All `899` cleaned rows in that band are refund events from `22:00–23:59` orders (+6 hr lag).
6. **Promo Code Timing (`NIGHT15`):** **`100.0%`** of `NIGHT15` rows occur post-launch during `00:00–03:59 IST`.
7. **Experiment Assignment Integrity (`NEW-08` to `NEW-13`, `NEW-16`):**
   - `42,000` unique assignments; `0` duplicates; `0` invalid groups; `0` customers missing from experiment; `0` non-test orders missing assignment.
   - **Sample Ratio Mismatch (SRM):** `21,098` `free_delivery` vs `20,902` `control` (`χ² = 0.9147`, **`p = 0.3389`** → no SRM at `α = 0.01`).
   - **Assignment timing:** `0` customers signed up after `2026-09-28`; `0` post-launch delivered orders precede `2026-09-28`; `143,255` pre-launch delivered orders represent baseline history.
   - **Treatment Fee Compliance (100.00%):** Post-launch night (`29,343` orders): **all `15,754` `free_delivery` = `₹0.00`**, **all `13,589` `control` = `₹25.00`**. Post-launch day (`144,383` orders): **all `72,871` `free_delivery` & `71,512` `control` = `₹15.00`**.
   - **Quick M2 sanity check:** Post-launch night orders per assigned user = **`0.746706`** (`free_delivery`) vs **`0.650129`** (`control`), a **`+14.86%`** lift (preliminary sanity readout; formal inference belongs in M2).
   - **Zero-order assigned customers:** **`1,666`** (`3.97%`: `68` cancelled-only, `1,598` zero orders) must stay in the ITT denominator.
8. **Delivery SLA Distribution:** Promised `10` min (day, `n = 287,638`): min `4`, median `9`, P95 `15`, max `25`, on-time **`66.55%`**. Promised `15` min (night, `n = 29,343`): min `4`, median `13`, P95 `18`, max `27`, on-time **`80.31%`**. *(Post-launch day on-time = `66.58%`.)*

![Experiment Randomization Balance and Delivery SLA Distributions](charts/08_experiment_and_delivery_check.png)

---

## 6. Before-and-After Cleaning Summary & Reconciliation

### 6.1 Sequential Row-Count Reconciliation

| Pipeline Stage | Entering | Affected | Removed | Remaining | Audit Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| 1. Raw orders loaded | 340,249 | 0 | 0 | 340,249 | Source orders.csv |
| 2. Normalize city labels | 340,249 | 102,359 | 0 | 340,249 | 13 raw labels -> 4 canonical cities; city_raw preserved |
| 3. Normalize timestamps (UTC->IST) | 340,249 | 102,224 | 0 | 340,249 | legacy_pos Z->+05:30; app naive treated as IST; created_at_raw preserved |
| 4. Deduplicate by order_id | 340,249 | 3,702 | 3,702 | 336,547 | Prefer app over legacy_pos, then earliest row; 0 conflicting groups |
| 5. Exclude unique test orders | 336,547 | 900 | 900 | 335,647 | is_test=True saved to excluded_test_orders.csv |
| 6. Separate refund rows | 335,647 | 10,005 | 10,005 | 325,642 | status=REFUNDED saved to fact_refunds.csv |
| 7. Separate cancelled rows | 325,642 | 8,661 | 8,661 | 316,981 | status=CANCELLED saved to cancelled_orders.csv |
| FINAL. Delivered orders (fact_orders) | 316,981 | 0 | 0 | 316,981 | Equation check: 340249 = 3702 + 900 + 316981 + 10005 + 8661 (diff=0) |

### 6.2 Final Reconciliation Equation

$$
340,249 = 3,702 + 900 + 316,981 + 10,005 + 8,661
$$

- **Raw rows** = Duplicate excess + Unique test orders + Delivered orders + Refund transactions + Cancelled orders  
- **Reconciled total** = `340,249` (**difference = `0`**)

![End-to-End Raw-to-Clean Record Reconciliation Waterfall](charts/01_raw_to_clean_waterfall.png)

---

## 7. Data Quality Scorecard

This scorecard reports explicitly defined checks (not a synthetic composite index). The raw `discount ≤ GMV` and `Referential integrity` rows are newly added in this independent audit for full transparency.

| Dimension | Definition | Raw Score | Clean Score |
| --- | --- | ---: | ---: |
| Required-field completeness | Required fields non-null; delivered_minutes non-null on delivered rows | 100.00% | 100.00% |
| Uniqueness | Distinct order_id / raw rows (raw); unique PK in fact_orders (clean) | 98.91% | 100.00% |
| Field-level validity (stated rules) | Rows passing status/GMV sign/non-negative fee & discount/duration rules | 100.00% | 100.00% |
| Commercial discount rule (discount <= GMV) | Delivered/cancelled rows where discount <= GMV (new Phase 6 check) | 99.95% | 100.00% (non-test) |
| City consistency | Rows using one of 4 canonical city names / total rows | 69.92% | 100.00% |
| Time consistency (IST) | Rows natively expressed as IST (app naive rows) / total rows | 69.96% | 100.00% (normalized) |
| Referential integrity | Non-test deduplicated rows resolving all 4 FKs + refund->original FK | 99.73% (incl. 900 test)* | 100.00% (0 orphans) |

*\*Deduplicated basis: `335,647 / 336,547 = 99.73%` (the 900 excluded test rows fail `customer_id` and `experiment_assignment` lookup, while 0 test rows fail `store_id` or `rider_id`).*

![Data-Quality Scorecard: Raw vs Clean Analytical Layer](charts/06_dq_scorecard.png)

---

## 8. Business Impact of Data Quality Issues

| Failure Scenario (If Unfixed) | Verified Impact on Zippto Night Owl v1.1 |
| --- | --- |
| Duplicate delivered rows retained | **`3,461`** excess non-test delivered rows inflate GMV by **₹1,967,844.26** (**1.10%** of clean delivered GMV ₹179,631,206.20) |
| UTC clock strings read as IST | On the constant post-launch cohort (`173,726` orders), **`8,769`** true night orders become day and **`3,302`** day orders become night; night share drops from **`16.89%`** to **`13.74%`** |
| Refunds ignored | All-period delivered GMV (**₹179,631,206.20**) overstates net GMV (**₹176,256,652.75**) by **₹3,374,553.45** |
| Refunds attributed to event time (+6 hr lag) | Post-launch night refund-GMV rate jumps from **`2.72%`** to **`3.63%`** (**+0.91 pp** distortion); day rate falls from **`1.81%`** to **`1.66%`** |
| Test orders retained | **`870`** fake delivered orders (**₹870** GMV, with promo discounts up to ₹75 on ₹1 GMV) and **`900`** FK orphans contaminate analytics |
| City labels unstandardized | **`102,359`** raw rows (30.08%) fragment across 9 non-canonical labels, causing **`95,205`** delivered-order city mismatches against `dim_customers` |

> **Raw Delivered GMV Bridge:** Raw `DELIVERED` GMV (incl. dupes & test) = **₹181,599,936.46** = Clean (`₹179,631,206.20`) + Non-test dupes (`₹1,967,844.26`) + Raw test delivered (`₹886.00`, comprising `₹870.00` unique + `₹16.00` dupes).

![Impact of Timezone and Refund-Attribution Errors](charts/05_night_classification_impact.png)

---

## 9. Final Analytical Data Model

| Table | Grain | Primary Key | Rows | Key Relationships / Notes |
| --- | --- | --- | ---: | --- |
| `fact_orders` | 1 valid delivered order | `order_id` | 316,981 | FKs → customers, stores, riders, experiment; IST normalized |
| `fact_refunds` | 1 refund transaction | `order_id` (`-R`) | 10,005 | `original_order_id` → `fact_orders.order_id` (1:1); negative GMV retained |
| `cancelled_orders` | 1 deduped non-test cancellation | `order_id` | 8,661 | FKs → customers, stores, riders |
| `excluded_test_orders` | 1 deduped QA test order | `order_id` (`T*`) | 900 | Audit isolation table; never joined to KPIs |
| `dim_customers` | 1 customer | `customer_id` | 42,000 | Canonical city + `signup_date` |
| `dim_stores` | 1 store | `store_id` | 28 | Canonical city + `night_enabled` |
| `dim_riders` | 1 rider | `rider_id` | 240 | Canonical city |
| `dim_experiment_assignment` | 1 assigned customer | `customer_id` | 42,000 | `free_delivery` (21,098) / `control` (20,902); ITT denominator |

```mermaid
flowchart TD
  A["orders.csv (340,249 raw rows)"] --> B["Normalize city (102,359) & timestamps (102,224 UTC→IST)"]
  B --> C["Deduplicate by order_id (336,547 unique)"]
  B -. "3,702 excess rows (0 conflicts)" .-> D["duplicate_audit.csv"]
  C --> E["Exclude test orders (is_test=True)"]
  E -. "900 unique test orders" .-> F["excluded_test_orders.csv"]
  E --> G["335,647 non-test rows (0 FK orphans)"]
  G --> H["fact_orders (316,981 delivered)"]
  G --> I["fact_refunds (10,005 refunds)"]
  G --> J["cancelled_orders (8,661 cancelled)"]
```

```mermaid
erDiagram
  dim_customers ||--o{ fact_orders : places
  dim_stores ||--o{ fact_orders : fulfills
  dim_riders ||--o{ fact_orders : delivers
  dim_experiment_assignment ||--|| dim_customers : assigns
  fact_orders ||--o| fact_refunds : refunded_by
```

---

## 10. Validation and Reconciliation Evidence

### 10.1 Referential Integrity Checks (`335,647` Non-Test Deduplicated Rows)

| Relationship | Rows Checked | Orphans | City Mismatches |
| --- | ---: | ---: | ---: |
| `non_test.customer_id -> dim_customers.customer_id` | 335,647 | 0 | 0 |
| `non_test.store_id -> dim_stores.store_id` | 335,647 | 0 | 0 |
| `non_test.rider_id -> dim_riders.rider_id` | 335,647 | 0 | 0 |
| `non_test.customer_id -> dim_experiment_assignment.customer_id` | 335,647 | 0 | N/A |
| `fact_refunds.original_order_id -> fact_orders.order_id` | 10,005 | 0 | N/A |

*Note (informational):* On the `900` excluded test rows, `customer_id` and `experiment_assignment` produce **`900` orphans** each (`C_TEST_QA`), whereas `store_id` and `rider_id` produce **`0` orphans**.

### 10.2 Automated Validation Suite (`30 PASS`, `0 FAIL`, `2 INFO / INFO_ISOLATED`)

| Check ID | Validation Check | Actual | Expected | Result | Execution Engine |
| --- | --- | ---: | --- | --- | --- |
| ORIG-01 | Raw rows failing explicit field-level validity rules | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-02 | Duplicate order_id in fact_orders | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-03 | Non-delivered rows in fact_orders | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-04 | Test rows in fact_orders | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-05 | Null IST timestamps in fact_orders | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-06 | Non-canonical cities in fact_orders | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-07 | Refund rows inside fact_orders | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-08 | Refunds without delivered original | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-09 | Duplicate original_order_id in fact_refunds | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-10 | Delivered rows with null delivered_minutes | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-11 | Foreign-key orphans across non-test rows | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-12 | Dimension city mismatches across non-test rows | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-13 | Pre-launch night delivered orders | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-14 | Night orders at non-night-enabled stores (delivered) | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-15 | Non-refund order records after 16-week cutoff | 0 | 0 | PASS | Python + DuckDB SQL |
| ORIG-16 | Unreconciled raw rows | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-01 | Refund amount exceeding original order GMV | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-02 | Refund timestamp earlier than original order timestamp | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-03 | Refund attribute mismatches vs original order (cust/store/rider/city) | 0 | 0 | PASS | Python |
| NEW-04 | Non-test orders with discount > GMV | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-05 | Raw test orders with discount > GMV (QA artifact) | 171 | 0 | INFO_ISOLATED | Python + DuckDB SQL |
| NEW-06 | Null promo_code rows with non-zero discount | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-07 | Non-null promo_code rows with zero discount | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-08 | Duplicate customer assignments in experiment_assignment | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-09 | Inconsistent experiment group across a customer's orders | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-10 | Non-test orders missing experiment assignment | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-11 | Post-launch delivered orders placed before assigned_at | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-12 | Sample Ratio Mismatch (SRM) chi-square p-value (alpha=0.01) | 0.338879 | >= 0.01 | PASS | Python |
| NEW-13 | Experiment fee compliance (night: fd=0, ctrl=25; day: all=15) | 0 | 0 | PASS | Python |
| NEW-14 | Night orders at non-night-enabled stores (cancelled) | 0 | 0 | PASS | Python |
| NEW-15 | Duplicate groups with conflicting normalized business attributes | 0 | 0 | PASS | Python + DuckDB SQL |
| NEW-16 | Customers assigned with zero delivered orders (ITT note) | 1,666 | Informational | INFO | Python |

### 10.3 SQL Execution Disclosure

- **DuckDB Execution (`COMPLETED`):** `execute_sql_duckdb.py` executed **32 SQL queries across all 10 validation suites** using **DuckDB v2.0.1** directly on the raw and cleaned CSVs. All Python and DuckDB SQL outputs match exactly (`audit_evidence/sql_execution_report.md` and `sql_execution_results.json`).
- **MySQL 8.0 Execution (`NOT EXECUTED`):** No MySQL 8.0 server is installed in this execution environment. Ten standalone **MySQL 8.0-compatible** SQL files (`sql/01_data_profiling.sql` through `sql/10_final_validation.sql`) are supplied for downstream verification once tables are imported into MySQL 8.0.

---

## 11. Assumptions and Limitations

Every analytical assumption and source-system inference is documented below (`audit_evidence/assumption_register.csv`).

#### ASM-01 — Timezone convention

**Assumption:** legacy_pos timestamps (ending in 'Z') are UTC; app timestamps (naive strings) are already IST (+05:30).

**Why this assumption was required:** README.md notes UTC and IST are mixed by source_system but does not explicitly state which system uses which timezone.

**Supporting evidence:** 1) 100% deterministic marker split (102,224/102,224 legacy_pos end in Z; 0/238,025 app end in Z). 2) 1,547/1,547 cross-system duplicate pairs differ by exactly +330 minutes. 3) 24-hour demand profile Pearson correlation jumps from r=-0.0423 (raw UTC) to r=+0.9995 (converted IST). 4) Zero pre-launch night orders in IST, zero delivered/cancelled orders in 04:00-05:59 IST, and 100.0% of NIGHT15 promo usage occurs during 00:00-03:59 IST post-launch.

**Alternative interpretation:** Source-system documentation could theoretically override the marker pattern in future feeds (e.g., if app switches to UTC without adding Z).

**Potential impact:** If reversed or ignored on the constant post-launch cohort (173,726 orders), night share shifts from 16.89% to 13.74% (8,769 true night -> day; 3,302 true day -> night).

**Resolution status:** Strongly supported by 4 independent proofs; confirm contract with source-system owner for production

#### ASM-02 — NULL promo_code meaning

**Assumption:** NULL promo_code represents orders where no promotion was applied (rather than missing/unlogged promo tracking).

**Why this assumption was required:** Source CSV documentation does not formally define whether empty promo_code means 'no promo' or 'unknown promo'.

**Supporting evidence:** 100% of 280,899 NULL promo_code rows have discount = ₹0.00; 100% of 59,350 populated promo_code rows (SAVE15=53,726, NIGHT15=5,624) have discount > ₹0.00. All 10,128 refund rows also have NULL promo_code and discount = ₹0.00.

**Alternative interpretation:** A promo could theoretically be unlogged if discount were also suppressed, or legacy POS might drop promo codes on certain flows (not observed in v1.1).

**Potential impact:** If any NULL rows actually carried unrecorded promos, net revenue (22% of GMV - discount) would be overstated. Not observed in v1.1.

**Resolution status:** Strongly supported by discount cross-check; confirm permanent contract with business owner

#### ASM-03 — Duplicate source precedence

**Assumption:** When an order_id appears in both app and legacy_pos (1,547 pairs), retain the app record.

**Why this assumption was required:** Deterministic deduplication requires a tie-breaker rule when two systems emit copies of the same order.

**Supporting evidence:** After normalizing city and timezone, 0 of 3,702 duplicate groups have any conflicting business attribute across all 13 compared fields (772 cross-system pairs differ in raw city spelling, resolved before comparison). App records are already in IST.

**Alternative interpretation:** Retaining legacy_pos instead of app produces identical analytical business values on v1.1, differing only in source_system/created_at_raw metadata.

**Potential impact:** Zero financial or analytical impact on v1.1; future ingestion with conflicting attributes MUST fail for manual triage.

**Resolution status:** Resolved for v1.1 (zero conflicts); policy required for future feeds

#### ASM-04 — Refund attribution rule

**Assumption:** Refunds are attributed to the original delivered order's timestamp, city, and night/day band (not the 6-hour-later refund event timestamp).

**Why this assumption was required:** Analytical definition choice: event-time accounting vs cohort/order-time attribution for unit economics and night-owl evaluation.

**Supporting evidence:** All 10,005 refunds link 1:1 to a delivered original with an exact 6.0-hour lag; 33 pre-launch order refunds land post-launch and 36 post-launch order refunds land past the 16-week cutoff (2026-11-23). Attributed to original order keeps refund-rate numerator and denominator aligned.

**Alternative interpretation:** Cash/accounting ledgers that report period cash outflows would book refunds on the refund settlement date (event time).

**Potential impact:** Using refund-event time shifts post-launch night refund-GMV rate from 2.72% to 3.63% (+0.91 pp distortion) and day rate from 1.81% to 1.66%.

**Resolution status:** Analytical definition established (order-cohort attribution); note cash-ledger alternative

#### ASM-05 — Test-order exclusion rule

**Assumption:** Rows with is_test=True are internal QA traffic and excluded from analytical fact tables (preserved in excluded_test_orders.csv).

**Why this assumption was required:** Analytical scope decision to measure genuine customer transactions only.

**Supporting evidence:** All 900 unique test orders have customer_id='C_TEST_QA' (missing from customers.csv and experiment_assignment.csv), order_id prefix 'T', and GMV = ₹1.00. Additionally, 171 raw (168 deduped) test rows carry promo discounts up to ₹75.00 on a ₹1.00 GMV (discount > gmv).

**Alternative interpretation:** Operational load/infra telemetry might include QA orders to measure system throughput.

**Potential impact:** Retaining test orders adds 870 fake delivered orders (₹870 GMV), distorts AOV/discount metrics, and introduces 900 customer FK orphans.

**Resolution status:** Resolved (confirmed QA synthetic records)

#### ASM-06 — Experiment assignment timestamp

**Assumption:** All 42,000 customers were randomized on 2026-09-28 (launch date) prior to any post-launch or night orders; pre-launch orders (143,255) are baseline history.

**Why this assumption was required:** experiment_assignment.csv stores date-only assigned_at = '2026-09-28' with no time-of-day component.

**Supporting evidence:** 0 customers signed up after 2026-09-28 (max signup 2026-08-03), 0 post-launch delivered orders occur before 2026-09-28 00:00 IST, SRM test p=0.3389, and delivery-fee compliance is 100.0% (night: control=₹25, free_delivery=₹0; day: all=₹15).

**Alternative interpretation:** If assignment occurred mid-day on 2026-09-28 rather than 00:00:00 IST, some 2026-09-28 early-morning orders could precede assignment (contradicted by 100% night fee compliance on 2026-09-28).

**Potential impact:** No contamination observed in v1.1; future staggered rollouts require timestamp-precision assigned_at.

**Resolution status:** Resolved for v1.1 via 100% delivery-fee compliance check

#### ASM-07 — Zero-order assigned customers in ITT

**Assumption:** All 42,000 customers in dim_experiment_assignment (including 1,666 with zero delivered orders) remain in the experiment denominator.

**Why this assumption was required:** Standard Intent-to-Treat (ITT) methodology prevents survivorship/selection bias.

**Supporting evidence:** 68 of those 1,666 customers placed cancelled orders; 1,598 placed no orders at all. Excluding them would bias orders-per-user upward.

**Alternative interpretation:** Per-protocol or active-buyer metrics may condition on customers with >=1 order, explicitly labeled.

**Potential impact:** Using active buyers (40,334) instead of all assigned users (42,000) inflates orders-per-user denominators by ~4.1%.

**Resolution status:** Resolved (ITT definition adopted for M2 handoff)


---

## 12. Production Data Quality Recommendations

1. **Enforce explicit timezone offsets at ingestion:** Require ISO-8601 offsets (`+05:30` or `Z`) on all source feeds; reject naive timestamps unless covered by a versioned source contract.
2. **Idempotent `order_id` ingestion + conflict quarantine:** Enforce primary-key uniqueness/upsert logic in staging; auto-quarantine any repeated ID with conflicting business attributes.
3. **Governed city reference table:** Replace free-text city ingestion with foreign-key validation against a canonical city master table (eliminating trailing whitespace and aliases).
4. **Commercial rule enforcement:** Enforce `status`-to-`gmv` sign rules, `delivered_minutes` nullability, and **`discount ≤ gmv`** on non-test transactions at ETL gates.
5. **Refund lifecycle guardrails:** Alert on orphan refunds, multiple refunds per original order, `|refund_gmv| > orig_gmv`, negative refund lag, or entity mismatches.
6. **Segregated QA/test environments:** Route `is_test` / `C_TEST_QA` traffic to a dedicated sandbox/test schema so QA artifacts never enter production tables.
7. **Experiment instrumentation:** Emit timestamp-precision `assigned_at` (with timezone) and run automated daily SRM + delivery-fee compliance checks.
8. **Automated audit metadata:** Capture run timestamps, script hashes, SHA-256 input checksums, row counts, and pass/fail summaries on every pipeline execution (`run_summary.json`).

---

## 13. Reproducibility and Technical Documentation

### 13.1 Execution Metadata (Verified Current Run)

- **Pipeline start / end (cleaning):** `2026-12-22T16:46:13.223876+00:00` → `2026-12-22T16:46:22.490388+00:00`
- **Full end-to-end suite (`run_all.py`):** Completed in **`75.64s`** (`audit_evidence/execution_log.txt`)
- **Python / Engine Versions:** Python `3.12.16`, DuckDB `v2.0.1`
- **Reproduce command:**

```bash
pip install pandas numpy matplotlib seaborn duckdb
cd Zippto_M1_Final/python
python3 run_all.py
```

### 13.2 Source File Integrity (SHA-256 Checksums)

| File | Size (bytes) | SHA-256 |
| --- | ---: | --- |
| `orders.csv` | 36,922,116 | `edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a` |
| `customers.csv` | 1,172,579 | `27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a` |
| `stores.csv` | 628 | `1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc` |
| `riders.csv` | 4,094 | `08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9` |
| `experiment_assignment.csv` | 1,260,629 | `93f293de82d980d78f0d2a9793a25604db3c3939819ba5575467c3433e50a721` |

---

## 14. Conclusion

The Zippto Night Owl v1.1 dataset has been **independently audited, revalidated, and reconciled** using modular Python and DuckDB SQL pipelines. Every number reported in the prior M1 draft (**103/103 metrics**) is verified with **zero mismatches**, all **30 pass/fail checks pass** (plus 2 informational findings isolating `171` QA `discount > gmv` rows and `1,666` zero-order ITT customers), and the final raw-to-clean reconciliation is exact (**`diff = 0`**).

The cleaned analytical layer — **`316,981` delivered orders** (`fact_orders`), **`10,005` refund transactions** (`fact_refunds`), **`8,661` cancelled orders** (`cancelled_orders`), and `4` clean dimension tables — is **verified and ready for Milestone M2** unit-economics and experiment readout, carrying forward formal sign-off on the timezone (`ASM-01`) and `promo_code` (`ASM-02`) contracts for production ingestion.

---

## 15. Technical Appendix

### 15.1 Complete Metric Verification Register (103/103 VERIFIED, 0 MISMATCH)

> *Note:* "SQL Result" reflects actual **DuckDB v2.0.1** execution (MySQL 8.0 server was unavailable in this environment).

| Metric | Reported Value | Independently Calculated Value | Python Result | SQL Result | Status | Notes |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| orders.csv raw rows | 340,249 | 340,249 | 340,249 | 340,249 | VERIFIED | nan |
| orders.csv columns | 15 | 15 | 15 | nan | VERIFIED | nan |
| orders.csv distinct order_id | 336,547 | 336,547 | 336,547 | 336,547 | VERIFIED | nan |
| orders.csv duplicate key excess | 3,702 | 3,702 | 3,702 | 3,702 | VERIFIED | nan |
| orders.csv total null cells | 299,820 | 299,820 | 299,820 | 299,820 | VERIFIED | 280,899 promo_code + 18,921 delivered_minutes |
| customers.csv raw rows / distinct PK | 42,000 | 42,000 | 42,000 | 42,000 | VERIFIED | nan |
| stores.csv raw rows / distinct PK | 28 | 28 | 28 | 28 | VERIFIED | nan |
| stores night_enabled=True | 16 | 16 | 16 | 16 | VERIFIED | nan |
| stores night_enabled=False | 12 | 12 | 12 | 12 | VERIFIED | nan |
| riders.csv raw rows / distinct PK | 240 | 240 | 240 | 240 | VERIFIED | nan |
| experiment_assignment.csv raw rows | 42,000 | 42,000 | 42,000 | 42,000 | VERIFIED | nan |
| experiment free_delivery count | 21,098 | 21,098 | 21,098 | 21,098 | VERIFIED | nan |
| experiment control count | 20,902 | 20,902 | 20,902 | 20,902 | VERIFIED | nan |
| Raw DELIVERED rows | 321,328 | 321,328 | 321,328 | 321,328 | VERIFIED | nan |
| Raw REFUNDED rows | 10,128 | 10,128 | 10,128 | 10,128 | VERIFIED | nan |
| Raw CANCELLED rows | 8,793 | 8,793 | 8,793 | 8,793 | VERIFIED | nan |
| Raw app rows (naive timestamp) | 238,025 | 238,025 | 238,025 | 238,025 | VERIFIED | nan |
| Raw legacy_pos rows (trailing Z) | 102,224 | 102,224 | 102,224 | 102,224 | VERIFIED | nan |
| IST timestamp min | 2026-08-03 06:00:31 | 2026-08-03 06:00:31 | 2026-08-03 06:00:31 | 2026-08-03 06:00:31 | VERIFIED | nan |
| IST timestamp max | 2026-11-23 05:03:47 | 2026-11-23 05:03:47 | 2026-11-23 05:03:47 | 2026-11-23 05:03:47 | VERIFIED | nan |
| Repeated order_id groups (all size 2) | 3,702 | 3,702 | 3,702 | 3,702 | VERIFIED | 7,404 raw rows in repeated groups |
| Exact duplicate excess rows | 1,133 | 1,133 | 1,133 | 1,133 | VERIFIED | nan |
| Cross-system excess rows | 1,547 | 1,547 | 1,547 | 1,547 | VERIFIED | 772 of 1,547 also differ in raw city spelling |
| Same-system city variant excess rows | 1,022 | 1,022 | 1,022 | 1,022 | VERIFIED | nan |
| Duplicate excess - DELIVERED | 3,477 | 3,477 | 3,477 | 3,477 | VERIFIED | nan |
| Duplicate excess - REFUNDED | 123 | 123 | 123 | 123 | VERIFIED | nan |
| Duplicate excess - CANCELLED | 102 | 102 | 102 | 102 | VERIFIED | nan |
| Cross-system dup - DELIVERED | 1,459 | 1,459 | 1,459 | 1,459 | VERIFIED | nan |
| Cross-system dup - REFUNDED | 50 | 50 | 50 | 50 | VERIFIED | nan |
| Cross-system dup - CANCELLED | 38 | 38 | 38 | 38 | VERIFIED | nan |
| Exact dup - DELIVERED | 1,053 | 1,053 | 1,053 | 1,053 | VERIFIED | nan |
| Exact dup - REFUNDED | 42 | 42 | 42 | 42 | VERIFIED | nan |
| Exact dup - CANCELLED | 38 | 38 | 38 | 38 | VERIFIED | nan |
| City-variant dup - DELIVERED | 965 | 965 | 965 | 965 | VERIFIED | nan |
| City-variant dup - REFUNDED | 31 | 31 | 31 | 31 | VERIFIED | nan |
| City-variant dup - CANCELLED | 26 | 26 | 26 | 26 | VERIFIED | nan |
| Conflicting duplicate groups | 0 | 0 | 0 | 0 | VERIFIED | nan |
| Cross-system raw wall-clock diff (min) | 330 | 330 | 330 | 330 | VERIFIED | nan |
| Raw unique city labels | 13 | 13 | 13 | 13 | VERIFIED | nan |
| City rows requiring transformation | 102,359 | 102,359 | 102,359 | 102,359 | VERIFIED | nan |
| City rows requiring transformation (%) | 30.08% | 30.08% | 30.08% | 30.08% | VERIFIED | nan |
| Raw city count: 'BLR' | 11,501 | 11,501 | 11,501 | 11,501 | VERIFIED | nan |
| Raw city count: 'Bangalore' | 11,578 | 11,578 | 11,578 | 11,578 | VERIFIED | nan |
| Raw city count: 'Bengaluru' | 80,300 | 80,300 | 80,300 | 80,300 | VERIFIED | nan |
| Raw city count: 'bengaluru ' | 11,624 | 11,624 | 11,624 | 11,624 | VERIFIED | nan |
| Raw city count: 'Gurgaon' | 9,228 | 9,228 | 9,228 | 9,228 | VERIFIED | nan |
| Raw city count: 'Gurugram' | 42,640 | 42,640 | 42,640 | 42,640 | VERIFIED | nan |
| Raw city count: 'gurugram' | 9,088 | 9,088 | 9,088 | 9,088 | VERIFIED | nan |
| Raw city count: 'Hyd' | 9,035 | 9,035 | 9,035 | 9,035 | VERIFIED | nan |
| Raw city count: 'Hyderabad' | 42,111 | 42,111 | 42,111 | 42,111 | VERIFIED | nan |
| Raw city count: 'hyderabad ' | 9,041 | 9,041 | 9,041 | 9,041 | VERIFIED | nan |
| Raw city count: 'Bombay' | 15,687 | 15,687 | 15,687 | 15,687 | VERIFIED | nan |
| Raw city count: 'Mumbai' | 72,839 | 72,839 | 72,839 | 72,839 | VERIFIED | nan |
| Raw city count: 'mumbai' | 15,577 | 15,577 | 15,577 | 15,577 | VERIFIED | nan |
| Boundary UTC 23:59 count | 2 | 2 | 2 | 2 | VERIFIED | nan |
| Boundary UTC 00:00 count | 1 | 1 | 1 | 1 | VERIFIED | nan |
| Boundary UTC 18:29 count | 65 | 65 | 65 | 65 | VERIFIED | nan |
| Boundary UTC 18:30 count | 70 | 70 | 70 | 70 | VERIFIED | nan |
| Post-launch delivered cohort | 173,726 | 173,726 | 173,726 | 173,726 | VERIFIED | nan |
| Post-launch night orders (IST) | 29,343 | 29,343 | 29,343 | 29,343 | VERIFIED | nan |
| Post-launch night share (IST %) | 16.89% | 16.89% | 16.89% | 16.89% | VERIFIED | nan |
| Wrong UTC-as-IST night orders | 23,876 | 23,876 | 23,876 | 23,876 | VERIFIED | nan |
| Wrong UTC-as-IST night share (%) | 13.74% | 13.74% | 13.74% | 13.74% | VERIFIED | nan |
| True night labelled day (misclass.) | 8,769 | 8,769 | 8,769 | 8,769 | VERIFIED | nan |
| True day labelled night (misclass.) | 3,302 | 3,302 | 3,302 | 3,302 | VERIFIED | nan |
| Refund events after 2026-11-23 cutoff | 36 | 36 | 36 | 36 | VERIFIED | nan |
| Clean refund rows (fact_refunds) | 10,005 | 10,005 | 10,005 | 10,005 | VERIFIED | nan |
| Total refunded GMV (abs INR) | 3,374,553.45 | 3,374,553.45 | 3,374,553.45 | 3,374,553.45 | VERIFIED | nan |
| Refund orphans (no delivered orig) | 0 | 0 | 0 | 0 | VERIFIED | nan |
| Duplicate original_order_id in refunds | 0 | 0 | 0 | 0 | VERIFIED | nan |
| Full refunds (100% of orig GMV) | 66 | 66 | 66 | 66 | VERIFIED | nan |
| Refund lag (hours) | 6 | 6 | 6 | 6 | VERIFIED | nan |
| Raw test rows (is_test=True) | 917 | 917 | 917 | 917 | VERIFIED | nan |
| Raw test DELIVERED rows | 886 | 886 | 886 | 886 | VERIFIED | nan |
| Raw test CANCELLED rows | 31 | 31 | 31 | 31 | VERIFIED | nan |
| Unique test orders (deduped) | 900 | 900 | 900 | 900 | VERIFIED | nan |
| Unique test DELIVERED | 870 | 870 | 870 | 870 | VERIFIED | nan |
| Unique test CANCELLED | 30 | 30 | 30 | 30 | VERIFIED | nan |
| Duplicate test excess rows | 17 | 17 | 17 | 17 | VERIFIED | 16 delivered + 1 cancelled |
| delivered_minutes NULL rows | 18,921 | 18,921 | 18,921 | 18,921 | VERIFIED | nan |
| promo_code NULL rows | 280,899 | 280,899 | 280,899 | 280,899 | VERIFIED | nan |
| promo_code NULL % | 82.56% | 82.56% | 82.56% | 82.56% | VERIFIED | nan |
| promo_code fill rate % | 17.44% | 17.44% | 17.44% | 17.44% | VERIFIED | nan |
| promo_code SAVE15 rows | 53,726 | 53,726 | 53,726 | 53,726 | VERIFIED | nan |
| promo_code NIGHT15 rows | 5,624 | 5,624 | 5,624 | 5,624 | VERIFIED | nan |
| After deduplication rows | 336,547 | 336,547 | 336,547 | 336,547 | VERIFIED | nan |
| Non-test deduplicated rows | 335,647 | 335,647 | 335,647 | 335,647 | VERIFIED | nan |
| fact_orders delivered rows | 316,981 | 316,981 | 316,981 | 316,981 | VERIFIED | nan |
| cancelled_orders rows | 8,661 | 8,661 | 8,661 | 8,661 | VERIFIED | nan |
| Reconciliation difference | 0 | 0 | 0 | 0 | VERIFIED | nan |
| Non-test delivered dup excess rows | 3,461 | 3,461 | 3,461 | 3,461 | VERIFIED | nan |
| Duplicate delivered GMV inflation (INR) | 1,967,844.26 | 1,967,844.26 | 1,967,844.26 | 1,967,844.26 | VERIFIED | nan |
| Cleaned delivered GMV all-period (INR) | 179,631,206.20 | 179,631,206.20 | 179,631,206.20 | 179,631,206.20 | VERIFIED | nan |
| Duplicate GMV inflation % of clean GMV | 1.10% | 1.10% | 1.10% | 1.10% | VERIFIED | nan |
| Net GMV all-period (INR) | 176,256,652.75 | 176,256,652.75 | 176,256,652.75 | 176,256,652.75 | VERIFIED | nan |
| Post-launch night refund-GMV rate (orig time) | 2.72% | 2.72% | 2.72% | 2.72% | VERIFIED | nan |
| Post-launch night refund-GMV rate (event time) | 3.63% | 3.63% | 3.63% | 3.63% | VERIFIED | nan |
| Post-launch day refund-GMV rate (orig time) | 1.81% | 1.81% | 1.81% | 1.81% | VERIFIED | nan |
| Post-launch day refund-GMV rate (event time) | 1.66% | 1.66% | 1.66% | 1.66% | VERIFIED | nan |
| Unique test delivered GMV (INR) | 870 | 870 | 870 | 870 | VERIFIED | nan |
| Scorecard raw uniqueness (%) | 98.91% | 98.91% | 98.91% | 98.91% | VERIFIED | nan |
| Scorecard raw city consistency (%) | 69.92% | 69.92% | 69.92% | 69.92% | VERIFIED | nan |
| Scorecard raw time consistency (%) | 69.96% | 69.96% | 69.96% | 69.96% | VERIFIED | nan |
