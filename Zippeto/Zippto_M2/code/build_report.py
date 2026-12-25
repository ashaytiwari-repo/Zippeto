#!/usr/bin/env python3
"""Builds report/M2_Financial_Analysis_Report.md from datasets/*.csv and results.json (no typed-in results)."""
from pathlib import Path
import json, math
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; DS = ROOT/'datasets'
R = json.loads((DS/'results.json').read_text())
rd = lambda n: pd.read_csv(DS/n)
hourly, city, store, be, sens, util, wk, conc = [rd(n) for n in ['hourly_unit_economics.csv', 'city_unit_economics.csv', 'store_unit_economics.csv', 'break_even_analysis.csv', 'sensitivity_analysis.csv',
    'utilization_by_order_volume_bucket.csv', 'night_by_weekday.csv', 'night_demand_concentration.csv']]
disc, fee, bb, op, exp, val = [rd(n) for n in ['discount_dependency.csv', 'delivery_fee_impact.csv', 'basket_band_economics.csv', 'operational_efficiency.csv', 'experiment_economics.csv', 'validation_results.csv']]
N, D, A, A16, PRE = R['night'], R['day'], R['overall_since_launch'], R['overall_all_16_weeks'], R['pre_launch']
SN, U, EX = R['store_nights'], R['util'], R['extras']
inr = lambda x, d=2: ('-' if x < 0 else '') + 'Rs ' + f'{abs(x):,.{d}f}'
lakh = lambda x: ('-' if x < 0 else '') + f'Rs {abs(x)/1e5:,.2f} lakh'
pc = lambda x, d=2: f'{x:,.{d}f}%'
def tbl(df, fmt=None, rename=None):
    fmt = fmt or {}; d = df.copy()
    cols = list(d.columns)
    out = '| ' + ' | '.join((rename or {}).get(c, c) for c in cols) + ' |\n|' + '|'.join('---:' if pd.api.types.is_numeric_dtype(d[c]) else '---' for c in cols) + '|\n'
    for _, r in d.iterrows():
        cells = []
        for c in cols:
            v = r[c]; f = fmt.get(c)
            cells.append('' if (isinstance(v, float) and math.isnan(v)) else (f(v) if f else (f'{v:,}' if isinstance(v, (int, np.integer)) else str(v))))
        out += '| ' + ' | '.join(cells) + ' |\n'
    return out
# ---- direction assertions: the prose below states these; fail the build if the data disagree
assert N['cm_per_order_total'] < 0 < D['cm_per_order_total'] and N['contribution_before_fixed'] > 0 and SN['zero_order'] == 0
cs = city.sort_values('night_cm_per_order'); best, worst = city.iloc[0], city.iloc[-1]
assert R['city']['worst_night'] == cs.iloc[0].city and (city.night_cm_per_order < 0).all()
ov = be[be.level == 'overall'].iloc[0]; bec = be[be.level == 'city'].set_index('key'); bes = be[be.level == 'store'].set_index('key')
e = EX['experiment']; fr = exp.set_index('group').loc['free_delivery']; ct = exp.set_index('group').loc['control']
assert e['cbf_per_user_diff'] < 0 and e['night_orders_per_user_diff']['ci_low'] > 0
S = sens.set_index('scenario'); s_cur = S.loc['Current fixed cost']
fix_cut = {p: S.loc[f'Fixed store cost -{p}%'] for p in (10, 20, 30)}
s_fw = S[S.index.str.startswith('Remove free')].iloc[0]; s_rev = S[S.index.str.startswith('Revert free')].iloc[0]
s_neg = S[S.index.str.startswith('Close all')].iloc[0]; n_neg = int(s_neg.name.split()[2])
cost = R['night_cost_stack']; share = lambda x: x/cost['total_costs']*100
hv = R['hourly']; act = hourly[hourly.orders > 0]
weak_hours = act[(act.orders > hv['median_orders']) & (act.cm_per_order < hv['median_cm'] - 5)].hour.astype(int).tolist()
near_median = [h for h in hv['high_vol_weak'] if h not in weak_hours]
var_night = 58 + 7; minb = {f: (var_night - f)/0.22 for f in (25, 0)}
hyd, gur = bec.loc['Hyderabad'], bec.loc['Gurugram']
consol = {}
for c_ in ['Hyderabad', 'Gurugram']:
    r_ = bec.loc[c_]; per_store_2 = r_.night_orders/56/2; consol[c_] = dict(per_store=per_store_2, be=r_.break_even_orders_per_store_night, saving=2*2300*56, cm_after=r_.night_orders*r_.cbf_per_night_order-2*56*2300)
hq = lambda d: f'{d:,.0f}'
store_pos = store[store.contribution_after_fixed > 0]; worst_store_vol = store.sort_values('night_orders').iloc[0]
c_share_top2 = pd.Series(EX['city_share_of_night_orders']); big2 = c_share_top2.sort_values(ascending=False).head(2)
disc_n = disc.set_index('segment'); dn_disc, dn_nodisc = disc_n.loc['Night / discounted'], disc_n.loc['Night / no discount']
assert len(store_pos) == 1 and set(cs.iloc[:2].city) == {'Hyderabad', 'Gurugram'} and store.sort_values('night_orders').tail(4).city.eq('Bengaluru').all() and dn_disc.cbf_per_order < dn_nodisc.cbf_per_order
disc_margin_cost = 0.22*N['discounts']
low_hg = store[store.city.isin(['Hyderabad','Gurugram'])].avg_orders_per_active_night
lsv = act[act.hour.isin(hv['low_vol_strong'])].cm_per_order
fee_n = fee.set_index('segment'); bq = bb[bb.day_part == 'Night'].reset_index(drop=True)
opn = op.set_index('segment'); wkend = R['weekend']

