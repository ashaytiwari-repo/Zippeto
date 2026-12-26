<div class="cover">

# Zippto Night Owl: M4 Experiment Readout
## Does free night delivery earn back its subsidy, and does the effect last?

**Randomised controlled experiment · intention-to-treat analysis · 42,000 customers · 8 weeks from 28 September 2026**

Prepared for: CFO, Growth and Product leadership · Builds on M1 (data quality), M2 (unit economics), M3 (business questions)

</div>

## 2. Executive summary

> **The central question.** *Does free night delivery create enough incremental demand and contribution to justify the fee subsidy, and does the effect persist?*
> **Answer: No on both counts.** Free delivery raised night orders per customer by **14.9%** over eight weeks, but the extra orders earned only **Rs 75,917** against **Rs 393,850** of fees waived. Contribution per customer fell **Rs 12.48** (31.0%). The order uplift was **front-loaded and had faded to zero by week 8**; the contribution gap did not close. **Recommendation: stop the blanket subsidy (restore the Rs 25 night fee) and test a smaller, targeted incentive before reinstating any discount.**

| Primary and key outcomes (night, ITT) | Treatment | Control | Effect (95% CI) | p-value | Verdict |
|---|---|---|---|---|---|
| Night conversion rate | 21.53% | 21.18% | +0.35 pp (-0.43 to +1.14) | 0.377 | Not significant |
| Night orders per assigned customer | 0.7467 | 0.6501 | +0.0966 (+0.0670 to +0.1262); +14.9% | < 0.0001 | Significant, but fades |
| Night GMV per assigned customer | Rs 355.09 | Rs 308.51 | Rs 46.57 (+32.10 to +61.16); +15.1% | < 0.0001 | Significant |
| Night AOV (buyers only) | Rs 475.54 | Rs 474.54 | Rs 0.99 (-4.33 to +6.25) | 0.688 | No change |
| **Variable contribution per assigned customer** | **Rs 27.82** | **Rs 40.30** | **-Rs 12.48** (-14.16 to -10.80); -31.0% | < 0.0001 | **Significant loss** |

**Five things to remember**

1. **Conversion did not move** (21.53% vs 21.18%, p = 0.38): free delivery did not bring materially more customers into night ordering within 8 weeks. It made customers who would have ordered anyway order more often, early on.
2. **The response is a novelty effect.** The weekly order gap fell from +0.029 per customer in week 1 to +0.0000 in week 8 (interaction test p < 0.0001); the gap in cumulative adoption closed to 0.35 points by week 8 (not significant).
3. **The subsidy cost does not fade.** Contribution per customer was lower in every one of the 8 weeks, and the weekly gap widened from -Rs 0.77 to -Rs 2.17.
4. **The economics cannot work at this fee.** Each extra order added Rs 37.26 of contribution but the offer gave up Rs 25.00 on every baseline order; recovering that would take a **67% lift in order frequency**, versus 14.9% observed overall and about zero at the end. No segment or city got close.
5. **The experiment is sound.** Sample ratio, assignment, fee policy and baseline balance all pass; every number here was checked in Python and MySQL 8.0 (246 values, 0 mismatches).

## 3. Business context and experiment objective

Night Owl delivers between 00:00 and 03:59 IST in Bengaluru, Gurugram, Hyderabad and Mumbai. Per M2, night orders earn Rs 61.99 (control terms) before fixed store cost, and the night operation as a whole loses money because stores are thin. Growth hoped that free night delivery would build a night habit and lift volume enough to spread the store cost; Finance feared it would only give away fee revenue. The randomised experiment settles the *customer-level* part of that argument. **Objective:** decide whether the Rs 25 night fee should be waived, reduced, targeted or kept. M3 reported the headline result (orders up 14.9%, contribution per customer down 31.0%); M4 tests whether that result is statistically robust, whether it lasts, where it differs, and what it implies for the decision.

## 4. Experiment design and hypotheses

![Experiment design](../charts/01_experiment_design.png)

- **Unit and assignment:** customer-level random assignment on 2026-09-28; one assignment per customer; analysis follows intention to treat (customers stay in their assigned group whether or not they ordered).
- **Treatment:** night delivery fee Rs 0. **Control:** Rs 25. **Both groups:** Rs 15 day fee.
- **Exposure:** 8 complete weeks (28 Sep to 22 Nov 2026), identical start date for everyone.

| Outcome | Null hypothesis (H0) | Alternative (H1, two-sided) | Family |
|---|---|---|---|
| Conversion | share of customers with at least one night order is equal | differs | **Primary** |
| Ordering frequency | mean night orders per assigned customer is equal | differs | **Primary** |
| Variable contribution per customer | mean night contribution per assigned customer is equal | differs | **Primary** |
| GMV per customer, AOV, repeat, refunds, spillover | no difference | differs | Secondary / exploratory |

Significance level 0.05, two-sided. The three primary outcomes are tested as one family with a Holm correction; all others are labelled secondary and are not corrected. The experiment was not pre-registered with one-sided tests, so none are used.

## 5. Dataset and analysis population

| Item | Count |
|---|---|
| Rows in assignment table | 42000 |
| Duplicate / multiple assignment rows | 0 |
| Unique assigned customers (eligible = valid experiment population) | 42000 |
| Unmatched customers (assigned but not in customers table) | 0 |
| Delivered orders in cleaned fact table (all 16 weeks, test excluded) | 316981 |
|   of which pre-assignment (3 Aug - 27 Sep), used for baseline only | 143255 |
|   of which post-assignment day orders | 144383 |
|   of which post-assignment night orders (analysis orders) | 29343 |
| Test orders removed in M1 (excluded) | 900 |
| Cancelled and refund rows kept outside the delivered table (M1) | 8661 cancelled, 10005 refunds |
| Final analysis population (ITT customers) | 42000 |
|   treatment (free_delivery) | 21098 |
|   control | 20902 |

The valid experiment population is all 42,000 customers in the assignment table: every one is in the customers table, none is unassigned, none duplicated. Orders are analysed at customer level; an order is **eligible** if it is a delivered, non-test order placed from 28 Sep 2026 between 00:00 and 03:59 IST (`created_at_ist`). Pre-assignment orders (3 Aug to 27 Sep) are used only for baseline variables. Order rows are never treated as independent observations.

## 6. Data validation and cleaning

M1 cleaning is applied as is (duplicates removed, UTC converted to IST, refunds separated, test orders excluded); the experiment was then validated separately:

