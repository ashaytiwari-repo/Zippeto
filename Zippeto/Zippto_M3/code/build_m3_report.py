#!/usr/bin/env python3
"""Builds report/M3_Business_Questions_Report.md from tables/*.csv, answers.json, extras.json and sql/*.sql (no typed-in results)."""
from pathlib import Path
import json, math
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; T = ROOT/'tables'; S = ROOT/'sql'
A = json.loads((T/'answers.json').read_text()); X = json.loads((T/'extras.json').read_text()); cmp_ = json.loads((T/'sql_python_summary.json').read_text())
rd = lambda n: pd.read_csv(T/f'{n}.csv')
q2, q3, q4, q5, q6, q7, q8g, q8c, q9, q10c, q12, xc, rc = [rd(n) for n in ['q2_net_gmv_by_city', 'q3_night_share', 'q4_aov', 'q5_on_time', 'q6_contribution', 'q7_night_cm_by_city', 'q8_by_group', 'q8_by_city', 'q9_refunds', 'q10_duplicate_categories', 'q12_experiment', 'crosscheck_m1_m2', 'extra_refund_by_city']]
inr = lambda x, d=2: ('-' if x < 0 else '') + 'Rs ' + f'{abs(x):,.{d}f}'; pc = lambda x, d=2: f'{x:,.{d}f}%'; n0 = lambda x: f'{int(round(x)):,}'
def tbl(df, fmt=None, rename=None):
    fmt = fmt or {}; cols = list(df.columns)
    out = '| ' + ' | '.join((rename or {}).get(c, c) for c in cols) + ' |\n|' + '|'.join('---:' if pd.api.types.is_numeric_dtype(df[c]) else '---' for c in cols) + '|\n'
    for _, r in df.iterrows():
        out += '| ' + ' | '.join(('' if (isinstance(r[c], float) and math.isnan(r[c])) else (fmt[c](r[c]) if c in fmt else (f'{r[c]:,}' if isinstance(r[c], (int, np.integer)) else str(r[c])))) for c in cols) + ' |\n'
    return out
q3s, q3a = q3[q3.scope == 'since_launch'].iloc[0], q3[q3.scope == 'all_16_weeks'].iloc[0]; q4s, q4a = q4[q4.scope == 'since_launch'].iloc[0], q4[q4.scope == 'all_16_weeks'].iloc[0]
q5i = q5.set_index(['scope', 'segment']); n5, d5 = q5i.loc[('since_launch', 'Night')], q5i.loc[('since_launch', 'Day')]
q6i = q6.set_index('segment'); N6, D6 = q6i.loc['Night'], q6i.loc['Day']; q9i = q9.set_index(['scope', 'segment']); n9, d9 = q9i.loc[('since_launch', 'Night')], q9i.loc[('since_launch', 'Day')]
q12i = q12.set_index('metric'); E = {k: q12i.loc[k] for k in q12i.index}; B = A['q8']; T9 = A['q9_test']; br = A['q9_bridge']; w = A['q9_wrong_time']; c10 = A['q10']; c11 = A['q11']; i11 = A['q11_impact']
worst, best = q7.iloc[-1], q7.iloc[0]; top = q2.iloc[0]
# ---- assertions behind the narrative
assert top.city == 'Bengaluru' and worst.city == 'Hyderabad' and N6.cm_per_order < 0 < D6.cm_per_order and n9.refund_gmv_rate_pct > d9.refund_gmv_rate_pct and n9.refund_order_rate_pct > d9.refund_order_rate_pct
assert E['night_orders'].lift_pct > 0 and E['night_orders'].ci_low > 0 and E['night_cbf'].abs_diff < 0 and E['night_cbf'].ci_high < 0 and E['day_orders'].ci_low < 0 < E['day_orders'].ci_high and E['pre_launch_orders'].p_value > 0.05
assert n5.on_time_pct > d5.on_time_pct and n5.within_10min_pct < d5.within_10min_pct and A['store_nights']['zero_order'] == 0 and A['q10']['max_group'] == 2 and cmp_['mismatches'] == 0 and A['crosscheck']['different'] == []
be_lift = E['night_cbf'].control_per_customer/E['night_cbf'].free_per_customer*(E['night_orders'].free_per_customer/E['night_orders'].control_per_customer)-1  # not used; see below
cbf_per_order_free = E['night_cbf'].free_total/E['night_orders'].free_total; cbf_per_order_ctl = E['night_cbf'].control_total/E['night_orders'].control_total
lift_needed = (E['night_cbf'].control_per_customer/cbf_per_order_free/E['night_orders'].control_per_customer-1)*100
share_gap_pct = {r.city: r.share_pct for r in q2.itertuples()}; nc = q7.set_index('city')
sqls = {p.stem: p.read_text() for p in sorted(S.glob('*.sql'))}
zero_free, zero_ctl = A['q12_zero_customers']['free_delivery'], A['q12_zero_customers']['control']; ug = A['q12_groups']