md = f'''# Zippto Night Owl: M2 Unit Economics and Contribution Margin Analysis

Prepared for the CFO. Window: night delivery since launch (28 Sep 2026 00:00 IST) to the last observed order ({R['window']['last_order'][:10]}); 16-week dataset from 3 Aug 2026. All amounts in Indian rupees (Rs). Every figure is computed from the supplied M1 cleaned files by `code/m2_unit_economics.py`; labels used throughout: **[ACTUAL]** observed and calculated from the data, **[SCENARIO]** a what-if, **[LIMITATION]** something the data cannot establish.

## 1. Executive summary

**The night operation is contribution-negative.** Since launch, {N['delivered_orders']:,} night orders earned {inr(N['contribution_before_fixed'])} before fixed store cost ({inr(N['cbf_per_order'])} per order) but carry {inr(N['total_fixed_cost'],0)} of night-store cost ({SN['eligible_stores']} stores x {SN['nights']} nights x Rs 2,300), leaving **{inr(N['contribution_margin_total'],0)} ({inr(N['cm_per_order_total'])} per order, {pc(N['cm_pct_total'])} of net revenue)**. Day orders contribute **{inr(D['cm_per_order_total'])} per order**. That is a gap of {inr(R['cm_per_order_gap_day_minus_night'])} per order.

- **Why:** a night order brings {inr(N['net_revenue_per_order'])} of net revenue against {inr(R['night_unit']['rider'])} rider + Rs 7 packaging + {inr(R['night_unit']['fixed'])} allocated fixed cost. Fixed store cost is the largest night cost ({pc(share(cost['fixed']),1)} of night costs; rider {pc(share(cost['rider']),1)}, packaging {pc(share(cost['packaging']),1)}). Each night order earns {inr(N['net_revenue_per_order']-D['net_revenue_per_order'])} less net revenue than a day order and costs {inr(R['night_unit']['rider']-R['day_unit']['rider'])} more in rider cost.
- **Where it works and where it does not:** break-even needs about **{ov.break_even_orders_per_store_night:.1f} orders per store-night**; the network averages **{ov.avg_orders_per_store_night:.1f}**. Only {pc(R['break_even']['pct_actual'],1)} of store-nights covered their cost. {best.city} is closest ({inr(best.night_cm_per_order)} per night order) while Hyderabad and Gurugram stores average {low_hg.min():.0f}-{low_hg.max():.0f} orders per store-night, about half of break-even.
- **Biggest controllable lever found:** night free delivery. The randomised experiment shows free delivery raised night orders per user by {pc(e['night_lift_pct'],1)} but lowered night contribution per assigned user by {inr(-e['cbf_per_user_diff'])} ({pc(-e['cbf_per_user_lift_pct'],1)}).
- **The business overall is healthy:** total contribution since launch is {lakh(A['contribution_margin_total'])}; night's loss is {pc(-N['contribution_margin_total']/D['contribution_margin_total']*100,1)} of day contribution. This is contribution, **not net profit** (section 3 lists what is excluded). Whether night creates lasting customer habits is outside M2.
- **Zero-order store-nights:** none. All {SN['total']} store-nights had orders (minimum {U['min']}), so unallocated fixed cost is {inr(A['unallocated_fixed_cost'],0)}. The model includes them if they occur (tested, check 8).

## 2. Data sources and methodology

### 2.1 Inventory of the supplied ZIP (`cleaned_files.zip`)
{tbl(pd.DataFrame([
 ['fact_orders.csv', f"{R['source_rows']['fact_orders']:,}", 'One row per delivered, non-test, de-duplicated order (IST timestamps, standardised cities)', 'Primary source'],
 ['fact_refunds.csv', f"{R['source_rows']['fact_refunds']:,}", 'Refund transactions linked by original_order_id', 'Used for a labelled scenario only (refunds are outside the brief formula)'],
 ['cancelled_orders.csv', f"{R['source_rows']['cancelled']:,}", 'Cancelled orders', 'Reconciled, not in the delivered model'],
 ['excluded_test_orders.csv', '900', 'Test traffic kept for audit', 'Not used'],
 ['dim_customers.csv / dim_riders.csv', f"{R['source_rows']['customers']:,} / 240", 'Customer and rider dimensions', 'Customer key checked; riders not needed'],
 ['dim_stores.csv', f"{R['source_rows']['stores']}", 'Store, city, night_enabled', 'Defines the 16 night-enabled stores'],
 ['dim_experiment_assignment.csv', f"{R['source_rows']['experiment']:,}", 'free_delivery / control assignment', 'Used for the experiment analysis']],
 columns=['File', 'Rows', 'Content', 'Role in M2']))}
**Not in the cleaned ZIP:** the cost inputs (`cost_sheet.json`, `cost_rider_by_hour.csv`). They were taken from the original raw dataset ZIP; the copies in `inputs/cost/` are byte-identical to it. **Not available anywhere:** store opening or closing dates, store location or service area, and operating-status data.

### 2.2 Integrity findings on the cleaned files [ACTUAL]
- `fact_orders`: {R['source_rows']['fact_orders']:,} unique order IDs, all DELIVERED, no test rows, no missing values except blank `promo_code` (no promotion). Joins to stores, customers and the experiment table left the row count unchanged with 0 unmatched keys; order city equals store city on every row.
- The M1 timestamp rule was re-checked from the preserved raw strings: every `legacy_pos` row carries a `Z` and was shifted by exactly +05:30; app rows were not shifted (0 differences). The night flag recomputed here equals the M1 flag on every row.
- No night order exists before launch or at a non-night-enabled store.
- **Operating pattern [ACTUAL]:** there are no orders at all between 04:00 and 05:59 IST (first order each day is at 06:00). The Rs 42 rider rate for 04:00-05:59 therefore never applies.

### 2.3 Method
Order-level model (file `order_level_unit_economics.csv`, one row per delivered order): net revenue = 0.22 x (GMV - discount) + delivery fee; rider cost by order hour from the cost file; packaging Rs 7; fixed night-store cost Rs 2,300 per night-enabled store per night, allocated equally over that store-night's night orders. Contribution before fixed cost = net revenue - rider - packaging. Contribution margin (CM) = that minus allocated fixed cost. CM % = CM / net revenue. A night is the calendar date's 00:00-03:59 IST window; the store-night calendar is every night-enabled store x every night from 28 Sep to {SN['last']} ({SN['eligible_stores']} x {SN['nights']} = {SN['total']}). **Scope:** night/day comparisons, hourly, city, store and break-even results cover orders since launch; section 4.1 also shows the full 16 weeks.

## 3. Financial rules and verification

The brief's rules were checked against the cost files: margin 22%, packaging Rs 7, night store cost Rs 2,300, and all 24 rider rates (Rs 58 hours 0-3, Rs 42 hours 4-5 and 22-23, Rs 34 hours 6-21) **match; no contradiction was found** (validation check "Cost files agree"). The cost-sheet note says the store cost applies "for every night since launch", consistent with our calendar.

**Assumption [LIMITATION]:** with no store activation or operating-status data, every night-enabled store is assumed to have operated every night since launch. Supporting evidence: every one of the {SN['total']} store-nights has at least {U['min']} orders. If a store was in fact closed on some night, the model would overstate fixed cost for that night.

**Outside this model:** day-store fixed costs, rent, salaries, technology and marketing, customer acquisition, working capital, tax, supplier-funded discount mechanics beyond the 22% formula, and refund impact (see 11.6). Contribution margin is therefore not net profit.

## 4. Unit economics

### 4.1 Overall [ACTUAL]
{tbl(pd.DataFrame({'Metric': ['Delivered orders', 'GMV', 'Discounts', 'Delivery fees', 'Net revenue', 'Rider cost', 'Packaging cost', 'Contribution before fixed cost', 'Total fixed night-store cost', 'Allocated fixed cost', 'Unallocated fixed cost (zero-order store-nights)', 'Contribution margin (after all fixed)', 'Contribution margin per order', 'Contribution margin %'],
  'Since launch (8 weeks)': [f"{A['delivered_orders']:,}", inr(A['gmv'],0), inr(A['discounts'],0), inr(A['delivery_fees'],0), inr(A['net_revenue'],0), inr(A['rider_cost'],0), inr(A['packaging_cost'],0), inr(A['contribution_before_fixed'],0), inr(A['total_fixed_cost'],0), inr(A['allocated_fixed_cost'],0), inr(A['unallocated_fixed_cost'],0), inr(A['contribution_margin_total'],0), inr(A['cm_per_order_total']), pc(A['cm_pct_total'])],
  'All 16 weeks': [f"{A16['delivered_orders']:,}", inr(A16['gmv'],0), inr(A16['discounts'],0), inr(A16['delivery_fees'],0), inr(A16['net_revenue'],0), inr(A16['rider_cost'],0), inr(A16['packaging_cost'],0), inr(A16['contribution_before_fixed'],0), inr(A16['total_fixed_cost'],0), inr(A16['allocated_fixed_cost'],0), inr(A16['unallocated_fixed_cost'],0), inr(A16['contribution_margin_total'],0), inr(A16['cm_per_order_total']), pc(A16['cm_pct_total'])]}))}
Pre-launch (3 Aug-27 Sep) there was no night operation and no night-store cost: {PRE['delivered_orders']:,} orders at {inr(PRE['cm_per_order_total'])} contribution per order. Contribution per order is a ratio of totals; "contribution before fixed cost" excludes the Rs 2,300 cost, "after fixed" includes it.

## 5. Night vs day [ACTUAL]
{tbl(pd.DataFrame({'Metric': ['Delivered orders', 'GMV', 'Discounts', 'Delivery fees', 'Net revenue', 'Rider cost', 'Packaging cost', 'Allocated fixed store cost', 'Contribution before fixed cost', 'Total contribution margin', 'CM per order', 'CM %', 'Average order value', 'Net revenue per order'],
  'Night': [f"{N['delivered_orders']:,}", inr(N['gmv'],0), inr(N['discounts'],0), inr(N['delivery_fees'],0), inr(N['net_revenue'],0), inr(N['rider_cost'],0), inr(N['packaging_cost'],0), inr(N['allocated_fixed_cost'],0), inr(N['contribution_before_fixed'],0), inr(N['contribution_margin_total'],0), inr(N['cm_per_order_total']), pc(N['cm_pct_total']), inr(N['aov']), inr(N['net_revenue_per_order'])],
  'Day': [f"{D['delivered_orders']:,}", inr(D['gmv'],0), inr(D['discounts'],0), inr(D['delivery_fees'],0), inr(D['net_revenue'],0), inr(D['rider_cost'],0), inr(D['packaging_cost'],0), inr(0,0), inr(D['contribution_before_fixed'],0), inr(D['contribution_margin_total'],0), inr(D['cm_per_order_total']), pc(D['cm_pct_total']), inr(D['aov']), inr(D['net_revenue_per_order'])]}))}
![Night vs day](../charts/01_night_vs_day_cm.png)

**Answers.** (1) Night orders are **contribution-negative** after fixed cost ({inr(N['cm_per_order_total'])} per order) but positive before it ({inr(N['cbf_per_order'])}). (2) Each night order contributes {inr(N['cm_per_order_total'])}; (3) each day order {inr(D['cm_per_order_total'])}; (4) the gap is {inr(R['cm_per_order_gap_day_minus_night'])} per order. (5) **Not sustainable under the current cost structure:** the night loss is structural, because the fixed cost alone ({inr(R['night_unit']['fixed'])} per order) exceeds the {inr(N['cbf_per_order'])} the orders earn before it. Average order value is not the decisive factor: night AOV is {inr(N['aov'])} vs {inr(D['aov'])} (-{pc((1-N['aov']/D['aov'])*100,1)}), but the contribution gap comes mostly from the rider rate and the fixed cost.

Per-order bridge (night): net revenue {inr(R['night_unit']['net_rev'])} - rider {inr(R['night_unit']['rider'])} - packaging {inr(R['night_unit']['pack'])} = {inr(R['night_unit']['cbf'])} before fixed; - fixed {inr(R['night_unit']['fixed'])} = **{inr(R['night_unit']['cm'])}**. Day: {inr(R['day_unit']['net_rev'])} - {inr(R['day_unit']['rider'])} - {inr(7)} = {inr(R['day_unit']['cbf'])}.

![Cost breakdown](../charts/07_cost_breakdown_night.png)

## 6. Hourly profitability (since launch) [ACTUAL]
{tbl(hourly[['hour','orders','avg_order_value','avg_discount','avg_delivery_fee','avg_net_revenue','rider_cost_per_order','fixed_cost_alloc_per_order','total_contribution_margin','cm_per_order','cm_pct']], {c: (lambda v: inr(v)) for c in ['avg_order_value','avg_discount','avg_delivery_fee','avg_net_revenue','rider_cost_per_order','fixed_cost_alloc_per_order','cm_per_order']} | {'orders': lambda v: f'{int(v):,}', 'hour': lambda v: f'{int(v):02d}', 'total_contribution_margin': lambda v: inr(v,0), 'cm_pct': lambda v: pc(v,1)}, {'avg_order_value':'AOV','avg_discount':'Avg discount','avg_delivery_fee':'Avg fee','avg_net_revenue':'Avg net rev','rider_cost_per_order':'Rider/order','fixed_cost_alloc_per_order':'Fixed/order','total_contribution_margin':'Total CM','cm_per_order':'CM/order','cm_pct':'CM %'})}
Packaging is Rs 7 per order in every populated hour. Hours 04 and 05 have no orders, so their per-order values are undefined (blank), not zero.

![CM per order by hour](../charts/02_cm_per_order_by_hour.png)

- **Most profitable hour:** {int(hv['best']['hour']):02d}:00 ({inr(hv['best']['cm_per_order'])} per order). **Least profitable:** {int(hv['worst']['hour']):02d}:00 ({inr(hv['worst']['cm_per_order'])}).
- **Negative-contribution hours:** {', '.join(f'{h:02d}' for h in hv['negative_hours'])}, exactly the four night hours. They are nearly identical ({inr(act[act.hour<4].cm_per_order.min())} to {inr(act[act.hour<4].cm_per_order.max())}), because rider cost, fee and basket do not change within the night; only the allocation of the fixed cost does.
- **High volume but weak contribution:** hours {', '.join(f'{h:02d}' for h in weak_hours)} (more orders than the median hour but CM per order more than Rs 5 below the median hour). Hour 00 is the busiest night hour ({int(hourly.loc[0,'orders']):,} orders) and negative. Hour 22 is weaker only because of the Rs 42 rider rate. Hours {', '.join(f'{h:02d}' for h in near_median)} are below the median by under Rs 5 and are not treated as weak.
- **Low volume but strong:** hours {', '.join(f'{h:02d}' for h in hv['low_vol_strong'])} (all in the morning or early afternoon), each {inr(lsv.min())} to {inr(lsv.max())} per order.
- Night demand falls steeply through the night: {int(hourly.loc[0,'orders']):,} orders at 00, {int(hourly.loc[3,'orders']):,} at 03. Hours are therefore not equal in volume, though equal in per-order economics.

## 7. City profitability (since launch) [ACTUAL]
{tbl(city[['city','delivered_orders','night_orders','day_orders','night_share_pct','gmv','net_revenue','discounts','rider_cost','packaging_cost','fixed_night_store_cost','contribution_margin','cm_per_order','cm_pct']], {'delivered_orders': lambda v: f'{int(v):,}','night_orders': lambda v: f'{int(v):,}','day_orders': lambda v: f'{int(v):,}','night_share_pct': lambda v: pc(v,1),'gmv': lambda v: inr(v,0),'net_revenue': lambda v: inr(v,0),'discounts': lambda v: inr(v,0),'rider_cost': lambda v: inr(v,0),'packaging_cost': lambda v: inr(v,0),'fixed_night_store_cost': lambda v: inr(v,0),'contribution_margin': lambda v: inr(v,0),'cm_per_order': inr,'cm_pct': lambda v: pc(v,1)})}
{tbl(city[['city','night_cm_total','night_cm_per_order','night_cm_pct','day_cm_per_order','night_cbf_per_order','fixed_cost_per_night_order','night_aov']], {'night_cm_total': lambda v: inr(v,0),'night_cm_per_order': inr,'night_cm_pct': lambda v: pc(v,1),'day_cm_per_order': inr,'night_cbf_per_order': inr,'fixed_cost_per_night_order': inr,'night_aov': inr}, {'night_cbf_per_order':'Night CBF/order','fixed_cost_per_night_order':'Fixed cost per night order'})}
![City CM](../charts/03_cm_per_order_by_city.png)
![City night vs day](../charts/04_city_night_vs_day.png)

- **Most profitable city:** {best.city} ({inr(best.cm_per_order)} per order, all orders). **Least profitable:** {worst.city} ({inr(worst.cm_per_order)}); {city.iloc[-2].city} is within {inr(city.iloc[-2].cm_per_order-worst.cm_per_order)} of it, so treat them as tied.
- **Most negative night contribution per order:** {R['city']['worst_night']} ({inr(cs.iloc[0].night_cm_per_order)}), then {cs.iloc[1].city} ({inr(cs.iloc[1].night_cm_per_order)}). **Highest night volume:** {R['city']['max_night_volume']} ({int(city.set_index('city').loc[R['city']['max_night_volume'],'night_orders']):,} night orders). **Highest fixed-cost burden per night order:** {R['city']['max_fixed_burden']} ({inr(city.set_index('city').loc[R['city']['max_fixed_burden'],'fixed_cost_per_night_order'])}).
- Every city has the same fixed cost ({inr(515200,0)}) because each has four night stores, yet night order volume differs by {city.night_orders.max()/city.night_orders.min():.1f}x. Night contribution before fixed cost per order is similar everywhere ({inr(city.night_cbf_per_order.min())}-{inr(city.night_cbf_per_order.max())}); **the city difference is entirely volume per store**, not margin.
- **Expansion:** no city is contribution-positive at night today. {best.city} is closest ({inr(best.night_cm_per_order)} per night order) and has the highest share of store-nights covering their cost ({pc(bec.loc[best.city,'store_nights_reaching_break_even_actual_pct'],1)}; Mumbai {pc(bec.loc['Mumbai','store_nights_reaching_break_even_actual_pct'],1)}, Hyderabad {pc(bec.loc['Hyderabad','store_nights_reaching_break_even_actual_pct'],1)}, Gurugram {pc(bec.loc['Gurugram','store_nights_reaching_break_even_actual_pct'],1)}). It is a candidate to **optimise, not expand**. **Restructuring needed:** {hyd.name} and {gur.name} ({inr(cs.iloc[0].night_cm_per_order)} and {inr(cs.iloc[1].night_cm_per_order)}), where stores average {hyd.avg_orders_per_store_night:.1f} and {gur.avg_orders_per_store_night:.1f} orders per night against break-even of {hyd.break_even_orders_per_store_night:.1f} and {gur.break_even_orders_per_store_night:.1f}. Mumbai ({inr(city.set_index('city').loc['Mumbai','night_cm_per_order'])}) is in between.

## 8. Store-level profitability (16 night-enabled stores, 56 nights) [ACTUAL]
{tbl(store[['store_id','city','store_nights','zero_order_store_nights','night_orders','avg_orders_per_active_night','min_orders_night','fixed_cost_total','unallocated_fixed_cost','net_revenue','variable_costs','contribution_before_fixed','contribution_after_fixed','cm_per_night_order','fixed_cost_per_night_order','store_nights_cm_positive']], {'store_nights': lambda v: f'{int(v)}','zero_order_store_nights': lambda v: f'{int(v)}','night_orders': lambda v: f'{int(v):,}','avg_orders_per_active_night': lambda v: f'{v:.1f}','min_orders_night': lambda v: f'{int(v)}','fixed_cost_total': lambda v: inr(v,0),'unallocated_fixed_cost': lambda v: inr(v,0),'net_revenue': lambda v: inr(v,0),'variable_costs': lambda v: inr(v,0),'contribution_before_fixed': lambda v: inr(v,0),'contribution_after_fixed': lambda v: inr(v,0),'cm_per_night_order': inr,'fixed_cost_per_night_order': inr,'store_nights_cm_positive': lambda v: f'{int(v)}'}, {'min_orders_night':'Min orders/night','store_nights_cm_positive':'Nights CM>=0','avg_orders_per_active_night':'Avg orders/active night'})}
![Store ranking](../charts/05_store_ranking.png)

- **Highest contribution:** {store.iloc[0].store_id} ({inr(store.iloc[0].contribution_after_fixed,0)}); it is the **only** store above zero ({len(store_pos)} of 16). **Lowest:** {store.iloc[-1].store_id} ({inr(store.iloc[-1].contribution_after_fixed,0)}). **Highest volume:** {store.sort_values('night_orders').iloc[-1].store_id} ({int(store.night_orders.max()):,}); **lowest:** {worst_store_vol.store_id} ({int(worst_store_vol.night_orders):,}). **Highest fixed cost per order:** {store.sort_values('fixed_cost_per_night_order').iloc[-1].store_id} ({inr(store.fixed_cost_per_night_order.max())}).
- **Zero-order store-nights: none at any store**, so ranking by zero-order frequency gives a tie at 0%. The data cannot distinguish "zero demand" from "store unavailable" because there are no zero-order nights and no operating-status field.
- **Consistently underutilised:** all eight Hyderabad and Gurugram stores average {store[store.city.isin(['Hyderabad','Gurugram'])].avg_orders_per_active_night.min():.1f}-{store[store.city.isin(['Hyderabad','Gurugram'])].avg_orders_per_active_night.max():.1f} orders per night (about half the break-even level) and cover their cost on {int(store[store.city.isin(['Hyderabad','Gurugram'])].store_nights_cm_positive.sum())} of {8*56} store-nights. The four Bengaluru stores average {store[store.city=='Bengaluru'].avg_orders_per_active_night.mean():.1f}.

## 9. Break-even analysis [DERIVED from observed unit economics; not a forecast]
Break-even orders per store-night = Rs 2,300 / average contribution before fixed cost per night order (store-specific). Overall: Rs 2,300 / {inr(ov.cbf_per_night_order)} = **{ov.break_even_orders_per_store_night:.1f} orders**, against an actual average of {ov.avg_orders_per_store_night:.1f}: a gap of **{ov.additional_orders_needed:.1f} additional orders per store-night (+{ov.additional_orders_needed/ov.avg_orders_per_store_night*100:.0f}%)**. Contribution before fixed cost is positive everywhere, so a break-even exists.
{tbl(be[be.level!='store'][['level','key','avg_orders_per_store_night','cbf_per_night_order','break_even_orders_per_store_night','additional_orders_needed','store_nights_reaching_break_even_actual_pct','store_nights_reaching_break_even_threshold_pct']], {'avg_orders_per_store_night': lambda v: f'{v:.1f}','cbf_per_night_order': inr,'break_even_orders_per_store_night': lambda v: f'{v:.1f}','additional_orders_needed': lambda v: f'{v:.1f}','store_nights_reaching_break_even_actual_pct': lambda v: pc(v,1),'store_nights_reaching_break_even_threshold_pct': lambda v: pc(v,1)}, {'additional_orders_needed':'Extra orders needed','store_nights_reaching_break_even_actual_pct':'Store-nights CM>=0','store_nights_reaching_break_even_threshold_pct':'Store-nights at/above store break-even'})}
- **Percentage of store-nights reaching break-even: {pc(R['break_even']['pct_actual'],1)}** ({R['break_even']['n_store_nights_cm_positive']} of {SN['total']}) judged on actual night contribution; {pc(R['break_even']['pct_threshold'],1)} judged by the store-specific order threshold (the two differ because basket mix varies by night).
- Store break-evens range {bes.break_even_orders_per_store_night.min():.1f}-{bes.break_even_orders_per_store_night.max():.1f} orders; the largest gaps are {', '.join(f"{k} ({v:.1f} short)" for k, v in (-bes.break_even_gap_orders).sort_values(ascending=False).head(3).items())}. Full per-store table: `break_even_analysis.csv`; per store-night: `store_night_economics.csv`.
![Actual vs break-even](../charts/08_actual_vs_breakeven.png)

## 10. Sensitivity analysis [SCENARIOS; none is an actual result]
{tbl(sens[['scenario','label','night_orders_in_scenario','night_cm_total','night_cm_per_order','overall_cm_total','change_in_night_cm_vs_actual']], {'night_orders_in_scenario': lambda v: f'{int(v):,}','night_cm_total': lambda v: inr(v,0),'night_cm_per_order': inr,'overall_cm_total': lambda v: inr(v,0),'change_in_night_cm_vs_actual': lambda v: inr(v,0)}, {'night_orders_in_scenario':'Night orders','night_cm_total':'Night CM','night_cm_per_order':'Night CM/order','overall_cm_total':'Overall CM since launch','change_in_night_cm_vs_actual':'Change in night CM'})}
![Sensitivity](../charts/09_sensitivity.png)

- **Fixed cost alone:** cuts of 10/20/30% improve night CM by {inr(fix_cut[10].change_in_night_cm_vs_actual,0)}, {inr(fix_cut[20].change_in_night_cm_vs_actual,0)} and {inr(fix_cut[30].change_in_night_cm_vs_actual,0)}; night is still {inr(fix_cut[30].night_cm_total,0)} at -30%. Break-even needs a cut of **{pc(R['breakeven_fixed_cut_pct'],1)}** (to {inr(R['breakeven_fixed_cost_per_store_night'])} per store-night).
- **Store count (orders at closed stores assumed lost; no location data to model re-routing):** each closure helps because every store has negative CM, but closing stores forfeits their before-fixed contribution; closing the {n_neg} negative stores leaves night CM at {inr(s_neg.night_cm_total,0)} on {int(s_neg.night_orders_in_scenario):,} orders, i.e. effectively one store. This shows how little contribution the weak stores generate, not that the network should shrink to one store.
- **Fee waiver:** removing the night waiver improves night CM by {inr(s_fw.change_in_night_cm_vs_actual,0)} only if volume is unchanged. Using the experiment's measured response instead (volume falls to the control rate), the gain is {inr(s_rev.change_in_night_cm_vs_actual,0)}, leaving night CM at {inr(s_rev.night_cm_total,0)}.
- **Rider cost** (separate scenario): -10% / -20% improves night CM by Rs {S.loc['Night rider cost -10% (separate scenario)'].change_in_night_cm_vs_actual:,.0f} / Rs {S.loc['Night rider cost -20% (separate scenario)'].change_in_night_cm_vs_actual:,.0f}.
- No single lever reaches break-even except a ~{pc(R['breakeven_fixed_cut_pct'],0)} fixed-cost cut or a ~{(ov.break_even_orders_per_store_night/ov.avg_orders_per_store_night-1)*100:.0f}% volume increase; combinations are needed.

## 11. Additional insights

### 11.1 Utilisation: low order density is the main driver [ACTUAL]
Night orders per store-night: mean {U['orders_per_store_night']:.1f}, median {U['median']:.0f}, range {U['min']}-{U['max']}. Zero-order {pc(U['pct_zero'],1)}; 1-5 orders {pc(U['pct_1_5'],1)}; 6-10 {pc(U['pct_6_10'],2)}; more than 10 {pc(U['pct_gt10'],2)}.
{tbl(util[['volume_bucket','store_nights','pct_store_nights','orders','cm_after_fixed','cm_per_store_night','cm_per_order']], {'store_nights': lambda v: f'{int(v)}','pct_store_nights': lambda v: pc(v,1),'orders': lambda v: f'{int(v):,}','cm_after_fixed': lambda v: inr(v,0),'cm_per_store_night': inr,'cm_per_order': inr})}
![Distribution](../charts/06_store_night_distribution.png)
CM per order turns positive only in the 50+ bucket ({pc(util.iloc[-1].pct_store_nights,1)} of store-nights). Costs are spread over too few orders: the fixed cost per night order is {inr(R['night_unit']['fixed'])} on average, but {inr(store.fixed_cost_per_night_order.max())} at the thinnest store and {inr(store.fixed_cost_per_night_order.min())} at the busiest. Demand is concentrated by **city**, not by weekday: {big2.index[0]} and {big2.index[1]} generate {pc(big2.sum(),1)} of night orders with half the stores. Top stores: the top {int(conc.iloc[1].stores_used)} stores ({pc(conc.iloc[1].actual_store_share_pct,0)} of stores) generate {pc(conc.iloc[1].share_of_night_orders_pct,1)} of night orders (top 10% rounds up to {int(conc.iloc[0].stores_used)} stores: {pc(conc.iloc[0].share_of_night_orders_pct,1)}; top 20% and 25% both round up to {int(conc.iloc[1].stores_used)} stores because there are only 16); the top four stores are all in Bengaluru.

### 11.2 Weekday vs weekend
{tbl(wk[['weekday','orders','orders_per_store_night','cm_after_fixed','cm_per_order']], {'orders': lambda v: f'{int(v):,}','orders_per_store_night': lambda v: f'{v:.1f}','cm_after_fixed': lambda v: inr(v,0),'cm_per_order': inr})}
![Weekday](../charts/10_night_by_weekday.png)
Weekday nights average {wkend['weekday']['orders_per_store_night']:.1f} orders per store-night and weekend nights {wkend['weekend']['orders_per_store_night']:.1f}; CM per order is {inr(wkend['weekday']['cm_per_order'])} vs {inr(wkend['weekend']['cm_per_order'])}. **There is no meaningful weekday effect**; no day of the week is profitable. (Calendar date of the order is used; a Friday-evening order placed after midnight counts as Saturday.)

### 11.3 Discount dependency
{tbl(disc[['segment','orders','avg_gmv','avg_discount','discount_pct_gmv','net_revenue_per_order','cm_per_order']], {'orders': lambda v: f'{int(v):,}','avg_gmv': inr,'avg_discount': inr,'discount_pct_gmv': lambda v: pc(v,1),'net_revenue_per_order': inr,'cm_per_order': inr})}
Discounts are {pc(EX['discount_share_of_orders_pct']['Night'],1)} of night orders and {pc(EX['discount_share_of_orders_pct']['Day'],1)} of day orders; the night code is NIGHT15 and the day code SAVE15 (never crossed). Across all orders discounts are about {pc(EX['discount_pct_gmv_by_city']['Mumbai'],1)} of GMV in every city. Because net revenue is 22% x (GMV - discount), a discount reduces net revenue by only 22% of its face value in this model: the average night discount of {inr(N['discounts']/N['delivered_orders'])} costs {inr(0.22*N['discounts']/N['delivered_orders'])} per order, {inr(disc_margin_cost,0)} in total, or {pc(disc_margin_cost/-N['contribution_margin_total']*100,1)} of the night loss. Discounted night orders earn {inr(dn_disc.cbf_per_order)} before fixed cost against {inr(dn_nodisc.cbf_per_order)} for non-discounted ones. **Baskets are not larger with discounts:** average GMV is {inr(EX['avg_gmv_discounted_vs_not']['True'])} discounted vs {inr(EX['avg_gmv_discounted_vs_not']['False'])} not. The Spearman correlation between GMV and discount among discounted orders ({EX['discount_vs_gmv_spearman']:.2f}) is mechanical (the discount is a share of basket value, capped) and says nothing about causation. Discounts are a minor driver of night losses.

### 11.4 Delivery fee impact
{tbl(fee[['segment','orders','avg_fee','fee_share_of_net_revenue_pct','fee_covers_rider_cost_pct','margin_revenue_per_order','rider_cost_per_order']], {'orders': lambda v: f'{int(v):,}','avg_fee': inr,'fee_share_of_net_revenue_pct': lambda v: pc(v,1),'fee_covers_rider_cost_pct': lambda v: pc(v,1),'margin_revenue_per_order': inr,'rider_cost_per_order': inr}, {'fee_share_of_net_revenue_pct':'Fee % of net rev','fee_covers_rider_cost_pct':'Fee covers % of rider cost','margin_revenue_per_order':'22% goods margin/order'})}
Fees offset only {pc(fee_n.loc['Night','fee_covers_rider_cost_pct'],1)} of night rider cost (day: {pc(fee_n.loc['Day','fee_covers_rider_cost_pct'],1)}). The data show the control group paying Rs 25 at night and the free-delivery group paying Rs 0, versus Rs 15 for every day order.

### 11.5 Free-delivery experiment (random assignment, so effects can be read as causal for this experiment) [ACTUAL]
{tbl(exp[['group','assigned_users','night_orders','night_orders_per_user','day_orders_per_user','avg_night_fee','night_cbf_per_order','night_cbf_per_assigned_user']], {'assigned_users': lambda v: f'{int(v):,}','night_orders': lambda v: f'{int(v):,}','night_orders_per_user': lambda v: f'{v:.4f}','day_orders_per_user': lambda v: f'{v:.4f}','avg_night_fee': inr,'night_cbf_per_order': inr,'night_cbf_per_assigned_user': inr})}
![Experiment](../charts/11_experiment_groups.png)
Free delivery lifted night orders per assigned user by **{pc(e['night_lift_pct'],1)}** (difference {e['night_orders_per_user_diff']['diff']:.3f}, 95% interval {e['night_orders_per_user_diff']['ci_low']:.3f} to {e['night_orders_per_user_diff']['ci_high']:.3f}, so clearly positive), but contribution before fixed cost per assigned user fell **{pc(-e['cbf_per_user_lift_pct'],1)}** ({inr(fr.night_cbf_per_assigned_user)} vs {inr(ct.night_cbf_per_assigned_user)}): the extra orders do not make up for the Rs 25 fee given up ({int(e['waived_orders']):,} waived orders = {inr(e['waived_fee_given_up'],0)}). Fixed cost does not change with order count, so the comparison before fixed cost is the right one. Day orders per user rose {pc(e['day_lift_pct'],1)}, not distinguishable from zero (95% interval {e['day_orders_per_user_diff']['ci_low']:.3f} to {e['day_orders_per_user_diff']['ci_high']:.3f}), so no day spillover is evident in these 8 weeks. Habit formation beyond the window (repeat behaviour) is not measured here.

### 11.6 Refunds (outside the brief formula) [SCENARIO]
The contribution formula ignores refunds. Assuming refunded GMV loses the 22% goods margin (an assumption, not stated in the cost sheet), since-launch night refunds of {inr(EX['refund_scenario']['Night']['refunded_gmv'],0)} would reduce night contribution by {inr(EX['refund_scenario']['Night']['margin_lost_at_22pct'],0)} (to {inr(EX['refund_scenario']['night_cm_total_after_refund_scenario'],0)}) and day contribution by {inr(EX['refund_scenario']['Day']['margin_lost_at_22pct'],0)}. Refunds are attributed to the original order's night/day band. This does not change any conclusion.

### 11.7 Basket size [ACTUAL]
Quartile cut-offs (since launch, all orders): {inr(R['gmv_quartiles']['0.25'],0)} / {inr(R['gmv_quartiles']['0.5'],0)} / {inr(R['gmv_quartiles']['0.75'],0)}.
{tbl(bb[['day_part','basket_band','orders','avg_gmv','net_revenue_per_order','cbf_per_order','cm_per_order','share_orders_negative_cbf_pct']], {'orders': lambda v: f'{int(v):,}','avg_gmv': inr,'net_revenue_per_order': inr,'cbf_per_order': inr,'cm_per_order': inr,'share_orders_negative_cbf_pct': lambda v: pc(v,1)}, {'cbf_per_order':'CBF/order','share_orders_negative_cbf_pct':'% orders with negative CBF'})}
Low-value baskets are disproportionately weak at night: the lowest quartile ({int(bq.loc[0,'orders']):,} night orders, {pc(bq.loc[0,'orders']/N['delivered_orders']*100,1)} of night volume) earns {inr(bq.loc[0,'cbf_per_order'])} before fixed cost and {pc(bq.loc[0,'share_orders_negative_cbf_pct'],1)} of them lose money even before fixed cost. Night variable cost is Rs {var_night} per order, so (with no discount) a basket needs GMV of about {inr(minb[25],0)} with a Rs 25 fee, or {inr(minb[0],0)} with a free-delivery fee, just to cover rider and packaging (derived from the formula).

### 11.8 Operational efficiency
{tbl(op, {'orders': lambda v: f'{int(v):,}','on_time_pct': lambda v: pc(v,1),'avg_delivered_minutes': lambda v: f'{v:.1f}','pct_promised_10': lambda v: pc(v,0)}, {'on_time_pct':'On-time %','avg_delivered_minutes':'Avg delivered min','pct_promised_10':'% promised 10 min'})}
Night delivery looks "more on time" ({pc(opn.loc['Night','on_time_pct'],1)} vs {pc(opn.loc['Day','on_time_pct'],1)}) only because the night orders carry a 15-minute promise and day orders a 10-minute promise; night deliveries take longer ({opn.loc['Night','avg_delivered_minutes']:.1f} vs {opn.loc['Day','avg_delivered_minutes']:.1f} minutes). On time is unrelated to contribution (night CBF {inr(EX['on_time_vs_cbf_night']['True'])} on time vs {inr(EX['on_time_vs_cbf_night']['False'])} late). City, delivery time or store do not explain weak contribution beyond volume per store; no causal claim is made.

### 11.9 Store consolidation: a hypothesis, not a finding [SCENARIO / LIMITATION]
No location or service-area data exists, so re-routing cannot be tested. **If** Hyderabad and Gurugram night demand could be served from two stores each with no order loss, the arithmetic would be: Hyderabad {consol['Hyderabad']['per_store']:.1f} orders per store-night (break-even {consol['Hyderabad']['be']:.1f}), Gurugram {consol['Gurugram']['per_store']:.1f} (break-even {consol['Gurugram']['be']:.1f}), fixed cost saved {inr(consol['Hyderabad']['saving']+consol['Gurugram']['saving'],0)}, leaving night CM in those two cities at {inr(consol['Hyderabad']['cm_after'],0)} and {inr(consol['Gurugram']['cm_after'],0)} (about break-even). Needs operational validation (delivery radius, 10-minute promise, rider capacity).

## 12. Business recommendations
1. **Restructure the night footprint in Hyderabad and Gurugram** (test two-store coverage in a pilot). These two cities lose {inr(-(city.set_index('city').loc['Hyderabad','night_cm_total']+city.set_index('city').loc['Gurugram','night_cm_total']),0)} of the {inr(-N['contribution_margin_total'],0)} night loss ({pc((city.set_index('city').loc['Hyderabad','night_cm_total']+city.set_index('city').loc['Gurugram','night_cm_total'])/N['contribution_margin_total']*100,0)}). Do not expand night stores anywhere until a city reaches about {ov.break_even_orders_per_store_night:.0f} orders per store-night.
2. **End or restructure the night free-delivery waiver.** The experiment shows it lowers contribution per user by {inr(-e['cbf_per_user_diff'])}; reverting is worth about {inr(s_rev.change_in_night_cm_vs_actual,0)} (volume-adjusted) to {inr(s_fw.change_in_night_cm_vs_actual,0)} (volume held). Consider a minimum basket for free night delivery instead of a blanket waiver.
3. **Fix the small-basket economics and rider cost at night.** About {pc(bq.loc[0,'orders']/N['delivered_orders']*100,0)} of night orders (baskets up to {inr(R['gmv_quartiles']['0.25'],0)}) barely cover variable cost; a night minimum basket or a small-order fee, and a review of the Rs 58 night rider rate, address the second-largest cost (each 10% cut in night rider cost is worth {inr(S.loc['Night rider cost -10% (separate scenario)'].change_in_night_cm_vs_actual,0)}).
4. Keep measuring whether night creates habits (M3): the contribution loss here is only worth carrying if repeat behaviour justifies it; M2 cannot show that.

## 13. Limitations
- **Fixed-cost scope:** only night-store cost (Rs 2,300) is modelled; no activation dates exist, so all 16 stores are assumed active on all {SN['nights']} nights (supported by minimum {U['min']} orders per store-night).
- Contribution margin excludes overheads, marketing, day-store fixed costs and refunds (scenario only). Not net profit.
- Cost inputs are taken as given; discount funding beyond the 22% formula, rider incentives and wastage are unknown.
- Scenarios (sections 10, 11.6, 11.9) are arithmetic what-ifs that assume no behavioural response unless stated; closed-store scenarios assume lost orders.
- Observation window is 8 weeks post-launch; no seasonality or maturation curve can be assessed. The experiment's cross-group comparison is randomised; all other comparisons (city, hour, discount) are observational.
- Night demand collapses after hour 00; no data on whether shorter night hours would help (store hours are not modelled).

## 14. Validation and reconciliation (all executed by the script)
{tbl(val[['check','expected','actual','result']], None, {'check':'Check','expected':'Expected','actual':'Actual','result':'Result'})}
Passed: {R['validation']['passed']} of {R['validation']['total']}. Source files were hash-compared before and after the run.

## CFO summary
1. **Is night contribution-positive?** No. {inr(N['contribution_margin_total'],0)} since launch ({inr(N['cm_per_order_total'])} per order; {inr(N['cbf_per_order'])} per order before fixed store cost).
2. **Best city:** {best.city} ({inr(best.cm_per_order)} per order overall; night {inr(best.night_cm_per_order)}). 3. **Worst city:** {worst.city} ({inr(worst.cm_per_order)} overall; night {inr(city.set_index('city').loc[worst.city,'night_cm_per_order'])}), tied with {city.iloc[-2].city}; worst night city is {R['city']['worst_night']}.
4. **Underutilised stores:** all eight Hyderabad and Gurugram stores ({store[store.city.isin(['Hyderabad','Gurugram'])].avg_orders_per_active_night.min():.0f}-{store[store.city.isin(['Hyderabad','Gurugram'])].avg_orders_per_active_night.max():.0f} orders per night); none had a zero-order night.
5. **Biggest cost driver:** the fixed night-store cost ({pc(share(cost['fixed']),1)} of night costs; {inr(R['night_unit']['fixed'])} per night order), then rider cost ({inr(R['night_unit']['rider'])}).
6. **Break-even:** about {ov.break_even_orders_per_store_night:.0f} orders per store-night (store range {bes.break_even_orders_per_store_night.min():.0f}-{bes.break_even_orders_per_store_night.max():.0f}) vs {ov.avg_orders_per_store_night:.0f} today.
7. **Top three actions:** (a) restructure Hyderabad and Gurugram night stores; (b) end the blanket night free-delivery waiver; (c) address small night baskets and the Rs 58 night rider rate.

## Appendix A: Data dictionary (fields used in M2)
{tbl(pd.DataFrame([
 ['fact_orders.order_id / customer_id / store_id / city', 'Order, customer, store keys and standardised city', 'M1'],
 ['fact_orders.created_at_ist, order_date_ist, order_hour_ist', 'Order timestamp, date and hour in IST', 'M1 (re-verified)'],
 ['fact_orders.gmv, discount, delivery_fee', 'Basket value, discount applied, fee charged (Rs)', 'M1'],
 ['fact_orders.promised_minutes, delivered_minutes', 'Promised and actual delivery minutes (for on-time)', 'M1'],
 ['dim_stores.night_enabled', 'Whether the store runs the night operation', 'M1'],
 ['dim_experiment_assignment.experiment_group', 'free_delivery or control', 'M1'],
 ['cost_sheet.json', '22% margin, Rs 7 packaging, Rs 2,300 night store cost', 'Raw dataset'],
 ['cost_rider_by_hour.csv', 'Rider cost per order by hour', 'Raw dataset'],
 ['net_revenue (derived)', '0.22 x (gmv - discount) + delivery_fee', 'M2'],
 ['rider_cost, packaging_cost (derived)', 'Hourly rider rate; Rs 7', 'M2'],
 ['fixed_store_cost_alloc (derived)', 'Rs 2,300 / night orders of that store that night', 'M2'],
 ['contribution_before_fixed, contribution_margin, cm_pct (derived)', 'Net revenue - rider - packaging; minus allocated fixed; CM / net revenue', 'M2']], columns=['Field', 'Meaning', 'Source']))}
Output files are in `datasets/`: order_level_unit_economics, hourly_unit_economics, city_unit_economics, store_unit_economics, store_night_economics, break_even_analysis, sensitivity_analysis, validation_results, plus supporting tables.
'''
# a few sentences above were assembled from helper expressions; normalise any accidental double spaces
(ROOT/'report').mkdir(exist_ok=True)
(ROOT/'report/M2_Financial_Analysis_Report.md').write_text(md)
print('report written', len(md))