| Check | Expected | Observed | Status |
|---|---|---|---|
| Assignment rows = unique customers (one row per customer) | 42000 = 42000 | 42000 / 42000 | PASS |
| Only two group labels: control, free_delivery | {'control','free_delivery'} | {'control', 'free_delivery'} | PASS |
| No missing values in assignment table | 0 | 0 | PASS |
| Single assignment date (stable cohort, common exposure start) | 2026-09-28 | [datetime.date(2026, 9, 28)] | PASS |
| Assigned customers = customers dimension (every customer eligible and assigned) | 42000 = 42000 | 42000 / 42000 | PASS |
| Every delivered order belongs to an assigned customer | 0 | 0 | PASS |
| Every refund belongs to an assigned customer and links to a delivered order | 0 | 0 | PASS |
| Test orders excluded from analysis file | 0 | 0 | PASS |
| Test customer is not an assigned customer | C_TEST_QA not in assignment | False | PASS |
| Delivered order IDs unique | 0 | 0 | PASS |
| City of every order equals the customer city | 0 | 0 | PASS |
| No night order before the assignment date | 0 | 0 | PASS |
| Observation window = 56 whole days (8 complete weeks) | 2026-09-28 .. 2026-11-22 | 2026-08-03 .. 2026-11-22 (post: 2026-09-28..2026-11-22) | PASS |
| Treatment night orders all have fee Rs0 | 100% Rs0 | 100.00% Rs0 | PASS |
| Control night orders all have fee Rs25 | 100% Rs25 | 100.00% Rs25 | PASS |
| Day orders pay Rs15 in both groups | 100% Rs15 | 100.00% | PASS |
| Refunds attach to exactly one delivered order each (no GMV duplication) | 10005 refunds | 10005 orders refunded | PASS |
| Weeks since assignment are 1..8 | 1..8 | 1..8 | PASS |
| Customer-level frame keeps all assigned customers incl. zero-order | 42000 | 42000 (zero-night-order: 33032) | PASS |
| Customer-level orders reconcile to order file | 29343 | 29343 | PASS |
| Customer-level GMV reconciles to order file | 13940154.26 | 13940154.26 | PASS |
| Customer-level contribution reconciles to order file | 1429286.57 | 1429286.57 | PASS |
| Weekly panel = 42,000 customers x 8 weeks | 336000 | 336000 | PASS |
| Weekly totals reconcile to overall night orders/GMV/contribution | 29343 / 13940154.26 / 1429286.57 | 29343 / 13940154.26 / 1429286.57 | PASS |

**24 of 24 checks passed.** Not available: customer-level covariates beyond signup date, city and order history (no device, acquisition channel or demographics), and any historical night behaviour (night delivery did not exist before launch). These limit the balance audit (section 7.3).

## 7. Randomisation audit

### 7.1 Sample ratio mismatch (SRM)
![SRM](../charts/03_srm.png)
**What SRM means.** If assignment really was 50:50, group sizes should differ only by chance. A significant mismatch (a very small p-value, typically below 0.001) would mean assignment or logging was broken, and then no comparison could be trusted. **Result:** treatment 21,098 (50.23%), control 20,902 (49.77%); expected 21,000 each. Chi-square = 0.915, 1 degree of freedom, **p = 0.339**. The 196-customer gap is within chance: **SRM check passed.**

### 7.2 Assignment integrity

| Validation check | Expected | Observed | Status | Interpretation |
|---|---|---|---|---|
| Assignment rows = unique customers (one row per customer) | 42000 = 42000 | 42000 / 42000 | PASS | No customer has multiple assignment rows, so none can appear in both groups. |
| Only two group labels: control, free_delivery | {'control','free_delivery'} | {'control', 'free_delivery'} | PASS | Labels confirmed from the data. |
| No missing values in assignment table | 0 | 0 | PASS |  |
| Single assignment date (stable cohort, common exposure start) | 2026-09-28 | [datetime.date(2026, 9, 28)] | PASS | All 8 exposure weeks are therefore weeks since assignment. |
| Assigned customers = customers dimension (every customer eligible and assigned) | 42000 = 42000 | 42000 / 42000 | PASS | No unassigned customer, no assignment to an unknown customer. |
| Every delivered order belongs to an assigned customer | 0 | 0 | PASS | No unmatched orders. |
| Test orders excluded from analysis file | 0 | 0 | PASS | 900 test orders (customer C_TEST_QA) were removed in M1. |
| Test customer is not an assigned customer | C_TEST_QA not in assignment | False | PASS |  |
| Treatment night orders all have fee Rs0 | 100% Rs0 | 100.00% Rs0 | PASS | Fee policy followed: no leakage of fees to treatment. |
| Control night orders all have fee Rs25 | 100% Rs25 | 100.00% Rs25 | PASS | Fee policy followed: no free delivery in control. |
| Day orders pay Rs15 in both groups | 100% Rs15 | 100.00% | PASS | Treatment affects the night fee only. |

### 7.3 Baseline balance
![Love plot](../charts/04_love_plot.png)

| Pre-assignment variable | Treat mean | Treat SD | Treat median | Control mean | Control SD | Control median | SMD | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Tenure at assignment (days) | 253.617 | 115.247 | 254.000 | 256.569 | 115.801 | 257.000 | -0.026 | 0.009 |
| Pre-launch delivered orders per customer | 3.408 | 3.025 | 3.000 | 3.414 | 3.069 | 3.000 | -0.002 | 0.826 |
| Pre-launch GMV per customer (Rs) | 1,961.779 | 1,815.376 | 1,513.015 | 1,972.911 | 1,849.818 | 1,515.700 | -0.006 | 0.534 |
| Pre-launch AOV, customers with >=1 order (Rs) | 575.664 | 179.820 | 555.500 | 578.492 | 179.069 | 556.215 | -0.016 | 0.134 |
| Share with >=1 pre-launch order | 0.868 | 0.338 | 1.000 | 0.858 | 0.349 | 1.000 | +0.031 | 0.002 |
| Pre-launch refunded-order rate (orders) | 0.031 |  |  | 0.030 |  |  | +0.003 | 0.517 |
| City: Bengaluru (share) | 0.344 | 0.475 |  | 0.341 | 0.474 |  | +0.007 | 0.492 |
| City: Gurugram (share) | 0.177 | 0.381 |  | 0.182 | 0.386 |  | -0.013 | 0.492 |
| City: Hyderabad (share) | 0.177 | 0.381 |  | 0.178 | 0.383 |  | -0.005 | 0.492 |
| City: Mumbai (share) | 0.303 | 0.459 |  | 0.299 | 0.458 |  | +0.008 | 0.492 |

Variables are measured before 28 Sep: tenure, orders, GMV and refunds in the 8 pre-launch weeks, and city (chi-square across cities: chi2 = 2.41, df = 3, p = 0.492). **The largest absolute standardised difference is 0.031**, far below the conventional 0.1 threshold; an omnibus test (logistic regression of assignment on all baseline variables, likelihood-ratio chi-square = 11.98, df = 7) gives p = 0.10. *Practical vs statistical balance:* SMDs measure size of imbalance independent of sample size and are the right yardstick; individual p-values are shown only for completeness (with 10 comparisons, about 0.5 would fall below 0.05 by chance; 2 did). **Not available:** historical night behaviour, device and acquisition channel; balance on those cannot be assessed, which is a limitation rather than evidence of imbalance. Pre-launch orders per customer are balanced (a placebo check also used in M3).

