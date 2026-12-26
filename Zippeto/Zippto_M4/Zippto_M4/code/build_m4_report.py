#!/usr/bin/env python3
"""Builds the M4 readout (report, executive summary, QA checklist, statistical appendix) from tables/*.csv and results.json."""
from pathlib import Path
import json, math
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; T = ROOT/'tables'; RP = ROOT/'report'
R = json.loads((T/'results.json').read_text()); cmp_ = json.loads((T/'sql_python_summary.json').read_text())
rd = lambda n: pd.read_csv(T/f'{n}.csv')
E = rd('statistical_results').set_index('metric'); wk, wke, het, inter, half, bal, sc, adopt, val, recon, hint, alloc = [rd(n) for n in ['weekly_metrics', 'weekly_effects', 'heterogeneity', 'weekly_interaction_models', 'period_effects', 'baseline_balance', 'fee_scenarios', 'cumulative_adoption', 'validation_checks', 'reconciliation', 'heterogeneity_interaction_tests', 'fixed_cost_allocation_sensitivity']]
G = R['group']; gT, gC = G['treatment'], G['control']; ec = R['econ']; br = R['bridge']; nw = R['network']; s = R['srm']; B = R['balance']
inr = lambda x, d=2: ('-' if x < 0 else '') + 'Rs ' + f'{abs(x):,.{d}f}'; pc = lambda x, d=2: f'{x:,.{d}f}%'; n0 = lambda x: f'{int(round(x)):,}'; pv = lambda p: '< 0.0001' if p < 1e-4 else f'{p:.4f}' if p < .01 else f'{p:.3f}'
def tbl(df, fmt=None, rename=None):
    fmt = fmt or {}; cols = list(df.columns); out = '| ' + ' | '.join((rename or {}).get(c, c) for c in cols) + ' |\n|' + '|'.join('---:' if pd.api.types.is_numeric_dtype(df[c]) else '---' for c in cols) + '|\n'
    for _, r in df.iterrows(): out += '| ' + ' | '.join(('' if (isinstance(r[c], float) and math.isnan(r[c])) else (fmt[c](r[c]) if c in fmt else (f'{r[c]:,}' if isinstance(r[c], (int, np.integer)) else str(r[c])))) for c in cols) + ' |\n'
    return out