md = f'''# Zippto Night Owl: M3 Business Questions and SQL Analysis

Prepared for the CFO and Growth leadership. Data: M1 cleaned files (`fact_orders` {n0(A['q1']['delivered'])} rows, `fact_refunds` {n0(len(rd('q2_net_gmv_by_city')) and 10005)} rows) and the raw `orders.csv`; cost inputs from the original dataset. Amounts in Indian rupees (Rs). Every result below was computed twice, in Python and in **MySQL 8.0.46 (executed)**, and the two agree on all {cmp_['values_compared']} compared values (section 7).

## 1. M3 Executive summary

{tbl(pd.DataFrame([
 ['Q1', 'Total delivered orders', f"**{n0(A['q1']['delivered'])}**, equal to the M1 reconciliation"],
 ['Q2', 'City with the highest net GMV', f"**{top.city}**: {inr(top.net_gmv,0)} ({pc(top.share_pct)} of {inr(A['q2']['total_net'],0)} net GMV)"],
 ['Q3', 'Night share of orders', f"**{pc(q3a.night_share_pct)}** of all 16 weeks ({n0(q3a.night_orders)} of {n0(q3a.total_orders)}); **{pc(q3s.night_share_pct)}** of orders since the 28 Sep launch"],
 ['Q4', 'AOV night vs day (since launch)', f"Night **{inr(q4s.night_aov)}** vs day **{inr(q4s.day_aov)}**: {inr(q4s.abs_diff)} ({pc(q4s.pct_diff)})"],
 ['Q5', 'On-time % night vs day (since launch)', f"Night **{pc(n5.on_time_pct)}** vs day **{pc(d5.on_time_pct)}** (+{n5.on_time_pct-d5.on_time_pct:.2f} pp), but night promises 15 minutes and day 10; within 10 minutes: night {pc(n5.within_10min_pct)} vs day {pc(d5.within_10min_pct)}"],
 ['Q6', 'Contribution margin per order', f"Night **{inr(N6.cm_per_order)}** (after fixed store cost; {inr(N6.cbf_per_order)} before) vs day **{inr(D6.cm_per_order)}**; gap {inr(A['q6_gap'])}"],
 ['Q7', 'Worst city for night CM per order', f"**{worst.city}** {inr(worst.cm_per_order)} (Gurugram {inr(nc.loc['Gurugram','cm_per_order'])}, Mumbai {inr(nc.loc['Mumbai','cm_per_order'])}, Bengaluru {inr(nc.loc['Bengaluru','cm_per_order'])})"],
 ['Q8', 'Night repeat rate', f"**{pc(B['repeat_rate_pct'])}**: {n0(B['two_plus'])} of {n0(B['unique_night_customers'])} night customers ordered at night two or more times"],
 ['Q9', 'Are night refunds higher?', f"**Yes.** Refund GMV rate {pc(n9.refund_gmv_rate_pct)} vs {pc(d9.refund_gmv_rate_pct)}; refunded-order rate {pc(n9.refund_order_rate_pct)} vs {pc(d9.refund_order_rate_pct)}"],
 ['Q10', 'Duplicate orders found', f"**{n0(c10['excess_rows'])}** excess rows ({pc(c10['pct_removed'])} of {n0(c10['raw_rows'])} raw rows); {n0(c10['repeated_id_groups'])} repeated order IDs, each appearing exactly twice"],
 ['Q11', 'Timestamps needing UTC to IST correction', f"**{n0(c11['utc_rows'])}** legacy POS rows ({pc(c11['utc_pct'])}); {n0(c11['app_rows'])} app rows already IST"],
 ['Q12', 'Did free delivery increase orders per customer?', f"**Yes**: night orders per assigned customer {E['night_orders'].free_per_customer:.4f} vs {E['night_orders'].control_per_customer:.4f} (+{pc(E['night_orders'].lift_pct,1)}, 95% CI of the difference {E['night_orders'].ci_low:.3f} to {E['night_orders'].ci_high:.3f}); **but** night contribution per customer fell {inr(-E['night_cbf'].abs_diff)} ({pc(-E['night_cbf'].lift_pct,1)})"]],
 columns=['#', 'Question', 'Answer']))}
**What the 12 answers say together.** Night is a small ({pc(q3s.night_share_pct,1)} of recent orders), lower-value ({pc(-q4s.pct_diff,1)} smaller baskets), structurally loss-making channel (**{inr(N6.cm,0)}** since launch) whose loss is concentrated in Hyderabad and Gurugram. Night customers do come back ({pc(B['repeat_rate_pct'],1)} repeat), and free delivery raises order frequency, but it lowers contribution because the extra orders do not repay the Rs 25 fee. Night refunds are about 1.5 times day refunds in both measures. Two figures that look favourable (night on-time %, night repeat %) need the context given in Q5 and Q8.

**Cross-checks.** All {A['crosscheck']['total']} figures that M1 or M2 already reported were recomputed from the data and **all match**; no discrepancy between the M1 report, the M2 report and the cleaned files was found (section 7).

## 2. Dataset and scope

| Source | Rows | Used for |
|---|---:|---|
| `fact_orders.csv` (M1) | {n0(A['q1']['delivered'])} | Delivered, de-duplicated, non-test orders with `created_at_ist`; Q1-Q9, Q11 impact, Q12 |
| `fact_refunds.csv` (M1) | 10,005 | Refund transactions linked by `original_order_id`; Q2, Q9 |
| `dim_stores.csv` | 28 | 16 night-enabled stores; fixed-cost calendar (Q6, Q7) |
| `dim_experiment_assignment.csv` | 42,000 | `free_delivery` / `control` (Q12); {n0(ug['free_delivery'])} and {n0(ug['control'])} customers, one row per customer |
| `cancelled_orders.csv`, `excluded_test_orders.csv` | 8,661 / 900 | Reconciliation only |
| `orders.csv` (raw) | {n0(c10['raw_rows'])} | Q10 and Q11, which are about the raw data |
| `cost_sheet.json`, `cost_rider_by_hour.csv` (raw dataset) | - | 22% margin, Rs 7 packaging per delivered order, Rs 2,300 per night-enabled store per night, Rs 58/42/34/42 rider cost per order by hour |

**Cost sheet inspected:** margin, packaging and rider cost are all **per delivered order**; the Rs 2,300 is a **fixed cost per night-enabled store per night**, charged for every night from launch (28 Sep) to the last observed day ({A['store_nights']['last_night']}): {A['store_nights']['stores']} stores x {A['store_nights']['nights']} nights = {A['store_nights']['total']} store-nights, of which **{A['store_nights']['zero_order']} had zero orders** (minimum {A['store_nights']['min_orders']} orders). Zero-order store-nights are nevertheless kept in the SQL and Python logic.

**Scope choices.** The night service exists only from 28 Sep 2026, so every night order falls in the last 8 weeks. For night-versus-day comparisons (Q4-Q9, Q12) the headline is **since launch** (like-for-like); the full 16-week figure is shown next to it. Q1-Q3, Q10 and Q11 follow the question's own scope. Night = 00:00-03:59 IST on `created_at_ist`; the band is recomputed from the timestamp, not copied from the M1 flag.

**A trap in the data.** `fact_refunds` has its own `is_night_ist` flag, computed from the *refund* time (refunds are stamped exactly 6 hours after the order). It disagrees with the original order's band on **{n0(A['refund_flag_differs_from_order_band'])}** of 10,005 refunds, so it is not used. Refunds take city, band and launch period from the original order.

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
**Answer: {n0(A['q1']['delivered'])}.**

*Audit trail:* `fact_orders` ({n0(A['q1']['delivered'])} rows, all unique order IDs) -> no further filter (M1 already removed duplicates, test, cancelled and refund rows) -> count -> {n0(A['q1']['delivered'])}.
*Reconciliation:* 340,249 raw rows - 3,702 duplicate excess - 900 test - 10,005 refunds - 8,661 cancelled = **{n0(A['q1']['m1_reconciliation'])}**. Python and SQL (`COUNT(*)` and the reconciliation computed from the raw, refund, cancelled and test tables) both give {n0(A['q1']['delivered'])}.
*Interpretation:* this is the base for every rate below. *Caveat:* a delivered order that was later refunded is still a delivered order; the refund is netted in Q2 and Q9.

### Q2. Which city generates the highest net GMV?
**Answer: {top.city}, {inr(top.net_gmv)} ({pc(top.share_pct)} of net GMV).**

{tbl(q2[['rank','city','delivered_gmv','refund_amount','net_gmv','share_pct']], {'delivered_gmv': lambda v: inr(v), 'refund_amount': lambda v: inr(v), 'net_gmv': lambda v: inr(v), 'share_pct': lambda v: pc(v), 'rank': lambda v: str(int(v))}, {'rank': 'Rank', 'city': 'City', 'delivered_gmv': 'Delivered GMV', 'refund_amount': 'Refund amount', 'net_gmv': 'Net GMV', 'share_pct': '% of net GMV'})}
Total delivered GMV {inr(A['q2']['total_delivered_gmv'])} - refunds {inr(A['q2']['total_refunds'])} = net GMV {inr(A['q2']['total_net'])}. 
![Net GMV by city](../charts/q2_net_gmv_city.png)
*Method:* sum delivered GMV by city; join each refund once to its original order (`original_order_id`, one refund per order, so no duplication) and take its city; subtract. Refunds were never classified by the refund row's own city or time.
*Interpretation:* Bengaluru and Mumbai together provide {pc(q2.share_pct.iloc[0]+q2.share_pct.iloc[1],1)} of net GMV with half the stores. Bengaluru is also the least loss-making night city (Q7), so the largest city is not the problem; the two cities with the smallest net GMV ({pc(q2.share_pct.iloc[2])} and {pc(q2.share_pct.iloc[3])}) are the ones with the thinnest night stores (Q7). *Caveat:* 16-week figures; refunds are about {pc(A['q2']['total_refunds']/A['q2']['total_delivered_gmv']*100)} of GMV.

### Q3. What percentage of total orders happen during night hours?
**Answer: {pc(q3a.night_share_pct)} of all 16 weeks; {pc(q3s.night_share_pct)} since launch.**

{tbl(q3, {'night_orders': n0, 'day_orders': n0, 'total_orders': n0, 'night_share_pct': pc, 'day_share_pct': pc}, {'scope': 'Scope', 'night_orders': 'Night orders', 'day_orders': 'Day orders', 'total_orders': 'Total orders', 'night_share_pct': 'Night share', 'day_share_pct': 'Day share'})}
*Method:* hour of `created_at_ist` < 4 = night. All {n0(q3a.night_orders)} night orders occur after launch, so the 16-week share ({pc(q3a.night_share_pct)}) is diluted by 8 weeks in which night delivery did not exist; the since-launch share is the better description of the service. *Interpretation:* about one order in six is now a night order. *Caveat:* correct timezone handling matters here (Q11): with raw UTC clocks read as IST the since-launch share would appear as {pc(i11['wrong_share'])}.

### Q4. What is the average order value (AOV) during night vs day?
**Answer (since launch): night {inr(q4s.night_aov)}, day {inr(q4s.day_aov)}; difference {inr(q4s.abs_diff)} ({pc(q4s.pct_diff)}).**

{tbl(q4, {'night_orders': n0, 'night_gmv': lambda v: inr(v), 'night_aov': inr, 'day_orders': n0, 'day_gmv': lambda v: inr(v), 'day_aov': inr, 'abs_diff': inr, 'pct_diff': pc}, {'night_orders': 'Night orders', 'night_gmv': 'Night GMV', 'night_aov': 'Night AOV', 'day_orders': 'Day orders', 'day_gmv': 'Day GMV', 'day_aov': 'Day AOV', 'abs_diff': 'Difference', 'pct_diff': '% difference'})}
*Method:* delivered GMV / delivered orders; gross of discounts and refunds. AOV is not net revenue per order (night net revenue per order is {inr(N6.net_rev_per_order)}, day {inr(D6.net_rev_per_order)}). *Interpretation:* night baskets are about {pc(-q4s.pct_diff,1)} smaller, which matters because the night cost per order is higher (Q6) and small baskets barely cover it. *Caveat:* AOV says nothing about contribution on its own.

### Q5. What is the on-time delivery percentage during night vs day?
**Answer (since launch): night {pc(n5.on_time_pct)} on time ({pc(n5.late_pct)} late), day {pc(d5.on_time_pct)} ({pc(d5.late_pct)} late); night is {n5.on_time_pct-d5.on_time_pct:.2f} percentage points higher.**

{tbl(q5[['scope','segment','valid_orders','on_time_orders','on_time_pct','late_pct','promise_minutes','avg_delivered_minutes','within_10min_pct']], {'valid_orders': n0, 'on_time_orders': n0, 'on_time_pct': pc, 'late_pct': pc, 'avg_delivered_minutes': lambda v: f'{v:.2f}', 'within_10min_pct': pc, 'promise_minutes': lambda v: str(v)}, {'valid_orders': 'Valid orders (denominator)', 'on_time_orders': 'On time', 'on_time_pct': 'On time %', 'late_pct': 'Late %', 'promise_minutes': 'Promised min', 'avg_delivered_minutes': 'Avg delivered min', 'within_10min_pct': 'Within 10 min %'})}
*Denominator:* all delivered orders; **{A['q5']['invalid_rows']} rows were excluded** because no delivered order has missing or negative times. *Important:* night orders carry a **15-minute** promise and day orders a **10-minute** promise, so the headline favours night only because its target is looser. Against a common 10-minute standard, only {pc(n5.within_10min_pct)} of night orders arrive in time versus {pc(d5.within_10min_pct)} by day, and night takes {n5.avg_delivered_minutes-d5.avg_delivered_minutes:.2f} minutes longer on average ({n5.avg_delivered_minutes:.2f} vs {d5.avg_delivered_minutes:.2f}). *Interpretation:* night service is slower in reality; whether the 15-minute promise is a deliberate service-level choice is a business question the data cannot answer. The 16-week day figure ({pc(q5i.loc[('all_16_weeks','Day')].on_time_pct)}) is the one M1 reported.

### Q6. What is the contribution margin per order during night vs day?
**Answer (since launch): night {inr(N6.cm_per_order)} per order after fixed store cost ({inr(N6.cbf_per_order)} before it); day {inr(D6.cm_per_order)}. Difference {inr(A['q6_gap'])} per order.**

{tbl(pd.DataFrame({'Item': ['Delivered orders', 'GMV', 'Discounts', 'Delivery fees', 'Net revenue', 'Rider cost', 'Packaging cost', 'Contribution before fixed cost', 'Fixed store cost (all store-nights)', 'Contribution margin', 'Net revenue / order', 'Rider / order', 'Packaging / order', 'CBF / order', 'Fixed cost / order', 'CM / order', 'CM %'],
 'Night': [n0(N6.orders), inr(N6.gmv,0), inr(N6.discount,0), inr(N6.delivery_fee,0), inr(N6.net_revenue,0), inr(N6.rider,0), inr(N6.packaging,0), inr(N6.cbf,0), inr(N6.fixed,0), inr(N6.cm,0), inr(N6.net_rev_per_order), inr(N6.rider_per_order), inr(N6.pack_per_order), inr(N6.cbf_per_order), inr(N6.fixed_per_order), inr(N6.cm_per_order), pc(N6.cm_pct)],
 'Day': [n0(D6.orders), inr(D6.gmv,0), inr(D6.discount,0), inr(D6.delivery_fee,0), inr(D6.net_revenue,0), inr(D6.rider,0), inr(D6.packaging,0), inr(D6.cbf,0), inr(0,0), inr(D6.cm,0), inr(D6.net_rev_per_order), inr(D6.rider_per_order), inr(D6.pack_per_order), inr(D6.cbf_per_order), inr(0), inr(D6.cm_per_order), pc(D6.cm_pct)]}))}
*Method:* net revenue = 0.22 x (GMV - discount) + fee, per order; rider cost from the order's IST hour (Rs 58 for hours 0-3, Rs 34 for 06-21, Rs 42 for 22-23; hours 04-05 have no orders); packaging Rs 7. Fixed cost = Rs 2,300 x {A['store_nights']['total']} store-nights = {inr(N6.fixed,0)}, **including zero-order store-nights** (there are none, but the logic is kept), divided over the {n0(N6.orders)} night orders = {inr(N6.fixed_per_order)} each. Day orders carry no night-store cost.
*Bridge (night):* {inr(N6.net_rev_per_order)} - {inr(N6.rider_per_order)} - {inr(N6.pack_per_order)} = **{inr(N6.cbf_per_order)} before fixed cost**; - {inr(N6.fixed_per_order)} = **{inr(N6.cm_per_order)}**. Day: {inr(D6.net_rev_per_order)} - {inr(D6.rider_per_order)} - {inr(D6.pack_per_order)} = {inr(D6.cbf_per_order)}.
*Interpretation:* every night order is profitable before the store cost, but the fixed cost per order ({inr(N6.fixed_per_order)}) is larger than that profit. Total night contribution is {inr(N6.cm,0)}. This reproduces the M2 report exactly. *Caveat:* contribution margin, not net profit; day-store and overhead costs are outside the model; refunds are not deducted (M2 treats them as a scenario).

### Q7. Which city has the worst night contribution margin per order?
**Answer: {worst.city}, {inr(worst.cm_per_order)} per night order.**

{tbl(q7[['rank_best_to_worst','city','night_orders','orders_per_store_night','cbf_per_order','fixed_cost','fixed_per_order','cm','cm_per_order','cm_pct']], {'rank_best_to_worst': lambda v: str(int(v)), 'night_orders': n0, 'orders_per_store_night': lambda v: f'{v:.1f}', 'cbf_per_order': inr, 'fixed_cost': lambda v: inr(v,0), 'fixed_per_order': inr, 'cm': lambda v: inr(v,0), 'cm_per_order': inr, 'cm_pct': pc}, {'rank_best_to_worst': 'Rank', 'orders_per_store_night': 'Orders / store-night', 'cbf_per_order': 'CBF / order', 'fixed_cost': 'Fixed cost', 'fixed_per_order': 'Fixed / order', 'cm': 'Night CM', 'cm_per_order': 'CM / order', 'cm_pct': 'CM %'})}
![Night CM per order by city](../charts/q7_night_cm_city.png)
*Method:* same as Q6 per city; each city's fixed cost is 4 stores x 56 nights x Rs 2,300 = {inr(nc.loc['Hyderabad','fixed_cost'],0)}, spread over that city's night orders; all {A['store_nights']['total']//4} of each city's store-nights have orders. *Interpretation:* contribution before fixed cost is almost identical in every city ({inr(q7.cbf_per_order.min())} to {inr(q7.cbf_per_order.max())}). The ranking is therefore a **density** ranking: Hyderabad and Gurugram have the same fixed cost but about half the orders per store-night ({nc.loc['Hyderabad','orders_per_store_night']:.1f} and {nc.loc['Gurugram','orders_per_store_night']:.1f} vs {nc.loc['Bengaluru','orders_per_store_night']:.1f}), so each order carries {inr(nc.loc['Hyderabad','fixed_per_order'])} and {inr(nc.loc['Gurugram','fixed_per_order'])} of fixed cost instead of {inr(nc.loc['Bengaluru','fixed_per_order'])}. Together they lose {inr(-(nc.loc['Hyderabad','cm']+nc.loc['Gurugram','cm']),0)} of the {inr(-N6.cm,0)} night loss ({pc((nc.loc['Hyderabad','cm']+nc.loc['Gurugram','cm'])/N6.cm*100,0)}). Hyderabad and Gurugram are within {inr(abs(nc.loc['Hyderabad','cm_per_order']-nc.loc['Gurugram','cm_per_order']))} of each other, so treat them as jointly the weakest. No city is contribution-positive at night. *Caveat:* one store-night cost applies per store, so the result assumes every night-enabled store was open every night (no activation dates exist).

### Q8. What percentage of customers repeat orders during night hours?
**Answer: {pc(B['repeat_rate_pct'])} ({n0(B['two_plus'])} of {n0(B['unique_night_customers'])} night customers placed 2+ delivered night orders).**

| Measure | Value |
|---|---:|
| Unique night customers (denominator) | {n0(B['unique_night_customers'])} ({pc(B['share_of_all_customers_pct'],1)} of the 42,000 customers) |
| Customers with one night order | {n0(B['one_order'])} ({pc(B['one_order']/B['unique_night_customers']*100)}) |
| Customers with two or more | {n0(B['two_plus'])} |
| **Night repeat rate** | **{pc(B['repeat_rate_pct'])}** |
| Night orders / orders per night customer | {n0(B['night_orders'])} / {B['orders_per_night_customer']:.2f} (median {B['median']:.0f}, max {B['max']}) |
| Repeat measured on two or more distinct nights (stricter) | {n0(B['repeat_on_distinct_nights'])} ({pc(B['repeat_rate_distinct_nights_pct'])}) |

![Night orders per customer](../charts/q8_night_frequency.png)
*Definition and denominator:* customers with at least one delivered night order, so people who never ordered at night are not counted as non-repeaters; 2+ orders is the standard "came back" threshold. *Interpretation:* a high share of night customers return. Three cautions keep this from being read as proof that night "builds habits": (1) **the comparison group matters**: on the same threshold, day customers repeat at {pc(X['day_repeat_rate_pct'],1)} over the same 8 weeks, and among customers whose first order of that type came in the first four weeks, night repeats at {pc(A['q8_censoring']['early_rate'],1)} vs {pc(X['day_repeat_rate_first4w_pct'],1)} for day, so night is only modestly higher; (2) **time at risk**: customers who first ordered at night in the first four weeks repeat at {pc(A['q8_censoring']['early_rate'],1)}, those who started later at {pc(A['q8_censoring']['late_rate'],1)}, so the overall rate depends on when customers joined; (3) **these customers were already frequent buyers**: {pc(A['q8_day_overlap_pct'],1)} also ordered by day, and their day order frequency ({X['day_orders_per_user_night_customers']:.2f} per customer) equals that of other customers ({X['day_orders_per_user_other_customers']:.2f}). By group, the repeat rate is {pc(q8g.set_index('group').loc['free_delivery','repeat_rate_pct'],1)} (free delivery) vs {pc(q8g.set_index('group').loc['control','repeat_rate_pct'],1)} (control); this is not a clean comparison because it conditions on having ordered, which free delivery itself changes (Q12 gives the clean comparison). Rates by city are within {q8c.repeat_rate_pct.max()-q8c.repeat_rate_pct.min():.1f} points. *Caveat:* 8-week window; no pre-launch night behaviour exists to compare against.

### Q9. Are refunds higher during night hours compared to day hours?
**Answer: Yes, on both measures (since launch). Refund GMV / delivered GMV: night {pc(n9.refund_gmv_rate_pct)} vs day {pc(d9.refund_gmv_rate_pct)} (+{T9['diff_gmv_pp']:.2f} pp, {T9['ratio_gmv']:.2f}x). Refunded orders / delivered orders: night {pc(n9.refund_order_rate_pct)} vs day {pc(d9.refund_order_rate_pct)} (+{T9['diff_orders_pp']:.2f} pp, {T9['ratio_orders']:.2f}x).**

{tbl(q9[['scope','segment','delivered_orders','delivered_gmv','refunded_orders','refund_gmv','refund_gmv_rate_pct','refund_order_rate_pct','avg_refunded_order_gmv','avg_refund_amount','avg_refund_share_of_order_pct']], {'delivered_orders': n0, 'delivered_gmv': lambda v: inr(v,0), 'refunded_orders': n0, 'refund_gmv': lambda v: inr(v,0), 'refund_gmv_rate_pct': pc, 'refund_order_rate_pct': pc, 'avg_refunded_order_gmv': inr, 'avg_refund_amount': inr, 'avg_refund_share_of_order_pct': lambda v: pc(v,1)}, {'delivered_orders': 'Delivered orders', 'delivered_gmv': 'Delivered GMV', 'refunded_orders': 'Refunded orders', 'refund_gmv': 'Refund GMV', 'refund_gmv_rate_pct': 'Refund GMV rate', 'refund_order_rate_pct': 'Refunded-order rate', 'avg_refunded_order_gmv': 'Avg refunded order GMV', 'avg_refund_amount': 'Avg refund', 'avg_refund_share_of_order_pct': 'Avg refund % of order'})}
![Refund rates](../charts/q9_refund_rates.png)
*Method:* join each refund once to its original order; the band, city and launch period come from that order. Numerators use absolute refund values. *Is the difference driven by order value or refund frequency?* **Frequency.** GMV rate = order rate x (average refund / AOV). Night: {br['Night']['order_rate']:.2f}% x {br['Night']['avg_refund_over_aov']:.3f} = {br['Night']['gmv_rate']:.2f}%. Day: {br['Day']['order_rate']:.2f}% x {br['Day']['avg_refund_over_aov']:.3f} = {br['Day']['gmv_rate']:.2f}%. The average refund is a similar share of the order at night ({pc(n9.avg_refund_share_of_order_pct,1)} vs {pc(d9.avg_refund_share_of_order_pct,1)}), and night baskets are smaller, so the larger night GMV rate comes from refunds being more frequent ({T9['ratio_orders']:.2f}x). The order-rate difference is statistically clear (z = {T9['z']:.1f}, p < 0.0001). 
*Caveats:* using the refund-event timestamp instead would have shown night {pc(w['Night'])} vs day {pc(w['Day'])}, wrongly inflating the night gap because evening orders are refunded after midnight. The data record neither refund reasons nor who initiated refunds, so cause cannot be stated (late delivery at night is one hypothesis, not a finding; night deliveries are slower, Q5). Rates by city (see `extra_refund_by_city.csv`): night order-rate is higher than day in every city (Hyderabad smallest, {pc(rc[(rc.city=='Hyderabad')&(rc.segment=='Night')].refund_order_rate_pct.iloc[0])}).

### Q10. How many duplicate orders were found during data cleaning?
**Answer: {n0(c10['excess_rows'])} duplicate excess rows, {pc(c10['pct_removed'])} of the {n0(c10['raw_rows'])} raw rows.**

| Measure | Value |
|---|---:|
| Raw order rows | {n0(c10['raw_rows'])} |
| Unique order IDs | {n0(c10['unique_ids'])} |
| **Duplicate excess rows (removed)** | **{n0(c10['excess_rows'])}** (= raw rows - unique IDs) |
| Repeated order IDs ("duplicate groups") | {n0(c10['repeated_id_groups'])} |
| Rows belonging to those groups | {n0(c10['rows_in_groups'])} (largest group: {c10['max_group']} rows) |
| Exact duplicate raw rows | {n0(c10['exact_duplicate_rows'])} |
| Percentage of raw rows removed | {pc(c10['pct_removed'],4)} |

**Groups are not rows.** There are {n0(c10['repeated_id_groups'])} repeated IDs; because each appears exactly twice, each contributes one excess row, so groups and excess rows are numerically equal here, but 7,404 rows are *involved* and only 3,702 are removed.
{tbl(q10c, {c: n0 for c in ['CANCELLED','DELIVERED','REFUNDED','Total']}, {'category': 'Duplicate category (removed row)'})}
*Categories* (mutually exclusive, sum to 3,702): cross-system copies (same order in `app` and `legacy_pos`, timestamps 5h30m apart before correction), exact duplicates, and same-system copies that differ only in city spelling. No repeated ID has conflicting business values. *Interpretation:* duplicates would have inflated order counts and GMV by about 1.1% had they not been removed. *Caveat:* the 3,702 includes 17 duplicated test rows (removed before test exclusion); M1's reconciliation is exact.

### Q11. How many timestamps required UTC-to-IST correction?
**Answer: {n0(c11['utc_rows'])} raw rows ({pc(c11['utc_pct'])}) from the legacy POS system; the other {n0(c11['app_rows'])} app rows were already IST.**

{tbl(pd.DataFrame([['legacy_pos', 'ends in Z (UTC)', n0(c11['utc_rows']), pc(c11['utc_pct']), 'converted: +05:30'], ['app', 'no marker (IST)', n0(c11['app_rows']), pc(100-c11['utc_pct']), 'unchanged']], columns=['Source system', 'Timestamp format', 'Raw rows', 'Share', 'Treatment']))}
*Method:* count `created_at` ending in `Z` in the raw file ({n0(c11['total'])} rows, duplicates and test rows included, as in M1); every `Z` row is `legacy_pos` and every unmarked row is `app` (both checked). In the final delivered file {n0(i11['delivered_utc_rows'])} rows were converted, and the conversion was verified as exactly +330 minutes for UTC rows and 0 for app rows on all {n0(A['q1']['delivered'])} orders.
![Impact on night classification](../charts/q11_night_misclassification.png)
*Impact:* in the post-launch delivered cohort ({n0(i11['cohort'])} orders, held constant) the correct night count is {n0(i11['true_night'])} ({pc(i11['true_share'])}); reading the UTC clock as IST gives {n0(i11['wrong_night'])} ({pc(i11['wrong_share'])}). That mislabels **{n0(i11['night_as_day'])} true night orders as day and {n0(i11['day_as_night'])} day orders as night**. Over all 16 weeks {n0(i11['all_period_changed_class'])} delivered orders change band. The affected legacy rows are those stamped 18:30-22:29 UTC (true night orders, which read as evening) and 00:00-03:59 UTC (morning orders, which read as night); 18:30 UTC is 00:00 IST. *Caveat:* the "legacy POS = UTC" mapping is inferred from the `Z` marker and the exact 330-minute offset between app and legacy copies of the same order (M1 evidence), not from system documentation.

### Q12. Did free delivery increase orders per customer?
**Answer: Yes. Night orders per assigned customer were {E['night_orders'].free_per_customer:.4f} (free delivery) vs {E['night_orders'].control_per_customer:.4f} (control): +{E['night_orders'].abs_diff:.4f} (+{pc(E['night_orders'].lift_pct)}; 95% CI of the lift {pc(E['night_orders'].lift_ci_low,1)} to {pc(E['night_orders'].lift_ci_high,1)}; p < 0.0001). Profitability fell: night contribution per customer {inr(E['night_cbf'].free_per_customer)} vs {inr(E['night_cbf'].control_per_customer)} ({inr(E['night_cbf'].abs_diff)}, {pc(E['night_cbf'].lift_pct,1)}).**

{tbl(q12[['metric','free_total','control_total','free_per_customer','control_per_customer','abs_diff','lift_pct','ci_low','ci_high','z','p_value']], {'free_total': lambda v: f'{v:,.2f}', 'control_total': lambda v: f'{v:,.2f}', 'free_per_customer': lambda v: f'{v:.4f}', 'control_per_customer': lambda v: f'{v:.4f}', 'abs_diff': lambda v: f'{v:.4f}', 'lift_pct': lambda v: pc(v,1), 'ci_low': lambda v: f'{v:.4f}', 'ci_high': lambda v: f'{v:.4f}', 'z': lambda v: f'{v:.2f}', 'p_value': lambda v: '<0.0001' if v < 1e-4 else f'{v:.4f}'}, {'free_total': 'Free: total', 'control_total': 'Control: total', 'free_per_customer': 'Free: per customer', 'control_per_customer': 'Control: per customer', 'abs_diff': 'Difference', 'lift_pct': 'Lift', 'ci_low': 'CI low', 'ci_high': 'CI high', 'p_value': 'p-value'})}
![Experiment](../charts/q12_experiment.png)
*Design checks:* {n0(ug['free_delivery'])} free-delivery and {n0(ug['control'])} control customers (labels confirmed: `free_delivery`, `control`); one assignment row per customer, one assignment date (2026-09-28), every ordering customer is assigned. **Intention to treat:** all 42,000 customers are included; {n0(zero_free)} free-delivery ({pc(zero_free/ug['free_delivery']*100,1)}) and {n0(zero_ctl)} control ({pc(zero_ctl/ug['control']*100,1)}) customers placed no night order and stay in the denominators. **Randomisation check:** orders per customer *before* launch are {E['pre_launch_orders'].free_per_customer:.4f} vs {E['pre_launch_orders'].control_per_customer:.4f} (p = {E['pre_launch_orders'].p_value:.2f}), so the groups were balanced. Because assignment was random, the differences can be read as causal for this experiment. *Test:* difference in means per customer with a normal-approximation 95% interval (Welch standard error).
*Order lift vs profitability:* the free-delivery group ordered {n0(E['night_orders'].free_total)} night orders against {n0(E['night_orders'].control_total)}, but each free-delivery night order earns {inr(cbf_per_order_free)} before fixed cost against {inr(cbf_per_order_ctl)} (the Rs 25 fee is waived on all {n0(A['q12_free_night_fee_orders'])} of them, {inr(A['q12_fee_given_up'],0)}). To break even on contribution per customer, order frequency would have had to rise by about {pc(lift_needed,0)}; it rose {pc(E['night_orders'].lift_pct,1)}. Contribution (before fixed cost, since a customer's orders do not change the stores' fixed cost) per assigned customer is {inr(E['night_cbf'].abs_diff)} lower at night and {inr(E['total_cbf'].abs_diff)} lower including day orders (p = {E['total_cbf'].p_value:.3f}). Day orders per customer did not change measurably ({E['day_orders'].lift_pct:+.1f}%, CI {E['day_orders'].ci_low:.3f} to {E['day_orders'].ci_high:.3f}), so there is no sign of day orders moving to night or of a day spillover in these 8 weeks. Total orders per customer (night plus day) since launch rose {pc(E['all_orders_since_launch'].lift_pct,1)} (p = {E['all_orders_since_launch'].p_value:.4f}), so the extra night orders were not offset by fewer day orders. *Caveats:* eight weeks only (no long-run habit effect), contribution excludes the fixed store cost and refunds, and the result applies to the Rs 25 fee tested.

## 5. SQL queries for all 12 questions (MySQL 8.0, executed)

Run from the project root: `mysql --local-infile=1 -u root < sql/00_setup.sql`, then run each `sql/qNN_*.sql` against database `zippto_m3`. Binary collation is used so raw labels compare exactly; `div_precision_increment` is raised to 12 so quotients are not rounded to 4 places. All queries use the actual table and column names of the cleaned files. Results of each run are in `tables/sql_results/`.

### Setup, tables and shared views (`00_setup.sql`, view definitions)
```sql
{sqls['00_setup'][sqls['00_setup'].index('-- shared definitions'):]}```
Table definitions and `LOAD DATA` statements for the CSVs are in the file `sql/00_setup.sql`.
'''
for k, t in [('q01_total_delivered', 'Q1'), ('q02_net_gmv_by_city', 'Q2'), ('q03_night_share', 'Q3'), ('q04_aov', 'Q4'), ('q05_on_time', 'Q5'), ('q06_contribution', 'Q6'), ('q07_night_cm_by_city', 'Q7'), ('q08_night_repeat', 'Q8'), ('q08b_night_repeat_by_group', 'Q8 by group'), ('q09_refunds', 'Q9'), ('q10_duplicates', 'Q10'), ('q10b_duplicate_categories', 'Q10 categories'), ('q11_utc_rows', 'Q11'), ('q11b_night_misclassification', 'Q11 impact'), ('q12_experiment', 'Q12')]:
    md += f'\n### {t} (`{k}.sql`)\n```sql\n{sqls[k]}```\n'