### 7.4 Conclusion
**Randomisation is valid.** Allocation is healthy (p = 0.34), assignment is unique and stable, fee policy was followed exactly (100% of treatment night orders at Rs 0, 100% of control at Rs 25, all day orders at Rs 15), and baseline balance is excellent. Remaining threats to internal validity: none detected in the data; external validity is limited to an 8-week window, four cities and the Rs 25 vs Rs 0 contrast.

## 8. Metric definitions

![Metric flow](../charts/02_metric_flow.png)

| Metric | Definition | Denominator |
|---|---|---|
| Conversion | customers with at least one eligible night order / assigned customers | all assigned customers |
| Ordering frequency | eligible night orders / assigned customers | all assigned customers |
| Repeat ordering | customers with 2+ (or 3+) night orders, or night orders in 2+ different weeks | all assigned customers (conditional version shown separately) |
| AOV | night GMV / delivered night orders | **buyers' orders only** |
| GMV per assigned customer | night GMV / assigned customers | all assigned customers |
| Net revenue | 0.22 x (GMV - discount) + delivery fee | per order |
| Variable contribution | net revenue - rider cost (Rs 58 hours 0-3) - Rs 7 packaging | per assigned customer / per order |
| Variable contribution margin | variable contribution / net revenue | ratio of sums |

**Conversion vs frequency vs repeat.** Conversion asks *whether* a customer ever orders at night; frequency asks *how much*, including those who never do; repeat ordering asks whether customers come back. A change in frequency can occur with no change in conversion (existing night customers ordering more), which is what the early data show. **AOV vs GMV per customer.** AOV is measured only on customers who bought and is therefore conditional on a post-treatment choice; GMV per assigned customer combines frequency and basket and is the clean ITT outcome. Contribution follows M2; **night fixed cost (Rs 2,300 per store per night) is excluded from the randomised comparison** and treated separately in section 13.

## 9. Overall treatment vs control results

![Effects summary](../charts/11_effects_forest.png)

| Outcome | Treatment | Control |
|---|---|---|
| Assigned customers | 21,098 | 20,902 |
| Night converters | 4,542 | 4,426 |
| Night orders | 15,754 | 13,589 |
| Night GMV | Rs 7,491,593 | Rs 6,448,561 |
| Net revenue | Rs 1,610,979 | Rs 1,725,603 |
| Delivery-fee revenue | Rs 0 | Rs 339,725 |
| Rider cost | Rs 913,732 | Rs 788,162 |
| Packaging cost | Rs 110,278 | Rs 95,123 |
| Variable contribution | Rs 586,969 | Rs 842,318 |

Group totals differ in size, so only the per-customer values in the summary table above are comparable.

## 10. Conversion analysis

![Conversion](../charts/05_conversion.png)

| Group | Assigned customers | Converted (>=1 night order) | Not converted | Conversion rate |
|---|---|---|---|---|
| Treatment | 21,098 | 4,542 | 16,556 | 21.53% |
| Control | 20,902 | 4,426 | 16,476 | 21.18% |

**Absolute difference +0.35 pp (95% CI -0.43 to +1.14); relative lift +1.7% (95% CI -2.0% to +5.5%); two-proportion z = 0.88, p = 0.377.** *Finding:* free delivery did **not** significantly increase the share of customers who ordered at night at all within 8 weeks. The interval rules out gains larger than about 1.1 points. *Business meaning:* the subsidy did not recruit a meaningful number of new night customers. Early in the experiment it did (week 1: +1.96 pp), but the gap closed (section 15).

## 11. Ordering frequency analysis

![Frequency](../charts/06_frequency.png)

| Group | Night orders | Orders per assigned customer | Median per customer | 2+ night orders (of assigned) | 3+ night orders (of assigned) | 2+ orders (of converters only) |
|---|---|---|---|---|---|---|
| Treatment | 15,754 | 0.7467 | 0 | 18.97% | 14.51% | 88.11% |
| Control | 13,589 | 0.6501 | 0 | 17.63% | 12.29% | 83.26% |

**Difference +0.0966 orders per customer (95% CI +0.0670 to +0.1262); lift +14.9%; Welch t = 6.39, p < 0.0001.** Treatment placed 2,165 more night orders in total despite having only 196 more customers; scaled to the treatment group's size, the extra volume is **2,038 orders** (0.0966 per customer; bootstrap 95% CI 0.067 to 0.125). Median frequency is 0 in both groups (about 78% never ordered at night), so averages are driven by a minority. **Repeat ordering:** the share with 2+ night orders is +1.34 pp higher in treatment (0.0004) and with 3+ orders +2.22 pp higher (p < 0.0001); customers with night orders in 2+ different weeks: 18.26% vs 16.91% (+1.35 pp, p = 0.0003). Conditional on ordering once, 88.1% vs 83.3% order again, but that comparison is selected (it conditions on a treated outcome) and is descriptive only. Free delivery therefore produced more repeat ordering *during* the offer; section 15 tests whether it lasted.

## 12. AOV and GMV analysis

![AOV and GMV](../charts/07_aov_gmv.png)
**AOV:** Rs 475.54 vs Rs 474.54, difference Rs 0.99 (customer-clustered bootstrap 95% CI -4.33 to +6.25, p = 0.69): **no change in basket size**. **GMV per assigned customer:** Rs 355.09 vs Rs 308.51, Rs 46.57 (+15.1%; bootstrap 95% CI 32.10 to 61.16; p < 0.0001). The extra GMV is almost exactly the extra orders at an unchanged basket. AOV is conditional on buying and cannot be read as a causal effect on all customers; GMV per assigned customer is the proper ITT outcome. Night GMV is also not profit: see next section.

## 13. Contribution and margin analysis

![Contribution](../charts/08_contribution.png)

| Item | Treatment | Control |
|---|---|---|
| Net revenue | Rs 1,610,979 | Rs 1,725,603 |
| Delivery-fee revenue | Rs 0 | Rs 339,725 |
| Rider cost | Rs 913,732 | Rs 788,162 |
| Packaging cost | Rs 110,278 | Rs 95,123 |
| Total variable cost | Rs 1,024,010 | Rs 883,285 |
| Variable contribution | Rs 586,969 | Rs 842,318 |
| Per assigned customer | Rs 27.82 | Rs 40.30 |
| Per delivered order | Rs 37.26 | Rs 61.99 |
| Variable contribution margin | 36.44% | 48.81% |

**Per assigned customer: Rs 27.82 (treatment) vs Rs 40.30 (control); difference -Rs 12.48 (Welch 95% CI -14.16 to -10.80; customer-level bootstrap -14.17 to -10.74); p < 0.0001; relative -31.0%.** Per delivered order the gap is -Rs 24.73, and the margin falls from 48.8% to 36.4% of net revenue. **Fee revenue sacrificed:** treatment collected Rs 0.00 while control collected Rs 16.25 per customer (-Rs 16.25); in total Rs 25 x 15,754 = Rs 393,850 was waived. **Incremental contribution from extra orders:** the extra 0.0966 orders per customer earn Rs 37.26 each before fee (treatment orders are not charged a fee), i.e. Rs 75,917 in total. Not every extra order is profitable once the subsidy on baseline orders is counted.