cv, fo, vcE, gmE, aoE = E.loc['Night conversion rate'], E.loc['Night orders per assigned customer'], E.loc['Night variable contribution per assigned customer'], E.loc['Night GMV per assigned customer'], E.loc['Night AOV (conditional on ordering)']
vo, mg, t2, t3, fee_r = E.loc['Night variable contribution per delivered order'], E.loc['Night variable contribution margin (% of net revenue)'], E.loc['Customers with 2+ night orders (share of assigned)'], E.loc['Customers with 3+ night orders (share of assigned)'], E.loc['Night delivery-fee revenue per assigned customer']
do_, dv_, tot_ = E.loc['Day orders per assigned customer (spillover check)'], E.loc['Day variable contribution per assigned customer (spillover check)'], E.loc['Total variable contribution per assigned customer (night + day)']
ref_scn, refrate, allo = E.loc['Night contribution per customer after refund scenario (22% margin lost on refunds)'], E.loc['Night refunded-order rate (refunded / delivered night orders)'], E.loc['All orders per assigned customer (night + day)']
hf = half.set_index('period'); I = inter.set_index('outcome'); iO = inter.iloc[1]; iC = inter.iloc[0]; iV = inter.iloc[3]; iG = inter.iloc[2]
hq = lambda d, s_: het[(het.dimension == d)]
# ---- assertions the narrative depends on
assert cv.p_value > .05 and cv.ci_low < 0 < cv.ci_high and fo.p_value < 1e-4 and fo.ci_low > 0 and vcE.p_value < 1e-4 and vcE.ci_high < 0 and aoE.p_value > .05 and gmE.p_value < 1e-4
assert abs(s['p'] - 0.339) < .001 and s['pass_'] and B['max_abs_smd'] < .1 and B['omnibus_p'] > .05
assert iO.interaction_per_week < 0 and iO.interaction_p < 1e-4 and abs(wke.orders_diff.iloc[-1]) < .001 and wke.orders_p.iloc[-1] > .9 and (wke.vc_diff < 0).all() and (wke.vc_p < .001).all() and wke.vc_diff.iloc[-1] < wke.vc_diff.iloc[0]
assert (het.vc_effect < 0).all() and (het.vc_hi < 0).all() and (hint[hint.dimension == 'City'].interaction_p > .05).all() and hint.interaction_p.min() > R['bonf']
assert (sc[sc.fee < 25].diff_vs_control < 0).all() and ec['needed_lift_pct'] > 60 and ec['observed_lift_pct'] < 20 and R['bridge']['check'] < 1e-8 and R['validation']['passed'] == R['validation']['total'] and cmp_['mismatches'] == 0
assert t3.p_value < 1e-4 and tot_.p_value < .05 and do_.p_value > .05 and refrate.p_value > .05
cuf = pd.read_csv(T/'customer_level_itt_dataset.csv'); sd_vc = float(cuf.vc.std()); mde = (1.96+0.8416)*sd_vc*math.sqrt(1/gT['customers']+1/gC['customers'])
wk1, wk8 = wke.iloc[0], wke.iloc[-1]; o8 = 0.0 if abs(wke.orders_diff.iloc[-1]) < 5e-5 else float(wke.orders_diff.iloc[-1]); ph1, ph2, ph78 = hf.loc['Weeks 1-4'], hf.loc['Weeks 5-8'], hf.loc['Weeks 7-8']; ctl_wk_orders = I.iloc[1].control_mean
ss_total_loss_week = -ph2.vc_diff_per_customer_week*R['n']['treatment']; ss_ratio = 25/ec['margin_exfee_per_incremental_order']
cities = het[het.dimension == 'City'].set_index('segment'); best_vc_city = cities.vc_effect.idxmax(); worst_vc_city = cities.vc_effect.idxmin(); conv_city = cities.conv_effect_pp.idxmax(); ord_city = cities.orders_lift_pct.idxmax()
seg = het[het.dimension != 'City']; max_seg = seg.loc[seg.orders_lift_pct.idxmax()]; least_bad = seg.loc[seg.vc_effect.idxmax()]
sci = sc.copy(); lin = sci[sci.response.str.startswith('Linear')].set_index('fee'); fro = sci[sci.response.str.startswith('Front')].set_index('fee'); ste = sci[sci.response.str.startswith('Steady')].set_index('fee')
effw = lambda col: wke[col]
# ---------------------------------------------------------------- report
md = f'''<div class="cover">

# Zippto Night Owl: M4 Experiment Readout
## Does free night delivery earn back its subsidy, and does the effect last?

**Randomised controlled experiment · intention-to-treat analysis · 42,000 customers · 8 weeks from 28 September 2026**

Prepared for: CFO, Growth and Product leadership · Builds on M1 (data quality), M2 (unit economics), M3 (business questions)

</div>

## 2. Executive summary

> **The central question.** *Does free night delivery create enough incremental demand and contribution to justify the fee subsidy, and does the effect persist?*
> **Answer: No on both counts.** Free delivery raised night orders per customer by **{pc(fo.relative_lift_pct,1)}** over eight weeks, but the extra orders earned only **{inr(ec['extra_order_margin_total'],0)}** against **{inr(ec['fee_sacrificed_total'],0)}** of fees waived. Contribution per customer fell **{inr(-vcE.abs_effect)}** ({pc(-vcE.relative_lift_pct,1)}). The order uplift was **front-loaded and had faded to zero by week 8**; the contribution gap did not close. **Recommendation: stop the blanket subsidy (restore the Rs 25 night fee) and test a smaller, targeted incentive before reinstating any discount.**

{tbl(pd.DataFrame([
 ['Night conversion rate', pc(cv.treatment), pc(cv.control), f"{cv.abs_effect:+.2f} pp ({cv.ci_low:+.2f} to {cv.ci_high:+.2f})", pv(cv.p_value), 'Not significant'],
 ['Night orders per assigned customer', f'{fo.treatment:.4f}', f'{fo.control:.4f}', f"{fo.abs_effect:+.4f} ({fo.ci_low:+.4f} to {fo.ci_high:+.4f}); {fo.relative_lift_pct:+.1f}%", pv(fo.p_value), 'Significant, but fades'],
 ['Night GMV per assigned customer', inr(gmE.treatment), inr(gmE.control), f"{inr(gmE.abs_effect)} ({gmE.ci_low:+.2f} to {gmE.ci_high:+.2f}); {gmE.relative_lift_pct:+.1f}%", pv(gmE.p_value), 'Significant'],
 ['Night AOV (buyers only)', inr(aoE.treatment), inr(aoE.control), f"{inr(aoE.abs_effect)} ({aoE.ci_low:+.2f} to {aoE.ci_high:+.2f})", pv(aoE.p_value), 'No change'],
 ['**Variable contribution per assigned customer**', f'**{inr(vcE.treatment)}**', f'**{inr(vcE.control)}**', f"**{inr(vcE.abs_effect)}** ({vcE.ci_low:+.2f} to {vcE.ci_high:+.2f}); {vcE.relative_lift_pct:+.1f}%", pv(vcE.p_value), '**Significant loss**']],
 columns=['Primary and key outcomes (night, ITT)', 'Treatment', 'Control', 'Effect (95% CI)', 'p-value', 'Verdict']))}
**Five things to remember**

1. **Conversion did not move** ({pc(cv.treatment)} vs {pc(cv.control)}, p = {cv.p_value:.2f}): free delivery did not bring materially more customers into night ordering within 8 weeks. It made customers who would have ordered anyway order more often, early on.
2. **The response is a novelty effect.** The weekly order gap fell from {wk1.orders_diff:+.3f} per customer in week 1 to {o8:+.4f} in week 8 (interaction test p < 0.0001); the gap in cumulative adoption closed to {adopt.treat_cum_adopt_pct.iloc[-1]-adopt.control_cum_adopt_pct.iloc[-1]:.2f} points by week 8 (not significant).
3. **The subsidy cost does not fade.** Contribution per customer was lower in every one of the 8 weeks, and the weekly gap widened from {inr(wk1.vc_diff)} to {inr(wk8.vc_diff)}.
4. **The economics cannot work at this fee.** Each extra order added {inr(ec['margin_exfee_per_incremental_order'])} of contribution but the offer gave up {inr(25)} on every baseline order; recovering that would take a **{pc(ec['needed_lift_pct'],0)} lift in order frequency**, versus {pc(fo.relative_lift_pct,1)} observed overall and about zero at the end. No segment or city got close.
5. **The experiment is sound.** Sample ratio, assignment, fee policy and baseline balance all pass; every number here was checked in Python and MySQL 8.0 ({cmp_['values_compared']} values, {cmp_['mismatches']} mismatches).

## 3. Business context and experiment objective

Night Owl delivers between 00:00 and 03:59 IST in Bengaluru, Gurugram, Hyderabad and Mumbai. Per M2, night orders earn {inr(R['group']['control']['vc_per_order'])} (control terms) before fixed store cost, and the night operation as a whole loses money because stores are thin. Growth hoped that free night delivery would build a night habit and lift volume enough to spread the store cost; Finance feared it would only give away fee revenue. The randomised experiment settles the *customer-level* part of that argument. **Objective:** decide whether the Rs 25 night fee should be waived, reduced, targeted or kept. M3 reported the headline result (orders up 14.9%, contribution per customer down 31.0%); M4 tests whether that result is statistically robust, whether it lasts, where it differs, and what it implies for the decision.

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

{tbl(recon)}
The valid experiment population is all {n0(R['n']['assigned'])} customers in the assignment table: every one is in the customers table, none is unassigned, none duplicated. Orders are analysed at customer level; an order is **eligible** if it is a delivered, non-test order placed from 28 Sep 2026 between 00:00 and 03:59 IST (`created_at_ist`). Pre-assignment orders (3 Aug to 27 Sep) are used only for baseline variables. Order rows are never treated as independent observations.

## 6. Data validation and cleaning

M1 cleaning is applied as is (duplicates removed, UTC converted to IST, refunds separated, test orders excluded); the experiment was then validated separately:

{tbl(val[['check', 'expected', 'observed', 'status']], None, {'check': 'Check', 'expected': 'Expected', 'observed': 'Observed', 'status': 'Status'})}
**{R['validation']['passed']} of {R['validation']['total']} checks passed.** Not available: customer-level covariates beyond signup date, city and order history (no device, acquisition channel or demographics), and any historical night behaviour (night delivery did not exist before launch). These limit the balance audit (section 7.3).

## 7. Randomisation audit

### 7.1 Sample ratio mismatch (SRM)
![SRM](../charts/03_srm.png)
**What SRM means.** If assignment really was 50:50, group sizes should differ only by chance. A significant mismatch (a very small p-value, typically below 0.001) would mean assignment or logging was broken, and then no comparison could be trusted. **Result:** treatment {n0(s['actual_treat'])} ({pc(s['pct_treat'])}), control {n0(s['actual_ctl'])} ({pc(s['pct_ctl'])}); expected {n0(s['expected'])} each. Chi-square = {s['chi2']:.3f}, 1 degree of freedom, **p = {s['p']:.3f}**. The 196-customer gap is within chance: **SRM check passed.**

### 7.2 Assignment integrity
{tbl(val[val.check.str.contains('Assignment rows|group labels|missing values in assign|Single assignment|Assigned customers|Every delivered|Test|fee|Day orders')][['check', 'expected', 'observed', 'status', 'interpretation']], None, {'check': 'Validation check', 'expected': 'Expected', 'observed': 'Observed', 'status': 'Status', 'interpretation': 'Interpretation'})}
### 7.3 Baseline balance
![Love plot](../charts/04_love_plot.png)
{tbl(bal[['variable', 'treat_mean', 'treat_sd', 'treat_median', 'control_mean', 'control_sd', 'control_median', 'smd', 'p_value']], {c: (lambda v: '' if pd.isna(v) else f'{v:,.3f}') for c in ['treat_mean', 'treat_sd', 'treat_median', 'control_mean', 'control_sd', 'control_median']} | {'smd': lambda v: f'{v:+.3f}', 'p_value': lambda v: f'{v:.3f}'}, {'variable': 'Pre-assignment variable', 'treat_mean': 'Treat mean', 'treat_sd': 'Treat SD', 'treat_median': 'Treat median', 'control_mean': 'Control mean', 'control_sd': 'Control SD', 'control_median': 'Control median', 'smd': 'SMD', 'p_value': 'p'})}
Variables are measured before 28 Sep: tenure, orders, GMV and refunds in the 8 pre-launch weeks, and city (chi-square across cities: chi2 = {B['city_chi2']:.2f}, df = {B['city_df']}, p = {B['city_p']:.3f}). **The largest absolute standardised difference is {B['max_abs_smd']:.3f}**, far below the conventional 0.1 threshold; an omnibus test (logistic regression of assignment on all baseline variables, likelihood-ratio chi-square = {B['omnibus_lr']:.2f}, df = {B['omnibus_df']}) gives p = {B['omnibus_p']:.2f}. *Practical vs statistical balance:* SMDs measure size of imbalance independent of sample size and are the right yardstick; individual p-values are shown only for completeness (with {B['n_tests']} comparisons, about {B['n_tests']*0.05:.1f} would fall below 0.05 by chance; {B['n_sig']} did). **Not available:** historical night behaviour, device and acquisition channel; balance on those cannot be assessed, which is a limitation rather than evidence of imbalance. Pre-launch orders per customer are balanced (a placebo check also used in M3).

### 7.4 Conclusion
**Randomisation is valid.** Allocation is healthy (p = {s['p']:.2f}), assignment is unique and stable, fee policy was followed exactly (100% of treatment night orders at Rs 0, 100% of control at Rs 25, all day orders at Rs 15), and baseline balance is excellent. Remaining threats to internal validity: none detected in the data; external validity is limited to an 8-week window, four cities and the Rs 25 vs Rs 0 contrast.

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
{tbl(pd.DataFrame({'Outcome': ['Assigned customers', 'Night converters', 'Night orders', 'Night GMV', 'Net revenue', 'Delivery-fee revenue', 'Rider cost', 'Packaging cost', 'Variable contribution'],
 'Treatment': [n0(gT['customers']), n0(gT['converters']), n0(gT['orders']), inr(gT['gmv'],0), inr(gT['net_revenue'],0), inr(gT['fee_revenue'],0), inr(gT['rider_cost'],0), inr(gT['packaging_cost'],0), inr(gT['vc'],0)],
 'Control': [n0(gC['customers']), n0(gC['converters']), n0(gC['orders']), inr(gC['gmv'],0), inr(gC['net_revenue'],0), inr(gC['fee_revenue'],0), inr(gC['rider_cost'],0), inr(gC['packaging_cost'],0), inr(gC['vc'],0)]}))}
Group totals differ in size, so only the per-customer values in the summary table above are comparable.

## 10. Conversion analysis

![Conversion](../charts/05_conversion.png)
{tbl(pd.DataFrame([['Treatment', n0(gT['customers']), n0(gT['converters']), n0(gT['non_converters']), pc(cv.treatment)], ['Control', n0(gC['customers']), n0(gC['converters']), n0(gC['non_converters']), pc(cv.control)]], columns=['Group', 'Assigned customers', 'Converted (>=1 night order)', 'Not converted', 'Conversion rate']))}
**Absolute difference {cv.abs_effect:+.2f} pp (95% CI {cv.ci_low:+.2f} to {cv.ci_high:+.2f}); relative lift {cv.relative_lift_pct:+.1f}% (95% CI {cv.rel_ci_low:+.1f}% to {cv.rel_ci_high:+.1f}%); two-proportion z = {cv.statistic:.2f}, p = {cv.p_value:.3f}.** *Finding:* free delivery did **not** significantly increase the share of customers who ordered at night at all within 8 weeks. The interval rules out gains larger than about {cv.ci_high:.1f} points. *Business meaning:* the subsidy did not recruit a meaningful number of new night customers. Early in the experiment it did (week 1: {wk1.conv_diff_pp:+.2f} pp), but the gap closed (section 15).

## 11. Ordering frequency analysis

![Frequency](../charts/06_frequency.png)
{tbl(pd.DataFrame([['Treatment', n0(gT['orders']), f"{gT['orders_per_customer']:.4f}", f"{gT['median_orders']:.0f}", pc(gT['two_plus_pct']), pc(gT['three_plus_pct']), pc(gT['two_plus_of_converters_pct'])], ['Control', n0(gC['orders']), f"{gC['orders_per_customer']:.4f}", f"{gC['median_orders']:.0f}", pc(gC['two_plus_pct']), pc(gC['three_plus_pct']), pc(gC['two_plus_of_converters_pct'])]], columns=['Group', 'Night orders', 'Orders per assigned customer', 'Median per customer', '2+ night orders (of assigned)', '3+ night orders (of assigned)', '2+ orders (of converters only)']))}
**Difference {fo.abs_effect:+.4f} orders per customer (95% CI {fo.ci_low:+.4f} to {fo.ci_high:+.4f}); lift {fo.relative_lift_pct:+.1f}%; Welch t = {fo.statistic:.2f}, p {pv(fo.p_value)}.** Treatment placed {n0(gT['orders']-gC['orders'])} more night orders in total despite having only {n0(gT['customers']-gC['customers'])} more customers; scaled to the treatment group's size, the extra volume is **{n0(ec['extra_orders_total'])} orders** ({ec['extra_orders_per_customer']:.4f} per customer; bootstrap 95% CI {ec['extra_orders_ci_per_customer'][0]:.3f} to {ec['extra_orders_ci_per_customer'][1]:.3f}). Median frequency is 0 in both groups (about {pc(100-gT['conversion'],0)} never ordered at night), so averages are driven by a minority. **Repeat ordering:** the share with 2+ night orders is {t2.abs_effect:+.2f} pp higher in treatment ({pv(t2.p_value)}) and with 3+ orders {t3.abs_effect:+.2f} pp higher (p {pv(t3.p_value)}); customers with night orders in 2+ different weeks: {pc(R['repeat_weeks']['treat'])} vs {pc(R['repeat_weeks']['control'])} (+{R['repeat_weeks_test']['diff']*100:.2f} pp, p = {R['repeat_weeks_test']['p']:.4f}). Conditional on ordering once, {pc(R['repeat_given_conv']['p1']*100,1)} vs {pc(R['repeat_given_conv']['p0']*100,1)} order again, but that comparison is selected (it conditions on a treated outcome) and is descriptive only. Free delivery therefore produced more repeat ordering *during* the offer; section 15 tests whether it lasted.

## 12. AOV and GMV analysis

![AOV and GMV](../charts/07_aov_gmv.png)
**AOV:** {inr(aoE.treatment)} vs {inr(aoE.control)}, difference {inr(aoE.abs_effect)} (customer-clustered bootstrap 95% CI {aoE.ci_low:+.2f} to {aoE.ci_high:+.2f}, p = {aoE.p_value:.2f}): **no change in basket size**. **GMV per assigned customer:** {inr(gmE.treatment)} vs {inr(gmE.control)}, {inr(gmE.abs_effect)} (+{gmE.relative_lift_pct:.1f}%; bootstrap 95% CI {gmE.ci_low:.2f} to {gmE.ci_high:.2f}; p {pv(gmE.p_value)}). The extra GMV is almost exactly the extra orders at an unchanged basket. AOV is conditional on buying and cannot be read as a causal effect on all customers; GMV per assigned customer is the proper ITT outcome. Night GMV is also not profit: see next section.

## 13. Contribution and margin analysis

![Contribution](../charts/08_contribution.png)
{tbl(pd.DataFrame({'Item': ['Net revenue', 'Delivery-fee revenue', 'Rider cost', 'Packaging cost', 'Total variable cost', 'Variable contribution', 'Per assigned customer', 'Per delivered order', 'Variable contribution margin'],
 'Treatment': [inr(gT['net_revenue'],0), inr(gT['fee_revenue'],0), inr(gT['rider_cost'],0), inr(gT['packaging_cost'],0), inr(gT['variable_cost'],0), inr(gT['vc'],0), inr(gT['vc_per_customer']), inr(gT['vc_per_order']), pc(gT['vc_margin_pct'])],
 'Control': [inr(gC['net_revenue'],0), inr(gC['fee_revenue'],0), inr(gC['rider_cost'],0), inr(gC['packaging_cost'],0), inr(gC['variable_cost'],0), inr(gC['vc'],0), inr(gC['vc_per_customer']), inr(gC['vc_per_order']), pc(gC['vc_margin_pct'])]}))}
**Per assigned customer: {inr(vcE.treatment)} (treatment) vs {inr(vcE.control)} (control); difference {inr(vcE.abs_effect)} (Welch 95% CI {vcE.ci_low:.2f} to {vcE.ci_high:.2f}; customer-level bootstrap {R['boot_vc']['ci'][0]:.2f} to {R['boot_vc']['ci'][1]:.2f}); p {pv(vcE.p_value)}; relative {vcE.relative_lift_pct:.1f}%.** Per delivered order the gap is {inr(vo.abs_effect)}, and the margin falls from {pc(mg.control,1)} to {pc(mg.treatment,1)} of net revenue. **Fee revenue sacrificed:** treatment collected {inr(gT['fee_revenue'])} while control collected {inr(gC['fee_per_customer'])} per customer ({inr(fee_r.abs_effect)}); in total Rs 25 x {n0(gT['orders'])} = {inr(ec['fee_sacrificed_total'],0)} was waived. **Incremental contribution from extra orders:** the extra {ec['extra_orders_per_customer']:.4f} orders per customer earn {inr(ec['margin_exfee_per_incremental_order'])} each before fee (treatment orders are not charged a fee), i.e. {inr(ec['extra_order_margin_total'],0)} in total. Not every extra order is profitable once the subsidy on baseline orders is counted.

**Fixed night-store cost is kept out of the randomised comparison.** The Rs 2,300 per store per night is shared by both groups at the same stores and is not caused by either arm; subtracting the network total from each group would count it twice. Two clearly separate views follow. (a) *Network simulation* (assumption: every customer experiences one arm; fixed total {inr(nw['fixed_total'],0)} unchanged): night contribution after fixed cost would be {inr(nw['all_control_cm'],0)} if all customers had control terms versus {inr(nw['all_treat_cm'],0)} under free delivery for all, against {inr(nw['actual_night_cm_after_fixed'],0)} in the actual 50:50 mix. (b) *Allocation sensitivity* (assumption: fixed cost split across groups in proportion to night orders): control {inr(alloc.iloc[0].cm_after_allocated_fixed_per_customer)} vs treatment {inr(alloc.iloc[1].cm_after_allocated_fixed_per_customer)} per customer after allocated fixed cost; the extra orders raise the treatment group's share of the fixed cost, so this view does not rescue the treatment either. The fixed cost per night order would fall from {inr(nw['fixed_per_order_all_control'])} to {inr(nw['fixed_per_order_all_treat'])} with all-treatment volume, but the contribution lost per customer is larger than that saving.
*Refund scenario (labelled assumption, not observed):* attributing refunds to the original order and deducting 22% of refunded GMV gives {inr(ref_scn.treatment)} vs {inr(ref_scn.control)} per customer ({inr(ref_scn.abs_effect)}); night refunded-order rates are {pc(refrate.treatment)} vs {pc(refrate.control)} (difference {refrate.abs_effect:+.2f} pp, p = {refrate.p_value:.2f}), so refunds do not differ by arm and do not change the conclusion.

## 14. Statistical significance and confidence intervals

Tests: conversion by two-proportion z-test (Wald interval); frequency and contribution by Welch t-tests on customer-level values with zeros kept (checked by a customer-level bootstrap, {4000:,} resamples, seed fixed); AOV, contribution per order, margin and refund rates by a customer-clustered bootstrap (customers are resampled, so repeat orders from one customer are not treated as independent); GMV per customer by Welch test and bootstrap. **Multiplicity:** conversion, frequency and contribution per customer are the primary family and are Holm-adjusted; all other outcomes are secondary. With Holm, the conclusions are unchanged (adjusted p: conversion {E.loc['Night conversion rate','p_holm_primary']:.3f}, frequency {pv(E.loc['Night orders per assigned customer','p_holm_primary'])}, contribution {pv(E.loc['Night variable contribution per assigned customer','p_holm_primary'])}).

{tbl(E.reset_index()[['metric', 'family', 'treatment', 'control', 'abs_effect', 'ci_low', 'ci_high', 'relative_lift_pct', 'p_value']].assign(c=lambda d: [('Significant' if p < .05 else 'Not significant') for p in d.p_value]), {'treatment': lambda v: f'{v:,.4f}', 'control': lambda v: f'{v:,.4f}', 'abs_effect': lambda v: f'{v:+,.4f}', 'ci_low': lambda v: f'{v:+,.4f}', 'ci_high': lambda v: f'{v:+,.4f}', 'relative_lift_pct': lambda v: f'{v:+.1f}%', 'p_value': pv}, {'metric': 'Outcome', 'family': 'Family', 'abs_effect': 'Effect', 'ci_low': 'CI low', 'ci_high': 'CI high', 'relative_lift_pct': 'Relative', 'p_value': 'p', 'c': 'Conclusion (alpha 0.05)'})}
**Statistically significant is not the same as economically meaningful.** The order and GMV lifts are statistically significant yet the profit effect is negative; the loss is also operationally meaningful because it recurs every week. The conversion difference is neither significant nor large.

## 15. Weekly novelty and persistence analysis

All {n0(R['n']['assigned'])} customers are in every week (same cohort; one common assignment date, so weeks since assignment equal calendar weeks; all 8 weeks are complete 7-day blocks, week 1 = 28 Sep to 4 Oct, week 8 = 16 to 22 Nov).

{tbl(wk[['week', 'start', 'end', 'treat_converters', 'control_converters', 'treat_conv_pct', 'control_conv_pct', 'conv_diff_pp', 'conv_rel_lift_pct', 'treat_orders', 'control_orders', 'treat_orders_per_cust', 'control_orders_per_cust']].assign(week=lambda d: d.week.astype(int)), {'start': str, 'end': str, 'treat_converters': n0, 'control_converters': n0, 'treat_conv_pct': pc, 'control_conv_pct': pc, 'conv_diff_pp': lambda v: f'{v:+.2f}', 'conv_rel_lift_pct': lambda v: f'{v:+.1f}%', 'treat_orders': n0, 'control_orders': n0, 'treat_orders_per_cust': lambda v: f'{v:.4f}', 'control_orders_per_cust': lambda v: f'{v:.4f}'}, {'treat_converters': 'Treat converters', 'control_converters': 'Control converters', 'treat_conv_pct': 'Treat conv.', 'control_conv_pct': 'Control conv.', 'conv_diff_pp': 'Diff (pp)', 'conv_rel_lift_pct': 'Rel. lift', 'treat_orders': 'Treat orders', 'control_orders': 'Control orders', 'treat_orders_per_cust': 'Treat orders/cust', 'control_orders_per_cust': 'Control orders/cust'})}
{tbl(wk[['week', 'treat_gmv', 'control_gmv', 'treat_gmv_per_cust', 'control_gmv_per_cust', 'treat_vc', 'control_vc', 'treat_vc_per_cust', 'control_vc_per_cust']].assign(week=lambda d: d.week.astype(int)), {'treat_gmv': lambda v: inr(v,0), 'control_gmv': lambda v: inr(v,0), 'treat_gmv_per_cust': inr, 'control_gmv_per_cust': inr, 'treat_vc': lambda v: inr(v,0), 'control_vc': lambda v: inr(v,0), 'treat_vc_per_cust': inr, 'control_vc_per_cust': inr}, {'treat_gmv': 'Treat GMV', 'control_gmv': 'Control GMV', 'treat_gmv_per_cust': 'Treat GMV/cust', 'control_gmv_per_cust': 'Control GMV/cust', 'treat_vc': 'Treat contribution', 'control_vc': 'Control contribution', 'treat_vc_per_cust': 'Treat contr./cust', 'control_vc_per_cust': 'Control contr./cust'})}
Customers per week: treatment {n0(gT['customers'])}, control {n0(gC['customers'])}.

![Weekly conversion](../charts/14_weekly_conversion.png)
![Weekly orders](../charts/15_weekly_orders.png)
![Weekly GMV](../charts/16_weekly_gmv.png)
![Weekly contribution](../charts/17_weekly_contribution.png)
![Effect over time](../charts/18_effect_over_time.png)
![Cumulative](../charts/19_cumulative.png)

**What the weeks show.** The order uplift was strongest at the start ({wk1.orders_diff:+.4f} per customer, conversion {wk1.conv_diff_pp:+.2f} pp in week 1), down by {100*(1-wke.orders_diff.iloc[2]/wk1.orders_diff):.0f}% by week 3, and reached {o8:+.4f} (conversion {wk8.conv_diff_pp:+.2f} pp, p = {wk8.conv_p:.2f}) in week 8. Weeks 1 to 4: {hf.loc['Weeks 1-4','orders_diff_per_customer_week']:+.4f} orders per customer-week (CI {hf.loc['Weeks 1-4','orders_lo']:+.4f} to {hf.loc['Weeks 1-4','orders_hi']:+.4f}); weeks 5 to 8: {ph2.orders_diff_per_customer_week:+.4f} ({ph2.orders_lo:+.4f} to {ph2.orders_hi:+.4f}); weeks 7 to 8: {ph78.orders_diff_per_customer_week:+.4f} ({ph78.orders_lo:+.4f} to {ph78.orders_hi:+.4f}, includes zero). **Control customers caught up on adoption (the final gap is not significant):** cumulative first-time adoption was {pc(adopt.treat_cum_adopt_pct.iloc[0],1)} vs {pc(adopt.control_cum_adopt_pct.iloc[0],1)} after week 1 and {pc(adopt.treat_cum_adopt_pct.iloc[-1],2)} vs {pc(adopt.control_cum_adopt_pct.iloc[-1],2)} after week 8. Free delivery mostly brought forward first orders. **Contribution deteriorated, not recovered:** every week's contribution gap is negative and significant, widening from {inr(wk1.vc_diff)} (week 1) to {inr(wk8.vc_diff)} (week 8) per customer because the fee is waived on every order while the extra orders vanish.

**Formal novelty test.** Customer-week panel ({n0(R['n']['assigned']*8)} rows), outcome = treatment + week + treatment x week, customer-clustered standard errors:
{tbl(inter[['outcome', 'treat_effect_week1', 'week_slope_control', 'interaction_per_week', 'interaction_lo', 'interaction_hi', 'interaction_p', 'joint_week_interaction_p', 'implied_effect_week8']], {c: (lambda v: f'{v:+.4f}') for c in ['treat_effect_week1', 'week_slope_control', 'interaction_per_week', 'interaction_lo', 'interaction_hi', 'implied_effect_week8']} | {'interaction_p': pv, 'joint_week_interaction_p': pv}, {'outcome': 'Outcome', 'treat_effect_week1': 'Treatment effect at week 1', 'week_slope_control': 'Week trend (control)', 'interaction_per_week': 'Treatment x week (per week)', 'interaction_lo': 'CI low', 'interaction_hi': 'CI high', 'interaction_p': 'p (linear trend)', 'joint_week_interaction_p': 'p (joint, 8 weeks)', 'implied_effect_week8': 'Implied effect at week 8'})}
*Reading it:* the treatment main effect is the week-1 effect; the week coefficient is the control group's own trend; the interaction is how the treatment effect changes each week. For orders the effect falls {abs(iO.interaction_per_week):.4f} per week (95% CI {iO.interaction_lo:+.4f} to {iO.interaction_hi:+.4f}), joint test p {pv(iO.joint_week_interaction_p)}; the implied week-8 effect is {iO.implied_effect_week8:+.4f}, i.e. none. Conversion and GMV show the same decay. For contribution the interaction is negative ({iV.interaction_per_week:+.3f} per week, p {pv(iV.interaction_p)}): the gap widens, to an implied {inr(iV.implied_effect_week8)} per customer-week. **Evidence:** a statistically supported novelty (front-loaded, decaying) effect on orders, and a persistent, growing contribution cost. The week-by-week confidence intervals are not corrected for multiple comparisons, so the formal tests, not individual weeks, carry the inference. *Caveat:* eight weeks cannot show whether the order effect would re-emerge later; the control group's own trend is slightly positive (p = {iO.week_slope_p:.2f}), so part of the convergence is control customers adopting later.

## 16. City-level treatment analysis

![City effects](../charts/12_city_effects.png)
{tbl(cities.reset_index()[['segment', 'treat_n', 'control_n', 'treat_conv_pct', 'control_conv_pct', 'conv_effect_pp', 'treat_orders_pc', 'control_orders_pc', 'orders_lift_pct', 'treat_gmv_pc', 'control_gmv_pc', 'treat_vc_pc', 'control_vc_pc', 'vc_effect', 'vc_lo', 'vc_hi', 'extra_orders', 'vc_effect_total']], {'treat_n': n0, 'control_n': n0, 'treat_conv_pct': lambda v: pc(v,1), 'control_conv_pct': lambda v: pc(v,1), 'conv_effect_pp': lambda v: f'{v:+.2f}', 'treat_orders_pc': lambda v: f'{v:.3f}', 'control_orders_pc': lambda v: f'{v:.3f}', 'orders_lift_pct': lambda v: f'{v:+.1f}%', 'treat_gmv_pc': inr, 'control_gmv_pc': inr, 'treat_vc_pc': inr, 'control_vc_pc': inr, 'vc_effect': inr, 'vc_lo': inr, 'vc_hi': inr, 'extra_orders': n0, 'vc_effect_total': lambda v: inr(v,0)}, {'segment': 'City', 'treat_n': 'Treat n', 'control_n': 'Control n', 'treat_conv_pct': 'Treat conv.', 'control_conv_pct': 'Control conv.', 'conv_effect_pp': 'Conv. effect (pp)', 'treat_orders_pc': 'Treat orders/cust', 'control_orders_pc': 'Control orders/cust', 'orders_lift_pct': 'Orders lift', 'treat_gmv_pc': 'Treat GMV/cust', 'control_gmv_pc': 'Control GMV/cust', 'treat_vc_pc': 'Treat contr./cust', 'control_vc_pc': 'Control contr./cust', 'vc_effect': 'Contribution effect', 'vc_lo': 'CI low', 'vc_hi': 'CI high', 'extra_orders': 'Extra orders', 'vc_effect_total': 'Total contribution effect'})}
**The treatment effect is treatment minus control within each city, not the city's overall performance.** Strongest order response in relative terms: **{ord_city}** ({cities.loc[ord_city,'orders_lift_pct']:+.1f}%); largest conversion effect: **{conv_city}** ({cities.loc[conv_city,'conv_effect_pp']:+.2f} pp, interval includes zero). Contribution: **no city benefits**; the smallest loss per customer is {best_vc_city} ({inr(cities.loc[best_vc_city,'vc_effect'])}), the largest {worst_vc_city} ({inr(cities.loc[worst_vc_city,'vc_effect'])}), and the largest total loss is in Bengaluru because it has the most customers. Formal tests of equal effects across cities do not reject (p = {hint[(hint.dimension=='City')&(hint.outcome=='conv')].interaction_p.iloc[0]:.2f} conversion, {hint[(hint.dimension=='City')&(hint.outcome=='orders')].interaction_p.iloc[0]:.2f} orders, {hint[(hint.dimension=='City')&(hint.outcome=='vc')].interaction_p.iloc[0]:.2f} contribution), so the differences between cities are consistent with noise: the economics of the offer are similar everywhere. (Cities still differ in store density and night profitability, M2, which this customer-level comparison does not capture.) *Exploratory; four subgroups, no multiplicity correction.*

## 17. Customer segment analysis

![Segments](../charts/13_segment_effects.png)
{tbl(seg[['dimension', 'segment', 'treat_n', 'control_n', 'conv_effect_pp', 'orders_lift_pct', 'vc_effect', 'vc_lo', 'vc_hi']], {'treat_n': n0, 'control_n': n0, 'conv_effect_pp': lambda v: f'{v:+.2f}', 'orders_lift_pct': lambda v: f'{v:+.1f}%', 'vc_effect': inr, 'vc_lo': inr, 'vc_hi': inr}, {'treat_n': 'Treat n', 'control_n': 'Control n', 'conv_effect_pp': 'Conv. effect (pp)', 'orders_lift_pct': 'Orders lift', 'vc_effect': 'Contribution effect', 'vc_lo': 'CI low', 'vc_hi': 'CI high'})}
Segments use only pre-assignment variables: tenure quartile at assignment, pre-launch order frequency, and whether the customer ordered before launch ("new vs returning" cannot be defined by signup date because only 108 customers signed up inside the data window, so it is defined by prior orders). **Historical night behaviour is not available.** The largest order response is among {max_seg.segment} ({max_seg.orders_lift_pct:+.1f}%), and the smallest contribution loss is {least_bad.segment} ({inr(least_bad.vc_effect)}), **but no segment has a positive contribution effect and every confidence interval lies below zero**. Interaction tests across segments: the only nominal signal is prior activity (p = {hint[(hint.dimension=='Prior activity')].interaction_p.min():.3f} to {hint[(hint.dimension=='Prior activity')].interaction_p.max():.3f}), which **does not survive correction** for the {len(hint)} interaction tests run (Bonferroni threshold {R['bonf']:.4f}); treat segment differences as exploratory hypotheses. Break-even for any segment requires an order lift of about {pc(ss_ratio*100,0)} (see 18.2); the highest observed segment lift is {max_seg.orders_lift_pct:.0f}%.

## 18. Incremental economics and break-even analysis

### 18.1 Financial bridge
![Waterfall](../charts/09_waterfall.png)
{tbl(pd.DataFrame([['Control contribution per assigned customer', inr(br['control'])], ['+ Margin on extra orders (extra orders x contribution per order before fee)', f"{br['incremental_orders_margin']:+.2f}"], ['+ Basket-mix difference on baseline orders', f"{br['basket_mix']:+.2f}"], ['- Fee waived on orders customers would have placed anyway (Rs 25 x control frequency)', f"{br['subsidy_on_baseline_orders']:+.2f}"], ['= Treatment contribution per assigned customer', inr(br['treatment'])]], columns=['Step', 'Rs per assigned customer']))}
Fee revenue sacrificed in total is Rs 25 x {n0(gT['orders'])} = {inr(ec['fee_sacrificed_total'],0)}: {inr(ec['fee_on_baseline_per_customer'])} per customer is lost on orders control customers also place, and {inr(ec['fee_on_incremental_per_customer'])} per customer is on the extra orders themselves (which would not exist, and would not have paid, without the offer; their margin is counted in the second step, so nothing is double-counted). Steps sum exactly to the observed treatment value.

![Subsidy vs benefit](../charts/10_subsidy_vs_incremental.png)
**Answers.** (1) Treatment generated **{n0(ec['extra_orders_total'])} additional night orders** ({ec['extra_orders_per_customer']:.4f} per customer). (2) **{inr(ec['fee_sacrificed_total'],0)}** of delivery fees were waived. (3) Extra orders generated **{inr(ec['extra_order_margin_total'],0)}** of contribution before fee. (4) Contribution per assigned customer **decreased by {inr(ec['shortfall_per_customer'])}**, a total shortfall of **{inr(-ec['vc_diff_total'],0)}** over 8 weeks for the {n0(gT['customers'])} treated customers. (5) The incremental contribution per additional order is **{inr(ec['incremental_vc_per_extra_order'],0)}** (bootstrap 95% CI {inr(ec['incr_vc_per_extra_order_ci'][0],0)} to {inr(ec['incr_vc_per_extra_order_ci'][1],0)}): each extra order *cost* about Rs {-ec['incremental_vc_per_extra_order']:.0f} of contribution once the subsidy on baseline orders is included. (6) Recovering the subsidy needs {ec['needed_extra_orders_per_customer']:.3f} extra orders per customer, an order-frequency lift of **{pc(ec['needed_lift_pct'],0)}** (= Rs 25 / Rs {ec['margin_exfee_per_incremental_order']:.2f} per order, independent of the baseline rate) against **{pc(ec['observed_lift_pct'],1)}** observed. (7) **Free night delivery is not financially sustainable at current conditions**; at the steady-state response (weeks 5 to 8: {ph2.orders_diff_per_customer_week:+.4f} orders per customer-week, {pc(ph2.orders_diff_per_customer_week/ctl_wk_orders*100,1)} of the control rate) the subsidy costs about {inr(ss_total_loss_week,0)} of contribution per week across the treatment half.

### 18.2 Fee strategies (simulations, not experiment results)
![Fee scenarios](../charts/20_fee_scenarios.png)
Only Rs 25 (control) and Rs 0 (treatment) were observed. For intermediate fees, orders per customer are *assumed* to move between the two observed points under three response shapes, and contribution per customer = orders x (contribution per order before fee + fee).
{tbl(pd.DataFrame({'Night fee': [f'Rs {f_}' + (' (observed: control)' if f_ == 25 else ' (observed: treatment)' if f_ == 0 else '') for f_ in [25, 20, 15, 10, 5, 0]],
 'Linear response: contribution / customer': [inr(lin.loc[f_,'vc_per_customer']) for f_ in [25, 20, 15, 10, 5, 0]], 'Front-loaded response': [inr(fro.loc[f_,'vc_per_customer']) for f_ in [25, 20, 15, 10, 5, 0]], 'Steady-state response (weeks 5-8)': [inr(ste.loc[f_,'vc_per_customer']) for f_ in [25, 20, 15, 10, 5, 0]],
 'Orders / customer needed to match Rs 25': [f"{lin.loc[f_,'orders_needed_to_match_control']:.3f}" for f_ in [25, 20, 15, 10, 5, 0]], 'Orders / customer assumed (linear)': [f"{lin.loc[f_,'orders_per_customer']:.3f}" for f_ in [25, 20, 15, 10, 5, 0]]}))}
Under all three assumed shapes every reduced fee earns less contribution per customer than Rs 25: even the most favourable (front-loaded) curve gives {inr(fro.loc[15,'vc_per_customer'])} at Rs 15 and {inr(fro.loc[10,'vc_per_customer'])} at Rs 10, versus {inr(lin.loc[25,'vc_per_customer'])}. A reduced fee only pays if demand were far more responsive to small fee cuts than the Rs 0 result implies; that has not been tested. Fees *above* Rs 25 were also never tested, so Rs 25 is not shown to be optimal. **Targeted free delivery** cannot be simulated from this data: no segment's measured response approaches the required {pc(ss_ratio*100,0)} lift, and the segment differences are not statistically established.

## 19. Key findings

{tbl(pd.DataFrame([
 ['1. Did free delivery increase night conversion?', f"No: {cv.abs_effect:+.2f} pp", f"{pc(cv.treatment)} vs {pc(cv.control)}; CI {cv.ci_low:+.2f} to {cv.ci_high:+.2f}", f"Not significant (p = {cv.p_value:.2f})", 'It did not recruit more night customers within 8 weeks.'],
 ['2. Did it increase ordering frequency?', f"Yes: {fo.relative_lift_pct:+.1f}%", f"{fo.treatment:.4f} vs {fo.control:.4f} per customer; {n0(ec['extra_orders_total'])} extra orders", f"Significant (p {pv(fo.p_value)}); but fading", 'More orders, concentrated in the first weeks.'],
 ['3. Did it change AOV?', 'No', f"{inr(aoE.treatment)} vs {inr(aoE.control)}", f"Not significant (p = {aoE.p_value:.2f})", 'Baskets are unchanged; the extra volume is more orders.'],
 ['4. Did it increase GMV per assigned customer?', f"Yes: {gmE.relative_lift_pct:+.1f}%", f"{inr(gmE.treatment)} vs {inr(gmE.control)}", f"Significant (p {pv(gmE.p_value)})", 'Revenue growth is real but low margin.'],
 ['5. Did it change variable contribution per customer?', f"Reduced: {vcE.relative_lift_pct:.1f}%", f"{inr(vcE.treatment)} vs {inr(vcE.control)}; CI {vcE.ci_low:.2f} to {vcE.ci_high:.2f}", f"Significant (p {pv(vcE.p_value)})", 'Each treated customer is worth about Rs 12 less.'],
 ['6. Was the effect statistically significant?', 'Orders, GMV, contribution: yes. Conversion, AOV: no', 'See section 14', 'Holm-adjusted for the three primary outcomes', 'Conclusions are not sensitive to multiplicity.'],
 ['7. Was it economically meaningful?', f"Yes, negatively: {inr(-ec['vc_diff_total'],0)} lost", f"fee waived {inr(ec['fee_sacrificed_total'],0)} vs {inr(ec['extra_order_margin_total'],0)} earned", 'Bootstrap CI excludes zero', 'The subsidy destroys value at any plausible volume.'],
 ['8. Did the effect persist across weeks?', 'Order effect: no. Cost: yes', f"week 1 {wk1.orders_diff:+.3f} -> week 8 {o8:+.4f}; contribution gap {inr(wk1.vc_diff)} -> {inr(wk8.vc_diff)}", f"Interaction p {pv(iO.interaction_p)}", 'Novelty effect on orders; permanent cost.'],
 ['9. Did customers develop repeat night behaviour?', 'Briefly more repeat', f"2+ orders {t2.abs_effect:+.2f} pp; 3+ {t3.abs_effect:+.2f} pp", f"Significant overall; effect concentrated early", 'Repeat boost did not outlast the offer in weekly data.'],
 ['10. Which cities / segments benefited most?', f"None gained; least loss: {best_vc_city}, {least_bad.segment}", f"Contribution effect negative, CI below zero, in every city and segment", 'Subgroup tests exploratory; heterogeneity not established', 'There is no group worth targeting on current evidence.'],
 ['11. Did the subsidy generate sufficient incremental demand?', 'No', f"needed +{ec['needed_lift_pct']:.0f}% frequency, observed +{ec['observed_lift_pct']:.1f}%", 'Bootstrap CI for extra-order contribution excludes zero loss', 'Demand response is about one fifth of break-even.'],
 ['12. Continue, modify, target or stop?', '**Stop the blanket subsidy**', 'Sections 18 and 21', 'High for the Rs 0 vs Rs 25 contrast; low for untested alternatives', 'Restore Rs 25 and test narrower incentives.']],
 columns=['Question', 'Finding', 'Evidence', 'Statistical confidence', 'Business implication']))}

## 20. Risks, limitations and assumptions

- **Window:** 8 weeks. The order effect decayed within the window; whether a delayed or seasonal response exists is unknown. Cross-sectional adoption was the same by week 8, so no lasting habit is evident.
- **Contrast tested:** only Rs 0 vs Rs 25. Other fee levels and non-fee incentives are untested; section 18.2 is simulation.
- **Contribution is variable contribution** (M2 definitions); fixed store cost, overheads, acquisition cost and refund economics are separate. Refund scenario uses M2's assumption (22% margin lost on refunded GMV).
- **Interference:** customers share stores and riders; free-delivery demand could crowd service for control customers. Delivery-time effects by arm were not examined here. No sign of spillover into day orders ({do_.abs_effect:+.3f} per customer, p = {do_.p_value:.2f}).
- **Selection:** AOV, per-order contribution and refund rates are conditional on purchase and are not causal effects on all customers.
- **Subgroups** are exploratory; no historical night behaviour, device, or channel data exists.
- **Multiplicity:** primary family Holm-corrected; secondary outcomes, weekly tests and subgroups are not, and are labelled accordingly.
- **Weekly intervals** are uncorrected per-week intervals; formal interaction tests are the basis for the novelty conclusion.
- **Customers per group differ by 196** (within chance); per-customer metrics are used throughout.

## 21. Strategic recommendation

{tbl(pd.DataFrame([
 ['A. Free for everyone (continue)', f"Orders {fo.relative_lift_pct:+.1f}% over 8 weeks, about zero by week 8", f"{inr(nw['all_treat_cm']-nw['all_control_cm'],0)} night contribution per 8 weeks vs all-control (all customers)", 'Low', 'Strong (randomised)', 'Loses money every week; effect fades'],
 ['B. Reduced night fee', 'Unknown; assumed partial response', f"Every simulated fee below Rs 25 is below control ({inr(lin.loc[15,'diff_vs_control'])} to {inr(lin.loc[5,'diff_vs_control'])} per customer, linear)", 'Low', 'Weak (not tested)', 'Needs a higher-than-observed response'],
 ['C. Free for selected segments', 'No segment shows a positive effect', f"Needs a {pc(ss_ratio*100,0)} lift; best segment {max_seg.orders_lift_pct:.0f}%", 'Medium (targeting, eligibility)', 'Weak (exploratory subgroups)', 'Targeting noise; cannibalising paying customers'],
 ['D. Free in selected cities', 'No city differs reliably', f"Every city negative ({inr(cities.vc_effect.min())} to {inr(cities.vc_effect.max())})", 'Medium', 'Weak', 'Fairness, arbitrage across cities'],
 ['**E. Stop the subsidy (restore Rs 25)**', f"Loses the transient order lift ({pc(ph1.orders_diff_per_customer_week/ctl_wk_orders*100,0)} of control in weeks 1-4, about {pc(ph2.orders_diff_per_customer_week/ctl_wk_orders*100,0)} in weeks 5-8)", f"Recovers about {inr(ss_total_loss_week,0)} per week at steady state ({inr(-ec['vc_diff_total'],0)} over the 8 weeks for the treated half)", 'Lowest', 'Strong for Rs 0 vs Rs 25', 'Short-term complaint; small volume loss']],
 columns=['Option', 'Expected customer impact', 'Contribution impact', 'Operational complexity', 'Evidence strength', 'Main risk']))}
**Recommendation: Option E: stop the blanket free night delivery and return to the Rs 25 fee.** *Evidence:* the offer lowered contribution per customer in all eight weeks, no city or segment gained, the break-even order lift (about {pc(ec['needed_lift_pct'],0)}) is four times the overall response and far above the end-of-experiment response (about zero), and conversion did not change. *Expected benefit:* about {inr(ss_total_loss_week,0)} per week of contribution at the treatment group's current scale (steady-state estimate), or {inr(-ec['vc_diff_total'],0)} over an eight-week period like the observed one; if all customers were on the offer, the avoided loss scales to roughly twice that. *Main risk:* a short-term dip in night orders (up to the early-weeks response) and some customer pushback; the measured steady-state order effect is small ({pc(ph2.orders_diff_per_customer_week/ctl_wk_orders*100,1)} of the control rate), so the volume at stake is limited. *Evidence is insufficient* for B, C or D, so we recommend a further controlled experiment rather than assuming an answer.

## 22. Implementation and monitoring plan

1. **Restore the Rs 25 night fee for all customers** (or wind down gradually over one to two weeks and tell customers).
2. **Monitor weekly, night only:** orders per customer, conversion, contribution per customer, refund rate, on-time delivery, complaints, and the day-order volume of previously treated customers (checks for churn or spillover).
3. **Guardrails:** pause and review if night conversion falls by more than the early-week lift magnitude (about {wk1.conv_diff_pp:.1f} pp) or day orders per customer fall by more than {abs(do_.ci_low):.2f}.
4. **Next experiment (recommended):** a three-arm test against the Rs 25 control: (i) Rs 10 to 15 night fee, (ii) free delivery only on baskets above a threshold (to remove the break-even problem of small baskets, M2), (iii) a time-limited first-order free-delivery offer for customers with no prior night order. Pre-register the primary metric (contribution per assigned customer) and analyse by weeks since assignment with a decay test. At the current size ({n0(gT['customers'])} and {n0(gC['customers'])} customers) a test can detect a contribution difference of about {inr(mde,1)} per customer at 80% power (standard deviation {inr(sd_vc,0)}), so three arms of at least this size are needed. Run at least 8 weeks (12 if affordable) and analyse by weeks since assignment with a decay test.

## 23. Appendix A: Statistical methodology

- **Population and unit:** customer (randomisation unit); all orders aggregated to one row per customer; zeros retained.
- **Conversion:** p1, p0 = converters / assigned; difference with Wald 95% CI; z = diff / sqrt(pp(1-pp)(1/n1+1/n0)) with pooled pp; relative lift with a log risk-ratio CI.
- **Means per customer (frequency, GMV, contribution, fee revenue):** Welch t-test, df by Welch-Satterthwaite, two-sided p, CI = diff +/- t(0.975, df) x SE. Customer-level bootstrap (resample customers within group, {4000:,} resamples, seed {20261225}) as a robustness check; percentile 95% CI.
- **Ratios (AOV, contribution per order, margin, refund rate):** ratio of sums; customer-clustered bootstrap; two-sided p from the bootstrap distribution of the difference.
- **Holm correction:** applied to the three primary p-values. Subgroup interaction tests: Wald tests of treatment x segment terms (HC1 errors), Bonferroni threshold {R['bonf']:.4f} for {len(hint)} tests.
- **SRM:** chi-square goodness of fit against 50:50, 1 df. **Balance:** SMD = (mean_T - mean_C) / sqrt((var_T + var_C)/2); for proportions the Bernoulli variance; omnibus likelihood-ratio test from a logistic regression of assignment on baseline covariates.
- **Weekly models:** OLS on the customer-week panel with clustered standard errors by customer; outcome ~ T + week + T x week (week = 0..7) and a categorical-week model with a joint Wald test of the 7 treatment x week interaction terms. Linear probability model for the 0/1 conversion outcome.
- **Bridge:** C = o_C (m_C + 25); T = o_T m_T; T - C = (o_T - o_C) m_T + o_C (m_T - m_C) - 25 o_C where o = orders per customer and m = contribution per order before fee. Exact identity (checked to 1e-9).
- **Required lift** for break-even: 25 o_C / m_T extra orders per customer, equal to 25 / m_T of o_C.

## 24. Appendix B: Data dictionary

{tbl(pd.DataFrame([
 ['dim_experiment_assignment.customer_id, experiment_group, assigned_at', 'Customer key, `free_delivery` or `control`, assignment date (2026-09-28)', 'M1 cleaned'],
 ['dim_customers.city, signup_date', 'Customer city; signup date (used for tenure = days from signup to 2026-09-28)', 'M1 cleaned'],
 ['fact_orders.order_id, customer_id, store_id', 'Delivered order keys (test orders excluded)', 'M1 cleaned'],
 ['fact_orders.created_at_ist', 'Order time in IST (UTC converted in M1); drives night band (hour < 4), week since assignment, pre/post split', 'M1 cleaned'],
 ['fact_orders.gmv, discount, delivery_fee', 'Basket value, discount, fee charged (Rs 0 treatment night, Rs 25 control night, Rs 15 day)', 'M1 cleaned'],
 ['fact_refunds.original_order_id, gmv', 'Refund (negative GMV) linked to the original order; attributed to the original order', 'M1 cleaned'],
 ['cost_sheet.json; cost_rider_by_hour.csv', '22% margin, Rs 7 packaging, Rs 2,300 night-store cost; rider cost by hour', 'Raw dataset'],
 ['orders, conv, gmv, net_rev, fee_rev, rider, pack, vc', 'Customer-level sums of eligible night orders (derived)', 'M4'],
 ['pre_orders, pre_gmv, pre_refunds, tenure_days', 'Baseline covariates from orders before 2026-09-28 and signup date (derived)', 'M4'],
 ['week', 'Week since assignment = floor(days since 2026-09-28 / 7) + 1', 'M4']], columns=['Field(s)', 'Meaning', 'Source']))}

## 25. Appendix C: SQL and Python reproducibility

- **Python:** `code/m4_analysis.py` (validation, ITT metrics, tests, bootstrap, weekly models, heterogeneity, economics), `code/m4_charts.py` (all charts), `code/build_m4_report.py` (this report). Libraries: pandas, NumPy, SciPy, statsmodels, matplotlib. Seeds fixed; rerunning reproduces every number.
- **SQL (MySQL 8.0.46, executed):** `sql/m4_00_setup.sql` plus `m4_01` to `m4_05` (assignment and SRM, ITT metrics, weekly metrics, baseline, city). `code/run_sql_compare_m4.py` loads the data, runs each file and compares with Python: **{cmp_['values_compared']} values compared, {cmp_['mismatches']} mismatches.** Bootstrap, Welch p-values, regressions and charts are Python-only (MySQL has no such functions); the SQL checks the underlying sums and means.
- **Run:** `python code/m4_analysis.py && python code/m4_charts.py && python code/run_sql_compare_m4.py && python code/build_m4_report.py`.
- **Key SQL (customer-level ITT, zero-order customers kept via LEFT JOIN):**
```sql
WITH n AS (SELECT customer_id, COUNT(*) AS orders, SUM(gmv) AS gmv, SUM(vc) AS vc
           FROM v_orders WHERE is_night AND post GROUP BY customer_id)
SELECT e.experiment_group, COUNT(*) AS customers, 100*AVG(COALESCE(n.orders,0) > 0) AS conversion,
       AVG(COALESCE(n.orders,0)) AS orders_per_customer, AVG(COALESCE(n.gmv,0)) AS gmv_per_customer, AVG(COALESCE(n.vc,0)) AS vc_per_customer
FROM dim_experiment_assignment e LEFT JOIN n ON n.customer_id = e.customer_id GROUP BY e.experiment_group;
```
'''
def fix_tables(t):
    out, prev = [], ''
    for ln in t.split('\n'):
        is_li = bool(__import__('re').match(r'^(- |\d+\. )', ln)); prev_li = bool(__import__('re').match(r'^(- |\d+\. |   )', prev))
        if ln.startswith('|') and prev.strip() and not prev.startswith('|'): out.append('')
        elif is_li and prev.strip() and not prev_li: out.append('')
        out.append(ln); prev = ln
    return '\n'.join(out)