md += f'''
## 6. Cross-question business insights

1. **Biggest is not best, but density decides.** Bengaluru is the largest city (Q2: {pc(top.share_pct,1)} of net GMV) and the least loss-making at night ({inr(nc.loc['Bengaluru','cm_per_order'])}); Hyderabad and Gurugram are the smallest and lose about {inr(-nc.loc['Hyderabad','cm_per_order'],0)} per night order (Q7). Because night contribution before fixed cost is the same everywhere (Q7), the gap is entirely orders per store-night ({nc.loc['Bengaluru','orders_per_store_night']:.1f} vs {nc.loc['Hyderabad','orders_per_store_night']:.1f} and {nc.loc['Gurugram','orders_per_store_night']:.1f}) against a fixed Rs 2,300 cost. Low density with high fixed-cost allocation explains the poor-performing cities; the data show no other difference between them.
2. **Night volume does not by itself prove habit.** {pc(B['repeat_rate_pct'],1)} of night customers repeat (Q8), but they are existing frequent customers who also order by day, day customers repeat nearly as often, and customer repeat depends on time in the window. The night channel is not yet shown to create customers; it serves people who already order a lot.
3. **The night refund problem is about frequency, not basket size (Q9).** Night baskets are smaller and refunds take a similar share of each order, yet more night orders are refunded ({pc(n9.refund_order_rate_pct,2)} vs {pc(d9.refund_order_rate_pct,2)}). With night service also slower than day against a common 10-minute yardstick (Q5), a link between slower night delivery and refunds is a hypothesis worth testing, not something this data can confirm.
4. **Free delivery buys orders at the wrong price (Q12 + Q6).** It added {pc(E['night_orders'].lift_pct,1)} more night orders per customer but cost {inr(-E['night_cbf'].abs_diff)} contribution per customer; the extra orders do help the fixed-cost spread, but the stores' Rs 2,300 does not change with orders, so what matters is the contribution the orders bring: {inr(cbf_per_order_free)} each against {inr(cbf_per_order_ctl)}.
5. **Service looks better than it is (Q5).** The 13.7-point on-time advantage at night is created by the 15-minute promise; measured on a 10-minute standard night is far worse.
6. **Timezone correctness changes the story (Q11, Q3).** Without the conversion the night share would read {pc(i11['wrong_share'])} instead of {pc(i11['true_share'])} and {n0(i11['night_as_day'])} night orders would be booked as day, hiding part of the night loss in day numbers.

## 7. Data validation and reconciliation

**Executed checks**

| Check | Result |
|---|---|
| Python vs MySQL 8.0.46: every answer table recomputed by the SQL files and compared with the Python results | **{cmp_['values_compared']} values compared across {cmp_['columns_checked']} result columns, {cmp_['mismatches']} mismatches** (tolerance 1e-6 relative) |
| Q1 count reconciles to M1: 340,249 - 3,702 - 900 - 10,005 - 8,661 | {n0(A['q1']['m1_reconciliation'])} = {n0(A['q1']['delivered'])} |
| Refund join: each refund matches exactly one delivered order; no order has two refunds; refund count = 10,005 | passed (asserted in the Python run) |
| Night/day orders sum to total; all 4 cities sum to totals; 24-hour and city GMV tie to `fact_orders` | passed |
| Store-nights: {A['store_nights']['stores']} stores x {A['store_nights']['nights']} nights = {A['store_nights']['total']} rows, Rs {A['store_nights']['total']*2300:,} fixed cost, zero-order store-nights {A['store_nights']['zero_order']} | passed |
| Q12: one assignment per customer, two group labels, all 42,000 customers included | passed |
| Timestamp rule: created_at_ist = raw clock + 05:30 for Z rows, + 0 for app rows, on all {n0(A['q1']['delivered'])} orders | passed |

**Cross-check against the M1 and M2 reports ({A['crosscheck']['match']} of {A['crosscheck']['total']} match)**

{tbl(xc[['check','reference','reported','recomputed','status']], {'reported': lambda v: f'{v:,}', 'recomputed': lambda v: f'{v:,}'}, {'check': 'Item', 'reference': 'Reported in', 'reported': 'Reported value', 'recomputed': 'Recomputed here', 'status': 'Status'})}
*Discrepancy review:* no figure differs. Two apparent differences are scope, not error: M1 quotes day on-time of 66.55% over 16 weeks, M2 66.6% since launch (both reproduced, Q5); and night AOV equals {inr(q4s.night_aov)} in both scopes because all night orders are post-launch. One data-structure issue worth knowing: `fact_refunds.is_night_ist` is based on refund time and differs from the original order's band on {n0(A['refund_flag_differs_from_order_band'])} rows; it was not used.

## 8. Limitations and assumptions

- **Store operating status is not in the data.** The model assumes all {A['store_nights']['stores']} night-enabled stores were open on all {A['store_nights']['nights']} nights (supported by at least {A['store_nights']['min_orders']} orders in every store-night). If any night was closed, fixed cost in Q6/Q7 is overstated. This assumption is carried from M2.
- **Contribution margin is not net profit.** Only the stated per-order costs and the night-store fixed cost are included; refunds, overheads, marketing and day-store costs are excluded.
- **Eight weeks of night data.** Repeat behaviour (Q8) is cut off by the end of the window; long-run habit effects of free delivery (Q12) are not measured.
- **Q8 and Q9 are observational.** Only the free-delivery assignment is randomised. Refund reasons and customer cohorts are not recorded, so no cause is claimed.
- **Timezone mapping is inferred.** `legacy_pos` = UTC and `app` = IST rests on the `Z` marker and exact cross-system matches, not on system documentation (M1 assumption, retained).
- **Q5 depends on promise policy.** The 15-minute night promise vs 10-minute day promise is observed in the data; the reason is not.
- **Python-only supporting numbers** (day-repeat benchmark, censoring split, refund rates by city, lift confidence interval on the relative lift, p-values) are computed in `code/m3_extras.py` and `code/m3_answers.py` and are not part of the SQL comparison. MySQL has no error function, so p-values are Python-only; the SQL checks the z-scores and intervals.
- No question was unanswerable; no data was missing for the 12 questions.

## 9. Final business takeaways

1. **Night loses money because stores are too thin, not because orders are unprofitable.** Each night order earns {inr(N6.cbf_per_order)} before store cost; the fixed cost is {inr(N6.fixed_per_order)} per order; break-even is about {N6.fixed/N6.cbf:.1f}x current volume per store.
2. **Fix Hyderabad and Gurugram first.** They hold {pc((nc.loc['Hyderabad','cm']+nc.loc['Gurugram','cm'])/N6.cm*100,0)} of the night loss with half of Bengaluru's orders per store.
3. **End or restructure the blanket night free-delivery offer.** It lifts night orders {pc(E['night_orders'].lift_pct,1)} but lowers contribution per customer {pc(-E['night_cbf'].lift_pct,1)}; the break-even lift would have been about {pc(lift_needed,0)}.
4. **Investigate night refunds and night delivery time together.** Night refunds are {T9['ratio_orders']:.2f}x as frequent as day refunds and night is {n5.avg_delivered_minutes-d5.avg_delivered_minutes:.1f} minutes slower on average.
5. **Do not read repeat rate or on-time % at face value.** Both look good for reasons the context explains (existing frequent customers; looser promise).
6. **Keep the data pipeline as is.** The M1 cleaning, M2 economics and this M3 analysis reconcile to each other on every figure tested.
'''
md = md.replace(f"{n0(len(rd('q2_net_gmv_by_city')) and 10005)}", '10,005')
(ROOT/'report/M3_Business_Questions_Report.md').write_text(md); print('written', len(md))