**Fixed night-store cost is kept out of the randomised comparison.** The Rs 2,300 per store per night is shared by both groups at the same stores and is not caused by either arm; subtracting the network total from each group would count it twice. Two clearly separate views follow. (a) *Network simulation* (assumption: every customer experiences one arm; fixed total Rs 2,060,800 unchanged): night contribution after fixed cost would be -Rs 368,266 if all customers had control terms versus -Rs 892,316 under free delivery for all, against -Rs 631,513 in the actual 50:50 mix. (b) *Allocation sensitivity* (assumption: fixed cost split across groups in proportion to night orders): control -Rs 5.36 vs treatment -Rs 24.62 per customer after allocated fixed cost; the extra orders raise the treatment group's share of the fixed cost, so this view does not rescue the treatment either. The fixed cost per night order would fall from Rs 75.47 to Rs 65.71 with all-treatment volume, but the contribution lost per customer is larger than that saving.
*Refund scenario (labelled assumption, not observed):* attributing refunds to the original order and deducting 22% of refunded GMV gives Rs 25.71 vs Rs 38.44 per customer (-Rs 12.73); night refunded-order rates are 4.68% vs 4.56% (difference +0.13 pp, p = 0.60), so refunds do not differ by arm and do not change the conclusion.

## 14. Statistical significance and confidence intervals

Tests: conversion by two-proportion z-test (Wald interval); frequency and contribution by Welch t-tests on customer-level values with zeros kept (checked by a customer-level bootstrap, 4,000 resamples, seed fixed); AOV, contribution per order, margin and refund rates by a customer-clustered bootstrap (customers are resampled, so repeat orders from one customer are not treated as independent); GMV per customer by Welch test and bootstrap. **Multiplicity:** conversion, frequency and contribution per customer are the primary family and are Holm-adjusted; all other outcomes are secondary. With Holm, the conclusions are unchanged (adjusted p: conversion 0.377, frequency < 0.0001, contribution < 0.0001).

| Outcome | Family | treatment | control | Effect | CI low | CI high | Relative | p | Conclusion (alpha 0.05) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Night conversion rate | primary | 21.5281 | 21.1750 | +0.3531 | -0.4307 | +1.1369 | +1.7% | 0.377 | Not significant |
| Night orders per assigned customer | primary | 0.7467 | 0.6501 | +0.0966 | +0.0670 | +0.1262 | +14.9% | < 0.0001 | Significant |
| Night variable contribution per assigned customer | primary | 27.8211 | 40.2984 | -12.4774 | -14.1554 | -10.7993 | -31.0% | < 0.0001 | Significant |
| Night GMV per assigned customer | secondary | 355.0855 | 308.5141 | +46.5714 | +32.1025 | +61.1596 | +15.1% | < 0.0001 | Significant |
| Night AOV (conditional on ordering) | secondary | 475.5359 | 474.5427 | +0.9932 | -4.3343 | +6.2457 | +0.2% | 0.688 | Not significant |
| Night variable contribution per delivered order | secondary | 37.2584 | 61.9853 | -24.7269 | -25.8825 | -23.5688 | -39.9% | < 0.0001 | Significant |
| Night variable contribution margin (% of net revenue) | secondary | 36.4355 | 48.8130 | -12.3774 | -12.9817 | -11.7721 |  | < 0.0001 | Significant |
| Customers with 2+ night orders (share of assigned) | secondary | 18.9686 | 17.6299 | +1.3387 | +0.5993 | +2.0782 | +7.6% | 0.0004 | Significant |
| Customers with 3+ night orders (share of assigned) | secondary | 14.5132 | 12.2907 | +2.2225 | +1.5714 | +2.8737 | +18.1% | < 0.0001 | Significant |
| Night delivery-fee revenue per assigned customer | mechanism | 0.0000 | 16.2532 | -16.2532 | -16.7474 | -15.7591 |  | < 0.0001 | Significant |
| Night contribution before delivery fee, per assigned customer | mechanism | 27.8211 | 24.0452 | +3.7758 | +2.4160 | +5.1357 | +15.7% | < 0.0001 | Significant |
| Night contribution per customer after refund scenario (22% margin lost on refunds) | sensitivity | 25.7081 | 38.4422 | -12.7341 | -14.3469 | -11.1213 |  | < 0.0001 | Significant |
| Day orders per assigned customer (spillover check) | secondary | 3.4539 | 3.4213 | +0.0326 | -0.0260 | +0.0912 | +1.0% | 0.275 | Not significant |
| Day variable contribution per assigned customer (spillover check) | secondary | 336.5496 | 331.5372 | +5.0124 | -1.0687 | +11.0934 |  | 0.106 | Not significant |
| Night refunded-order rate (refunded / delivered night orders) | secondary | 4.6845 | 4.5552 | +0.1294 | -0.3458 | +0.6100 |  | 0.602 | Not significant |
| All orders per assigned customer (night + day) | secondary | 4.2006 | 4.0714 | +0.1292 | +0.0635 | +0.1949 | +3.2% | 0.0001 | Significant |
| Total variable contribution per assigned customer (night + day) | secondary | 364.3706 | 371.8357 | -7.4650 | -13.7721 | -1.1580 | -2.0% | 0.020 | Significant |

**Statistically significant is not the same as economically meaningful.** The order and GMV lifts are statistically significant yet the profit effect is negative; the loss is also operationally meaningful because it recurs every week. The conversion difference is neither significant nor large.

## 15. Weekly novelty and persistence analysis

All 42,000 customers are in every week (same cohort; one common assignment date, so weeks since assignment equal calendar weeks; all 8 weeks are complete 7-day blocks, week 1 = 28 Sep to 4 Oct, week 8 = 16 to 22 Nov).