md = fix_tables(md)
(RP/'M4_Experiment_Readout_Report.md').write_text(md); print('report', len(md))

# ---------------------------------------------------------------- statistical results appendix (Deliverable 4)
app = E.reset_index()[['metric', 'family', 'treatment', 'control', 'abs_effect', 'ci_low', 'ci_high', 'relative_lift_pct', 'test', 'statistic', 'p_value', 'p_holm_primary', 'unit']].copy()
app['conclusion'] = np.where(app.p_value < .05, 'Statistically significant', 'Not significant'); app.to_csv(RP/'M4_Statistical_Results_Appendix.csv', index=False, float_format='%.6f')
# ---------------------------------------------------------------- one-page executive decision summary (Deliverable 5)
ex = f"""# M4 Executive Decision Summary: free night delivery

**Decision requested:** keep, change, target or stop the free night delivery offer (night fee Rs 0 vs Rs 25).
**Recommendation: STOP the blanket subsidy and restore the Rs 25 night fee; test a narrower incentive before reinstating any discount.**

| Result (8 weeks, ITT, {n0(R['n']['assigned'])} customers) | Free delivery | Control | Effect (95% CI) | p |
|---|---:|---:|---|---|
| Night conversion | {pc(cv.treatment)} | {pc(cv.control)} | {cv.abs_effect:+.2f} pp ({cv.ci_low:+.2f} to {cv.ci_high:+.2f}) | {pv(cv.p_value)} |
| Night orders per customer | {fo.treatment:.4f} | {fo.control:.4f} | {fo.relative_lift_pct:+.1f}% ({fo.ci_low:+.4f} to {fo.ci_high:+.4f}) | {pv(fo.p_value)} |
| Night GMV per customer | {inr(gmE.treatment)} | {inr(gmE.control)} | {gmE.relative_lift_pct:+.1f}% | {pv(gmE.p_value)} |
| **Contribution per customer** | **{inr(vcE.treatment)}** | **{inr(vcE.control)}** | **{inr(vcE.abs_effect)} ({vcE.ci_low:+.2f} to {vcE.ci_high:+.2f})** | **{pv(vcE.p_value)}** |

**Why stop**
- Free delivery did not raise the share of customers ordering at night ({cv.abs_effect:+.2f} pp, not significant); it made existing night buyers order more, mostly in the first weeks.
- The order lift **faded to {o8:+.4f} per customer by week 8** (interaction p < 0.0001); the contribution gap **persisted every week** and widened to {inr(wk8.vc_diff)} per customer-week.
- Waived fees: {inr(ec['fee_sacrificed_total'],0)}; margin earned on the {n0(ec['extra_orders_total'])} extra orders: {inr(ec['extra_order_margin_total'],0)}; net shortfall {inr(-ec['vc_diff_total'],0)} for the treated half in 8 weeks ({inr(ec['incremental_vc_per_extra_order'],0)} per extra order).
- Break-even needs a {pc(ec['needed_lift_pct'],0)} lift in order frequency; observed {pc(ec['observed_lift_pct'],1)} (about zero at the end). No city or segment is close; none is positive.
- Weekly cost at steady state is about {inr(ss_total_loss_week,0)}; with all customers on the offer the avoided loss is about twice that. Fixed store cost is shared and unaffected.

**Main risk:** a short dip in night orders after the fee returns (the measured steady-state effect is small); **evidence limit:** only Rs 0 vs Rs 25 and 8 weeks were tested.
**Next steps:** (1) restore Rs 25; (2) monitor night orders, conversion, contribution per customer and day orders weekly; (3) run a pre-registered 3-arm test (reduced fee, basket-threshold free delivery, first-night-order offer) with contribution per customer as the primary metric.

*Validity: sample ratio check passed (p = {s['p']:.2f}); baseline balance max |SMD| {B['max_abs_smd']:.3f}; fee policy followed on 100% of night orders; all numbers re-computed in MySQL 8.0 ({cmp_['mismatches']} mismatches in {cmp_['values_compared']} values).*
"""
(RP/'M4_Executive_Decision_Summary.md').write_text(fix_tables(ex))
# ---------------------------------------------------------------- QA checklist (Deliverable 6)
qa = f"""# M4 Quality Assurance Checklist

Each line says what was checked and where the evidence is. Status reflects checks that were executed.

| # | Check | Status | Evidence |
|---|---|---|---|
| 1 | All figures reconcile with source data | PASS | {R['validation']['passed']}/{R['validation']['total']} validation checks (`tables/validation_checks.csv`): customer-level orders, GMV and contribution tie to the order file; weekly totals tie to overall totals |
| 2 | Python and SQL agree | PASS | {cmp_['values_compared']} values, {cmp_['mismatches']} mismatches (`tables/sql_python_comparison.csv`, MySQL 8.0.46 executed) |
| 3 | Denominators correct and reported | PASS | every table states its denominator; all outcome rates use all {n0(R['n']['assigned'])} assigned customers |
| 4 | Intention-to-treat followed | PASS | zero-order customers retained ({n0(gT['non_converters']+gC['non_converters'])} customers with no night order); no redemption-based comparison |
| 5 | Order rows never treated as independent | PASS | customer-level means; AOV, per-order and refund metrics use customer-clustered bootstrap; weekly models use customer-clustered errors |
| 6 | Statistical tests appropriate | PASS | two-proportion z, Welch t, bootstrap, clustered OLS; Holm for the primary family; Bonferroni threshold stated for subgroup tests |
| 7 | Randomisation audited | PASS | SRM p = {s['p']:.3f}; max |SMD| = {B['max_abs_smd']:.3f}; assignment unique; fee policy 100% followed |
| 8 | Charts use calculated values | PASS | `code/m4_charts.py` reads only `tables/*.csv` and `results.json`; no typed-in values |
| 9 | Conclusions match the evidence | PASS | the report build asserts the direction and significance of every headline claim (the build fails otherwise) |
| 10 | M1/M2/M3 definitions consistent | PASS | night = hour < 4 IST; net revenue, rider and packaging costs per M2; refunds on the original order; M3 headline numbers (0.7467 vs 0.6501; Rs 27.82 vs Rs 40.30) reproduced |
| 11 | Observed results separated from simulations | PASS | fee scenarios, network simulation, refund scenario and allocation sensitivity are labelled as simulations or scenarios |
| 12 | Assumptions and limitations documented | PASS | report sections 7.3 and 20 |
| 13 | Missing analyses disclosed | PASS | historical night behaviour and device/channel covariates unavailable; fees other than Rs 0 and Rs 25 untested; no data beyond 8 weeks |
| 14 | Fixed costs kept separate from the randomised comparison | PASS | section 13 (network simulation and allocation sensitivity only) |
| 15 | Weekly analysis uses a fixed cohort and complete weeks | PASS | 42,000 customers x 8 complete weeks (336,000-row panel, reconciled) |

Limit of this check: the M1, M2 and M3 reports were not re-audited beyond the figures M4 reproduces (customer-level orders, GMV and contribution match M2 and M3 exactly).
"""
(RP/'M4_QA_Checklist.md').write_text(fix_tables(qa)); print('summary + qa written')