| week | start | end | Treat converters | Control converters | Treat conv. | Control conv. | Diff (pp) | Rel. lift | Treat orders | Control orders | Treat orders/cust | Control orders/cust |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2026-09-28 | 2026-10-04 | 1,809 | 1,382 | 8.57% | 6.61% | +1.96 | +29.7% | 2,287 | 1,659 | 0.1084 | 0.0794 |
| 2 | 2026-10-05 | 2026-10-11 | 1,718 | 1,410 | 8.14% | 6.75% | +1.40 | +20.7% | 2,117 | 1,649 | 0.1003 | 0.0789 |
| 3 | 2026-10-12 | 2026-10-18 | 1,618 | 1,481 | 7.67% | 7.09% | +0.58 | +8.2% | 2,012 | 1,779 | 0.0954 | 0.0851 |
| 4 | 2026-10-19 | 2026-10-25 | 1,579 | 1,410 | 7.48% | 6.75% | +0.74 | +10.9% | 1,908 | 1,652 | 0.0904 | 0.0790 |
| 5 | 2026-10-26 | 2026-11-01 | 1,543 | 1,418 | 7.31% | 6.78% | +0.53 | +7.8% | 1,863 | 1,675 | 0.0883 | 0.0801 |
| 6 | 2026-11-02 | 2026-11-08 | 1,591 | 1,440 | 7.54% | 6.89% | +0.65 | +9.5% | 1,934 | 1,703 | 0.0917 | 0.0815 |
| 7 | 2026-11-09 | 2026-11-15 | 1,517 | 1,415 | 7.19% | 6.77% | +0.42 | +6.2% | 1,856 | 1,711 | 0.0880 | 0.0819 |
| 8 | 2026-11-16 | 2026-11-22 | 1,461 | 1,498 | 6.92% | 7.17% | -0.24 | -3.4% | 1,777 | 1,761 | 0.0842 | 0.0843 |

| week | Treat GMV | Control GMV | Treat GMV/cust | Control GMV/cust | Treat contribution | Control contribution | Treat contr./cust | Control contr./cust |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | Rs 1,081,523 | Rs 768,927 | Rs 51.26 | Rs 36.79 | Rs 83,762 | Rs 99,031 | Rs 3.97 | Rs 4.74 |
| 2.0 | Rs 1,015,901 | Rs 794,632 | Rs 48.15 | Rs 38.02 | Rs 80,925 | Rs 104,768 | Rs 3.84 | Rs 5.01 |
| 3.0 | Rs 951,290 | Rs 845,117 | Rs 45.09 | Rs 40.43 | Rs 73,987 | Rs 109,994 | Rs 3.51 | Rs 5.26 |
| 4.0 | Rs 906,805 | Rs 779,881 | Rs 42.98 | Rs 37.31 | Rs 71,061 | Rs 101,732 | Rs 3.37 | Rs 4.87 |
| 5.0 | Rs 887,893 | Rs 794,945 | Rs 42.08 | Rs 38.03 | Rs 69,912 | Rs 103,759 | Rs 3.31 | Rs 4.96 |
| 6.0 | Rs 925,686 | Rs 812,094 | Rs 43.88 | Rs 38.85 | Rs 73,216 | Rs 106,541 | Rs 3.47 | Rs 5.10 |
| 7.0 | Rs 876,408 | Rs 810,318 | Rs 41.54 | Rs 38.77 | Rs 67,886 | Rs 105,535 | Rs 3.22 | Rs 5.05 |
| 8.0 | Rs 846,087 | Rs 842,648 | Rs 40.10 | Rs 40.31 | Rs 66,221 | Rs 110,959 | Rs 3.14 | Rs 5.31 |

Customers per week: treatment 21,098, control 20,902.

![Weekly conversion](../charts/14_weekly_conversion.png)
![Weekly orders](../charts/15_weekly_orders.png)
![Weekly GMV](../charts/16_weekly_gmv.png)
![Weekly contribution](../charts/17_weekly_contribution.png)
![Effect over time](../charts/18_effect_over_time.png)
![Cumulative](../charts/19_cumulative.png)

**What the weeks show.** The order uplift was strongest at the start (+0.0290 per customer, conversion +1.96 pp in week 1), down by 65% by week 3, and reached +0.0000 (conversion -0.24 pp, p = 0.33) in week 8. Weeks 1 to 4: +0.0180 orders per customer-week (CI +0.0137 to +0.0223); weeks 5 to 8: +0.0061 (+0.0020 to +0.0102); weeks 7 to 8: +0.0030 (-0.0019 to +0.0080, includes zero). **Control customers caught up on adoption (the final gap is not significant):** cumulative first-time adoption was 8.6% vs 6.6% after week 1 and 21.53% vs 21.18% after week 8. Free delivery mostly brought forward first orders. **Contribution deteriorated, not recovered:** every week's contribution gap is negative and significant, widening from -Rs 0.77 (week 1) to -Rs 2.17 (week 8) per customer because the fee is waived on every order while the extra orders vanish.

**Formal novelty test.** Customer-week panel (336,000 rows), outcome = treatment + week + treatment x week, customer-clustered standard errors:

| Outcome | Treatment effect at week 1 | Week trend (control) | Treatment x week (per week) | CI low | CI high | p (linear trend) | p (joint, 8 weeks) | Implied effect at week 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Weekly night conversion (0/1, linear probability) | +0.0160 | +0.0004 | -0.0024 | -0.0031 | -0.0018 | < 0.0001 | < 0.0001 | -0.0009 |
| Weekly night orders per customer | +0.0239 | +0.0005 | -0.0034 | -0.0043 | -0.0025 | < 0.0001 | < 0.0001 | +0.0003 |
| Weekly night GMV per customer (Rs) | +11.6603 | +0.2907 | -1.6682 | -2.1317 | -1.2047 | < 0.0001 | < 0.0001 | -0.0174 |
| Weekly night variable contribution per customer (Rs) | -1.0241 | +0.0450 | -0.1530 | -0.2152 | -0.0908 | < 0.0001 | < 0.0001 | -2.0952 |

*Reading it:* the treatment main effect is the week-1 effect; the week coefficient is the control group's own trend; the interaction is how the treatment effect changes each week. For orders the effect falls 0.0034 per week (95% CI -0.0043 to -0.0025), joint test p < 0.0001; the implied week-8 effect is +0.0003, i.e. none. Conversion and GMV show the same decay. For contribution the interaction is negative (-0.153 per week, p < 0.0001): the gap widens, to an implied -Rs 2.10 per customer-week. **Evidence:** a statistically supported novelty (front-loaded, decaying) effect on orders, and a persistent, growing contribution cost. The week-by-week confidence intervals are not corrected for multiple comparisons, so the formal tests, not individual weeks, carry the inference. *Caveat:* eight weeks cannot show whether the order effect would re-emerge later; the control group's own trend is slightly positive (p = 0.12), so part of the convergence is control customers adopting later.

## 16. City-level treatment analysis

![City effects](../charts/12_city_effects.png)

| City | Treat n | Control n | Treat conv. | Control conv. | Conv. effect (pp) | Treat orders/cust | Control orders/cust | Orders lift | Treat GMV/cust | Control GMV/cust | Treat contr./cust | Control contr./cust | Contribution effect | CI low | CI high | Extra orders | Total contribution effect |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bengaluru | 7,255 | 7,119 | 21.3% | 21.6% | -0.31 | 0.736 | 0.665 | +10.7% | Rs 353.66 | Rs 314.77 | Rs 28.24 | Rs 41.09 | -Rs 12.85 | -Rs 15.73 | -Rs 9.98 | 518 | -Rs 93,246 |
| Gurugram | 3,729 | 3,798 | 21.5% | 20.5% | +1.00 | 0.765 | 0.628 | +21.9% | Rs 361.34 | Rs 295.47 | Rs 27.93 | Rs 38.35 | -Rs 10.43 | -Rs 14.38 | -Rs 6.47 | 512 | -Rs 38,878 |
| Hyderabad | 3,727 | 3,731 | 20.7% | 21.1% | -0.35 | 0.712 | 0.645 | +10.5% | Rs 338.99 | Rs 310.06 | Rs 26.58 | Rs 40.81 | -Rs 14.23 | -Rs 18.24 | -Rs 10.22 | 252 | -Rs 53,025 |
| Mumbai | 6,387 | 6,254 | 22.2% | 21.1% | +1.13 | 0.768 | 0.650 | +18.1% | Rs 362.45 | Rs 308.40 | Rs 28.01 | Rs 40.27 | -Rs 12.26 | -Rs 15.31 | -Rs 9.22 | 753 | -Rs 78,336 |

**The treatment effect is treatment minus control within each city, not the city's overall performance.** Strongest order response in relative terms: **Gurugram** (+21.9%); largest conversion effect: **Mumbai** (+1.13 pp, interval includes zero). Contribution: **no city benefits**; the smallest loss per customer is Gurugram (-Rs 10.43), the largest Hyderabad (-Rs 14.23), and the largest total loss is in Bengaluru because it has the most customers. Formal tests of equal effects across cities do not reject (p = 0.38 conversion, 0.32 orders, 0.60 contribution), so the differences between cities are consistent with noise: the economics of the offer are similar everywhere. (Cities still differ in store density and night profitability, M2, which this customer-level comparison does not capture.) *Exploratory; four subgroups, no multiplicity correction.*

## 17. Customer segment analysis

![Segments](../charts/13_segment_effects.png)

| dimension | segment | Treat n | Control n | Conv. effect (pp) | Orders lift | Contribution effect | CI low | CI high |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Tenure at assignment | 56-154 days | 5,337 | 5,172 | -0.33 | +8.2% | -Rs 14.62 | -Rs 18.03 | -Rs 11.22 |
| Tenure at assignment | 155-256 days | 5,349 | 5,232 | +0.60 | +17.1% | -Rs 10.95 | -Rs 14.30 | -Rs 7.61 |
| Tenure at assignment | 257-355 days | 5,328 | 5,176 | +0.80 | +18.3% | -Rs 12.09 | -Rs 15.40 | -Rs 8.77 |
| Tenure at assignment | 356-455 days | 5,084 | 5,322 | +0.35 | +15.9% | -Rs 12.21 | -Rs 15.58 | -Rs 8.84 |
| Historical order frequency | 0 pre-launch orders | 2,781 | 2,975 | +2.62 | +30.1% | -Rs 8.19 | -Rs 12.58 | -Rs 3.80 |
| Historical order frequency | 1-2 pre-launch orders | 7,197 | 6,967 | -0.35 | +10.5% | -Rs 13.42 | -Rs 16.28 | -Rs 10.55 |
| Historical order frequency | 3-4 pre-launch orders | 5,201 | 4,963 | -0.44 | +11.1% | -Rs 13.87 | -Rs 17.31 | -Rs 10.43 |
| Historical order frequency | 5-29 pre-launch orders | 5,919 | 5,997 | +0.75 | +16.6% | -Rs 12.29 | -Rs 15.51 | -Rs 9.08 |
| Prior activity | No pre-launch order | 2,781 | 2,975 | +2.62 | +30.1% | -Rs 8.19 | -Rs 12.58 | -Rs 3.80 |
| Prior activity | Ordered before launch | 18,317 | 17,927 | -0.01 | +12.6% | -Rs 13.18 | -Rs 15.00 | -Rs 11.36 |

Segments use only pre-assignment variables: tenure quartile at assignment, pre-launch order frequency, and whether the customer ordered before launch ("new vs returning" cannot be defined by signup date because only 108 customers signed up inside the data window, so it is defined by prior orders). **Historical night behaviour is not available.** The largest order response is among 0 pre-launch orders (+30.1%), and the smallest contribution loss is 0 pre-launch orders (-Rs 8.19), **but no segment has a positive contribution effect and every confidence interval lies below zero**. Interaction tests across segments: the only nominal signal is prior activity (p = 0.023 to 0.039), which **does not survive correction** for the 12 interaction tests run (Bonferroni threshold 0.0042); treat segment differences as exploratory hypotheses. Break-even for any segment requires an order lift of about 67% (see 18.2); the highest observed segment lift is 30%.

## 18. Incremental economics and break-even analysis

### 18.1 Financial bridge
![Waterfall](../charts/09_waterfall.png)

| Step | Rs per assigned customer |
|---|---|
| Control contribution per assigned customer | Rs 40.30 |
| + Margin on extra orders (extra orders x contribution per order before fee) | +3.60 |
| + Basket-mix difference on baseline orders | +0.18 |
| - Fee waived on orders customers would have placed anyway (Rs 25 x control frequency) | -16.25 |
| = Treatment contribution per assigned customer | Rs 27.82 |

Fee revenue sacrificed in total is Rs 25 x 15,754 = Rs 393,850: Rs 16.25 per customer is lost on orders control customers also place, and Rs 2.41 per customer is on the extra orders themselves (which would not exist, and would not have paid, without the offer; their margin is counted in the second step, so nothing is double-counted). Steps sum exactly to the observed treatment value.

![Subsidy vs benefit](../charts/10_subsidy_vs_incremental.png)
**Answers.** (1) Treatment generated **2,038 additional night orders** (0.0966 per customer). (2) **Rs 393,850** of delivery fees were waived. (3) Extra orders generated **Rs 75,917** of contribution before fee. (4) Contribution per assigned customer **decreased by Rs 12.48**, a total shortfall of **Rs 263,248** over 8 weeks for the 21,098 treated customers. (5) The incremental contribution per additional order is **-Rs 129** (bootstrap 95% CI -Rs 208 to -Rs 87): each extra order *cost* about Rs 129 of contribution once the subsidy on baseline orders is included. (6) Recovering the subsidy needs 0.436 extra orders per customer, an order-frequency lift of **67%** (= Rs 25 / Rs 37.26 per order, independent of the baseline rate) against **14.9%** observed. (7) **Free night delivery is not financially sustainable at current conditions**; at the steady-state response (weeks 5 to 8: +0.0061 orders per customer-week, 7.5% of the control rate) the subsidy costs about Rs 38,390 of contribution per week across the treatment half.

### 18.2 Fee strategies (simulations, not experiment results)
![Fee scenarios](../charts/20_fee_scenarios.png)
Only Rs 25 (control) and Rs 0 (treatment) were observed. For intermediate fees, orders per customer are *assumed* to move between the two observed points under three response shapes, and contribution per customer = orders x (contribution per order before fee + fee).

| Night fee | Linear response: contribution / customer | Front-loaded response | Steady-state response (weeks 5-8) | Orders / customer needed to match Rs 25 | Orders / customer assumed (linear) |
|---|---|---|---|---|---|
| Rs 25 (observed: control) | Rs 40.30 | Rs 40.30 | Rs 40.30 | 0.650 | 0.650 |
| Rs 20 | Rs 38.33 | Rs 39.22 | Rs 37.79 | 0.704 | 0.669 |
| Rs 15 | Rs 35.99 | Rs 37.20 | Rs 35.00 | 0.771 | 0.689 |
| Rs 10 | Rs 33.46 | Rs 34.56 | Rs 32.11 | 0.853 | 0.708 |
| Rs 5 | Rs 30.74 | Rs 31.39 | Rs 29.13 | 0.954 | 0.727 |
| Rs 0 (observed: treatment) | Rs 27.82 | Rs 27.82 | Rs 26.04 | 1.082 | 0.747 |

Under all three assumed shapes every reduced fee earns less contribution per customer than Rs 25: even the most favourable (front-loaded) curve gives Rs 37.20 at Rs 15 and Rs 34.56 at Rs 10, versus Rs 40.30. A reduced fee only pays if demand were far more responsive to small fee cuts than the Rs 0 result implies; that has not been tested. Fees *above* Rs 25 were also never tested, so Rs 25 is not shown to be optimal. **Targeted free delivery** cannot be simulated from this data: no segment's measured response approaches the required 67% lift, and the segment differences are not statistically established.

## 19. Key findings

| Question | Finding | Evidence | Statistical confidence | Business implication |
|---|---|---|---|---|
| 1. Did free delivery increase night conversion? | No: +0.35 pp | 21.53% vs 21.18%; CI -0.43 to +1.14 | Not significant (p = 0.38) | It did not recruit more night customers within 8 weeks. |
| 2. Did it increase ordering frequency? | Yes: +14.9% | 0.7467 vs 0.6501 per customer; 2,038 extra orders | Significant (p < 0.0001); but fading | More orders, concentrated in the first weeks. |
| 3. Did it change AOV? | No | Rs 475.54 vs Rs 474.54 | Not significant (p = 0.69) | Baskets are unchanged; the extra volume is more orders. |
| 4. Did it increase GMV per assigned customer? | Yes: +15.1% | Rs 355.09 vs Rs 308.51 | Significant (p < 0.0001) | Revenue growth is real but low margin. |
| 5. Did it change variable contribution per customer? | Reduced: -31.0% | Rs 27.82 vs Rs 40.30; CI -14.16 to -10.80 | Significant (p < 0.0001) | Each treated customer is worth about Rs 12 less. |
| 6. Was the effect statistically significant? | Orders, GMV, contribution: yes. Conversion, AOV: no | See section 14 | Holm-adjusted for the three primary outcomes | Conclusions are not sensitive to multiplicity. |
| 7. Was it economically meaningful? | Yes, negatively: Rs 263,248 lost | fee waived Rs 393,850 vs Rs 75,917 earned | Bootstrap CI excludes zero | The subsidy destroys value at any plausible volume. |
| 8. Did the effect persist across weeks? | Order effect: no. Cost: yes | week 1 +0.029 -> week 8 +0.0000; contribution gap -Rs 0.77 -> -Rs 2.17 | Interaction p < 0.0001 | Novelty effect on orders; permanent cost. |
| 9. Did customers develop repeat night behaviour? | Briefly more repeat | 2+ orders +1.34 pp; 3+ +2.22 pp | Significant overall; effect concentrated early | Repeat boost did not outlast the offer in weekly data. |
| 10. Which cities / segments benefited most? | None gained; least loss: Gurugram, 0 pre-launch orders | Contribution effect negative, CI below zero, in every city and segment | Subgroup tests exploratory; heterogeneity not established | There is no group worth targeting on current evidence. |
| 11. Did the subsidy generate sufficient incremental demand? | No | needed +67% frequency, observed +14.9% | Bootstrap CI for extra-order contribution excludes zero loss | Demand response is about one fifth of break-even. |
| 12. Continue, modify, target or stop? | **Stop the blanket subsidy** | Sections 18 and 21 | High for the Rs 0 vs Rs 25 contrast; low for untested alternatives | Restore Rs 25 and test narrower incentives. |


## 20. Risks, limitations and assumptions

- **Window:** 8 weeks. The order effect decayed within the window; whether a delayed or seasonal response exists is unknown. Cross-sectional adoption was the same by week 8, so no lasting habit is evident.
- **Contrast tested:** only Rs 0 vs Rs 25. Other fee levels and non-fee incentives are untested; section 18.2 is simulation.
- **Contribution is variable contribution** (M2 definitions); fixed store cost, overheads, acquisition cost and refund economics are separate. Refund scenario uses M2's assumption (22% margin lost on refunded GMV).
- **Interference:** customers share stores and riders; free-delivery demand could crowd service for control customers. Delivery-time effects by arm were not examined here. No sign of spillover into day orders (+0.033 per customer, p = 0.28).
- **Selection:** AOV, per-order contribution and refund rates are conditional on purchase and are not causal effects on all customers.
- **Subgroups** are exploratory; no historical night behaviour, device, or channel data exists.
- **Multiplicity:** primary family Holm-corrected; secondary outcomes, weekly tests and subgroups are not, and are labelled accordingly.
- **Weekly intervals** are uncorrected per-week intervals; formal interaction tests are the basis for the novelty conclusion.
- **Customers per group differ by 196** (within chance); per-customer metrics are used throughout.

## 21. Strategic recommendation

| Option | Expected customer impact | Contribution impact | Operational complexity | Evidence strength | Main risk |
|---|---|---|---|---|---|
| A. Free for everyone (continue) | Orders +14.9% over 8 weeks, about zero by week 8 | -Rs 524,050 night contribution per 8 weeks vs all-control (all customers) | Low | Strong (randomised) | Loses money every week; effect fades |
| B. Reduced night fee | Unknown; assumed partial response | Every simulated fee below Rs 25 is below control (-Rs 4.30 to -Rs 9.56 per customer, linear) | Low | Weak (not tested) | Needs a higher-than-observed response |
| C. Free for selected segments | No segment shows a positive effect | Needs a 67% lift; best segment 30% | Medium (targeting, eligibility) | Weak (exploratory subgroups) | Targeting noise; cannibalising paying customers |
| D. Free in selected cities | No city differs reliably | Every city negative (-Rs 14.23 to -Rs 10.43) | Medium | Weak | Fairness, arbitrage across cities |
| **E. Stop the subsidy (restore Rs 25)** | Loses the transient order lift (22% of control in weeks 1-4, about 8% in weeks 5-8) | Recovers about Rs 38,390 per week at steady state (Rs 263,248 over the 8 weeks for the treated half) | Lowest | Strong for Rs 0 vs Rs 25 | Short-term complaint; small volume loss |

**Recommendation: Option E: stop the blanket free night delivery and return to the Rs 25 fee.** *Evidence:* the offer lowered contribution per customer in all eight weeks, no city or segment gained, the break-even order lift (about 67%) is four times the overall response and far above the end-of-experiment response (about zero), and conversion did not change. *Expected benefit:* about Rs 38,390 per week of contribution at the treatment group's current scale (steady-state estimate), or Rs 263,248 over an eight-week period like the observed one; if all customers were on the offer, the avoided loss scales to roughly twice that. *Main risk:* a short-term dip in night orders (up to the early-weeks response) and some customer pushback; the measured steady-state order effect is small (7.5% of the control rate), so the volume at stake is limited. *Evidence is insufficient* for B, C or D, so we recommend a further controlled experiment rather than assuming an answer.

## 22. Implementation and monitoring plan

1. **Restore the Rs 25 night fee for all customers** (or wind down gradually over one to two weeks and tell customers).
2. **Monitor weekly, night only:** orders per customer, conversion, contribution per customer, refund rate, on-time delivery, complaints, and the day-order volume of previously treated customers (checks for churn or spillover).
3. **Guardrails:** pause and review if night conversion falls by more than the early-week lift magnitude (about 2.0 pp) or day orders per customer fall by more than 0.03.
4. **Next experiment (recommended):** a three-arm test against the Rs 25 control: (i) Rs 10 to 15 night fee, (ii) free delivery only on baskets above a threshold (to remove the break-even problem of small baskets, M2), (iii) a time-limited first-order free-delivery offer for customers with no prior night order. Pre-register the primary metric (contribution per assigned customer) and analyse by weeks since assignment with a decay test. At the current size (21,098 and 20,902 customers) a test can detect a contribution difference of about Rs 2.4 per customer at 80% power (standard deviation Rs 88), so three arms of at least this size are needed. Run at least 8 weeks (12 if affordable) and analyse by weeks since assignment with a decay test.

## 23. Appendix A: Statistical methodology

- **Population and unit:** customer (randomisation unit); all orders aggregated to one row per customer; zeros retained.
- **Conversion:** p1, p0 = converters / assigned; difference with Wald 95% CI; z = diff / sqrt(pp(1-pp)(1/n1+1/n0)) with pooled pp; relative lift with a log risk-ratio CI.
- **Means per customer (frequency, GMV, contribution, fee revenue):** Welch t-test, df by Welch-Satterthwaite, two-sided p, CI = diff +/- t(0.975, df) x SE. Customer-level bootstrap (resample customers within group, 4,000 resamples, seed 20261225) as a robustness check; percentile 95% CI.
- **Ratios (AOV, contribution per order, margin, refund rate):** ratio of sums; customer-clustered bootstrap; two-sided p from the bootstrap distribution of the difference.
- **Holm correction:** applied to the three primary p-values. Subgroup interaction tests: Wald tests of treatment x segment terms (HC1 errors), Bonferroni threshold 0.0042 for 12 tests.
- **SRM:** chi-square goodness of fit against 50:50, 1 df. **Balance:** SMD = (mean_T - mean_C) / sqrt((var_T + var_C)/2); for proportions the Bernoulli variance; omnibus likelihood-ratio test from a logistic regression of assignment on baseline covariates.
- **Weekly models:** OLS on the customer-week panel with clustered standard errors by customer; outcome ~ T + week + T x week (week = 0..7) and a categorical-week model with a joint Wald test of the 7 treatment x week interaction terms. Linear probability model for the 0/1 conversion outcome.
- **Bridge:** C = o_C (m_C + 25); T = o_T m_T; T - C = (o_T - o_C) m_T + o_C (m_T - m_C) - 25 o_C where o = orders per customer and m = contribution per order before fee. Exact identity (checked to 1e-9).
- **Required lift** for break-even: 25 o_C / m_T extra orders per customer, equal to 25 / m_T of o_C.

## 24. Appendix B: Data dictionary

| Field(s) | Meaning | Source |
|---|---|---|
| dim_experiment_assignment.customer_id, experiment_group, assigned_at | Customer key, `free_delivery` or `control`, assignment date (2026-09-28) | M1 cleaned |
| dim_customers.city, signup_date | Customer city; signup date (used for tenure = days from signup to 2026-09-28) | M1 cleaned |
| fact_orders.order_id, customer_id, store_id | Delivered order keys (test orders excluded) | M1 cleaned |
| fact_orders.created_at_ist | Order time in IST (UTC converted in M1); drives night band (hour < 4), week since assignment, pre/post split | M1 cleaned |
| fact_orders.gmv, discount, delivery_fee | Basket value, discount, fee charged (Rs 0 treatment night, Rs 25 control night, Rs 15 day) | M1 cleaned |
| fact_refunds.original_order_id, gmv | Refund (negative GMV) linked to the original order; attributed to the original order | M1 cleaned |
| cost_sheet.json; cost_rider_by_hour.csv | 22% margin, Rs 7 packaging, Rs 2,300 night-store cost; rider cost by hour | Raw dataset |
| orders, conv, gmv, net_rev, fee_rev, rider, pack, vc | Customer-level sums of eligible night orders (derived) | M4 |
| pre_orders, pre_gmv, pre_refunds, tenure_days | Baseline covariates from orders before 2026-09-28 and signup date (derived) | M4 |
| week | Week since assignment = floor(days since 2026-09-28 / 7) + 1 | M4 |


## 25. Appendix C: SQL and Python reproducibility

- **Python:** `code/m4_analysis.py` (validation, ITT metrics, tests, bootstrap, weekly models, heterogeneity, economics), `code/m4_charts.py` (all charts), `code/build_m4_report.py` (this report). Libraries: pandas, NumPy, SciPy, statsmodels, matplotlib. Seeds fixed; rerunning reproduces every number.
- **SQL (MySQL 8.0.46, executed):** `sql/m4_00_setup.sql` plus `m4_01` to `m4_05` (assignment and SRM, ITT metrics, weekly metrics, baseline, city). `code/run_sql_compare_m4.py` loads the data, runs each file and compares with Python: **246 values compared, 0 mismatches.** Bootstrap, Welch p-values, regressions and charts are Python-only (MySQL has no such functions); the SQL checks the underlying sums and means.
- **Run:** `python code/m4_analysis.py && python code/m4_charts.py && python code/run_sql_compare_m4.py && python code/build_m4_report.py`.
- **Key SQL (customer-level ITT, zero-order customers kept via LEFT JOIN):**
```sql
WITH n AS (SELECT customer_id, COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(vc) AS vc
           FROM v_orders WHERE is_night AND post GROUP BY customer_id)
SELECT e.experiment_group, COUNT(*) AS customers, 100*AVG(COALESCE(n.orders,0) > 0) AS conversion,
       AVG(COALESCE(n.orders,0)) AS orders_per_customer, AVG(COALESCE(n.gmv,0)) AS gmv_per_customer, AVG(COALESCE(n.vc,0)) AS vc_per_customer
FROM dim_experiment_assignment e LEFT JOIN n ON n.customer_id = e.customer_id GROUP BY e.experiment_group;
```
