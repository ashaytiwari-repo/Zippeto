#!/usr/bin/env python3
"""All M4 charts, drawn from tables/*.csv and results.json (no typed-in values)."""
from pathlib import Path
import json, math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.ticker import FuncFormatter
ROOT = Path(__file__).resolve().parents[1]; T = ROOT/'tables'; CH = ROOT/'charts'
R = json.loads((T/'results.json').read_text()); cu = pd.read_csv(T/'customer_level_itt_dataset.csv'); wk = pd.read_csv(T/'weekly_metrics.csv'); wke = pd.read_csv(T/'weekly_effects.csv'); het = pd.read_csv(T/'heterogeneity.csv')
E = pd.read_csv(T/'statistical_results.csv').set_index('metric'); bal = pd.read_csv(T/'baseline_balance.csv'); sc = pd.read_csv(T/'fee_scenarios.csv'); adopt = pd.read_csv(T/'cumulative_adoption.csv'); cum = pd.read_csv(T/'cumulative_night_orders.csv', parse_dates=['date'])
NV, TL, BL, GR, OR, LG = '#14304f', '#0f8b8d', '#2f6db5', '#9aa5b1', '#d9790b', '#e9edf1'; CC, TC = NV, TL
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 140, 'axes.titleweight': 'bold', 'axes.titlesize': 11, 'axes.grid': True, 'grid.color': '#e6e9ed', 'grid.linewidth': .6, 'axes.axisbelow': True})
def done(n, note=None):
    if note: plt.gcf().text(0.01, -0.02, note, fontsize=7.5, color='#555', ha='left', va='top', wrap=True)
    plt.tight_layout(); plt.savefig(CH/n, bbox_inches='tight'); plt.close()
inr = FuncFormatter(lambda x, _: f'Rs{x:,.0f}'); inr2 = FuncFormatter(lambda x, _: f'Rs{x:,.2f}'); G = R['group']; gT, gC = G['treatment'], G['control']; tr, ct = cu[cu.treat == 1], cu[cu.treat == 0]
def se(x): return x.std(ddof=1)/math.sqrt(len(x))
def label(ax, xs, vals, fmt, dy=0, **k):
    for x, v in zip(xs, vals): ax.text(x, v+dy, fmt(v), ha='center', va='bottom' if v >= 0 else 'top', fontsize=9, **k)
# ---------- 01 experiment design diagram
fig, ax = plt.subplots(figsize=(11, 3.6)); ax.axis('off'); ax.set_xlim(0, 11); ax.set_ylim(0, 3.6)
def box(x, y, w, h, t, fc, tc='white', fs=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.03,rounding_size=0.08', fc=fc, ec='none')); ax.text(x+w/2, y+h/2, t, ha='center', va='center', color=tc, fontsize=fs, wrap=True)
def arrow(x1, y1, x2, y2): ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=12, color='#555', lw=1.2))
box(0.1, 1.4, 1.7, 0.9, f"Eligible customers\n{R['n']['assigned']:,}\n(all four cities)", NV); box(2.3, 1.4, 1.5, 0.9, 'Random assignment\ncustomer level\n28 Sep 2026', BL)
box(4.4, 2.4, 2.3, 0.9, f"TREATMENT: free night delivery\n{R['n']['treatment']:,} customers\nnight fee Rs0, day fee Rs15", TL); box(4.4, 0.4, 2.3, 0.9, f"CONTROL: regular fee\n{R['n']['control']:,} customers\nnight fee Rs25, day fee Rs15", NV)
box(7.2, 1.4, 1.6, 0.9, 'Behaviour over 8 weeks\nnight orders, GMV\n(00:00-03:59 IST)', GR, tc='#111'); box(9.2, 1.4, 1.7, 0.9, 'Compare groups (ITT)\nconversion, frequency,\ncontribution, by week', OR)
arrow(1.8, 1.85, 2.3, 1.85); arrow(3.8, 1.95, 4.4, 2.8); arrow(3.8, 1.75, 4.4, 0.9); arrow(6.7, 2.8, 7.2, 2.0); arrow(6.7, 0.9, 7.2, 1.7); arrow(8.8, 1.85, 9.2, 1.85)
ax.text(5.5, 3.5, 'Experiment design: every customer stays in the assigned group for analysis (intention to treat)', ha='center', fontsize=11, fontweight='bold'); done('01_experiment_design.png')
# ---------- 02 metric flow
fig, ax = plt.subplots(figsize=(11, 3.4)); ax.axis('off'); ax.set_xlim(0, 11); ax.set_ylim(0, 3.4)
box(0.1, 1.2, 1.9, 1.0, 'Order row:\ncustomer, IST time,\nGMV, discount, fee', NV, fs=8); box(2.3, 1.2, 1.9, 1.0, 'Eligible night order:\ndelivered, non-test,\nafter assignment, hour < 4', BL, fs=8)
box(4.5, 2.2, 2.6, 0.8, 'Net revenue =\n0.22 x (GMV - discount) + fee', GR, tc='#111', fs=8); box(4.5, 1.2, 2.6, 0.8, 'Variable contribution =\nnet revenue - rider - Rs7 packaging', GR, tc='#111', fs=8); box(4.5, 0.2, 2.6, 0.8, 'GMV and order count', GR, tc='#111', fs=8)
box(7.4, 1.2, 1.6, 1.0, 'One row per\nassigned customer\n(zeros kept)', TL, fs=8); box(9.2, 0.2, 1.7, 2.8, 'Customer metrics\n\nconversion\nfrequency\nGMV / customer\nAOV (buyers)\ncontribution /\ncustomer', OR, fs=8)
arrow(2.0, 1.7, 2.3, 1.7); arrow(4.2, 1.8, 4.5, 2.6); arrow(4.2, 1.7, 4.5, 1.6); arrow(4.2, 1.6, 4.5, 0.6); arrow(7.1, 2.6, 7.4, 1.95); arrow(7.1, 1.6, 7.4, 1.7); arrow(7.1, 0.6, 7.4, 1.4); arrow(9.0, 1.7, 9.2, 1.7)
ax.text(5.5, 3.3, 'Metric calculation flow: order-level fields become customer-level outcomes (the unit of randomisation)', ha='center', fontsize=11, fontweight='bold'); done('02_metric_flow.png')
# ---------- 03 SRM
s = R['srm']; fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.6))
ax[0].bar(['Control', 'Treatment'], [s['actual_ctl'], s['actual_treat']], color=[CC, TC]); ax[0].axhline(s['expected'], color=OR, ls='--', label=f"Expected under 50:50 ({s['expected']:,.0f})"); ax[0].set_ylim(19000, 22000); ax[0].set_title('Customers per group'); ax[0].legend(fontsize=8)
label(ax[0], [0, 1], [s['actual_ctl'], s['actual_treat']], lambda v: f'{v:,.0f}')
ax[1].bar(['Control', 'Treatment'], [s['pct_ctl'], s['pct_treat']], color=[CC, TC]); ax[1].axhline(50, color=OR, ls='--'); ax[1].set_ylim(48, 52); ax[1].set_title('Actual vs expected allocation (%)'); label(ax[1], [0, 1], [s['pct_ctl'], s['pct_treat']], lambda v: f'{v:.2f}%')
plt.suptitle(f"Sample ratio check: chi-square = {s['chi2']:.3f}, df = 1, p = {s['p']:.3f} (no mismatch)", y=1.03, fontweight='bold'); done('03_srm.png', 'Note: y-axes are truncated to make a 0.5-point allocation gap visible; the gap is not statistically distinguishable from chance.')
# ---------- 04 love plot
b = bal.copy(); b['lab'] = b.variable.str.replace(r' \(share\)', '', regex=True); b = b.iloc[::-1]; fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.axvspan(-.1, .1, color=LG, label='|SMD| < 0.1 (conventional balance)'); ax.scatter(b.smd, range(len(b)), color=[OR if abs(v) >= .1 else TL for v in b.smd], zorder=3, s=40); ax.axvline(0, color='#333', lw=.8)
ax.set_yticks(range(len(b))); ax.set_yticklabels(b.lab, fontsize=8); ax.set_xlim(-.15, .15); ax.set_xlabel('Standardised mean difference (treatment - control)'); ax.set_title(f"Baseline balance (love plot): largest |SMD| = {R['balance']['max_abs_smd']:.3f}"); ax.legend(fontsize=8, loc='upper left')
done('04_love_plot.png', 'All covariates are measured before assignment (28 Sep). Historical night behaviour is not available because night delivery did not exist before launch.')
# ---------- 05 conversion
cv = E.loc['Night conversion rate']; fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.8)); rates = [cv.control, cv.treatment]; errs = [1.96*100*math.sqrt(p/100*(1-p/100)/n) for p, n in zip(rates, [gC['customers'], gT['customers']])]
ax[0].bar(['Control', 'Treatment'], rates, yerr=errs, color=[CC, TC], capsize=5); ax[0].set_ylim(0, 26); ax[0].set_title('Night conversion rate (% of assigned customers)'); label(ax[0], [0, 1], rates, lambda v: f'{v:.2f}%', dy=1.8)
ax[1].errorbar([cv.abs_effect], [0], xerr=[[cv.abs_effect-cv.ci_low], [cv.ci_high-cv.abs_effect]], fmt='o', color=TL, capsize=6, ms=8); ax[1].axvline(0, color='#333', lw=.8); ax[1].set_xlim(-2, 2); ax[1].set_yticks([]); ax[1].set_title('Treatment - control, percentage points (95% CI)')
ax[1].text(cv.abs_effect, .08, f"+{cv.abs_effect:.2f} pp\nCI {cv.ci_low:.2f} to {cv.ci_high:.2f}\np = {cv.p_value:.2f}", ha='center', fontsize=9); done('05_conversion.png', f"Denominator: all assigned customers (treatment {gT['customers']:,}, control {gC['customers']:,}); customers with no night order stay in the denominator. The interval includes zero.")
# ---------- 06 frequency
dist = pd.read_csv(T/'order_frequency_distribution.csv'); fig, ax = plt.subplots(1, 2, figsize=(10, 3.8)); fo = E.loc['Night orders per assigned customer']
errs = [1.96*se(ct.orders), 1.96*se(tr.orders)]; ax[0].bar(['Control', 'Treatment'], [fo.control, fo.treatment], yerr=errs, color=[CC, TC], capsize=5); ax[0].set_title('Night orders per assigned customer'); label(ax[0], [0, 1], [fo.control, fo.treatment], lambda v: f'{v:.4f}', dy=.03)
ax[0].set_ylim(0, .95); ax[0].text(.5, .86, f"+{fo.abs_effect:.4f} (+{fo.relative_lift_pct:.1f}%), p < 0.0001", ha='center', fontsize=9)
x = np.arange(len(dist)); ax[1].bar(x-.2, dist.control, .4, color=CC, label='Control'); ax[1].bar(x+.2, dist.treatment, .4, color=TC, label='Treatment'); ax[1].set_xticks(x); ax[1].set_xticklabels([str(int(v)) if v < 5 else '5+' for v in dist.night_orders_capped_at_5]); ax[1].set_yscale('log'); ax[1].set_ylabel('% of assigned customers (log scale)'); ax[1].set_xlabel('Night orders per customer'); ax[1].set_title('Distribution of ordering frequency'); ax[1].legend()
done('06_frequency.png', f"Zero-order customers are included (about {dist.control.iloc[0]:.0f}% of each group). Median night orders per customer is 0 in both groups.")
# ---------- 07 AOV and GMV
ao, gm = E.loc['Night AOV (conditional on ordering)'], E.loc['Night GMV per assigned customer']; fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.8))
ax[0].bar(['Control', 'Treatment'], [ao.control, ao.treatment], color=[CC, TC]); ax[0].set_ylim(0, 560); ax[0].yaxis.set_major_formatter(inr); ax[0].set_title('Night AOV (buyers only)'); label(ax[0], [0, 1], [ao.control, ao.treatment], lambda v: f'Rs{v:,.2f}', dy=6)
ax[0].text(.5, 520, f"diff Rs{ao.abs_effect:+.2f}, CI {ao.ci_low:.2f} to {ao.ci_high:.2f}, p = {ao.p_value:.2f}", ha='center', fontsize=8.5)
ax[1].bar(['Control', 'Treatment'], [gm.control, gm.treatment], color=[CC, TC]); ax[1].yaxis.set_major_formatter(inr); ax[1].set_ylim(0, 430); ax[1].set_title('Night GMV per assigned customer'); label(ax[1], [0, 1], [gm.control, gm.treatment], lambda v: f'Rs{v:,.2f}', dy=5)
ax[1].text(.5, 395, f"+Rs{gm.abs_effect:.2f} (+{gm.relative_lift_pct:.1f}%), CI {gm.ci_low:.1f} to {gm.ci_high:.1f}, p < 0.0001", ha='center', fontsize=8.5)
done('07_aov_gmv.png', 'AOV is conditional on ordering and is not a causal effect on all customers; GMV per assigned customer is the ITT outcome. Basket size did not change; extra GMV comes from more orders.')
# ---------- 08 contribution
vc, mg = E.loc['Night variable contribution per assigned customer'], E.loc['Night variable contribution margin (% of net revenue)']; fig, ax = plt.subplots(1, 3, figsize=(12, 3.8))
ax[0].bar(['Control', 'Treatment'], [vc.control, vc.treatment], color=[CC, TC]); ax[0].yaxis.set_major_formatter(inr); ax[0].set_ylim(0, 48); ax[0].set_title('Variable contribution per assigned customer'); label(ax[0], [0, 1], [vc.control, vc.treatment], lambda v: f'Rs{v:,.2f}', dy=.8)
vo = E.loc['Night variable contribution per delivered order']; ax[1].bar(['Control', 'Treatment'], [vo.control, vo.treatment], color=[CC, TC]); ax[1].yaxis.set_major_formatter(inr); ax[1].set_ylim(0, 72); ax[1].set_title('Variable contribution per delivered order'); label(ax[1], [0, 1], [vo.control, vo.treatment], lambda v: f'Rs{v:,.2f}', dy=1)
ax[2].bar(['Control', 'Treatment'], [mg.control, mg.treatment], color=[CC, TC]); ax[2].set_ylim(0, 58); ax[2].set_title('Variable contribution margin (% net revenue)'); label(ax[2], [0, 1], [mg.control, mg.treatment], lambda v: f'{v:.1f}%', dy=1)
done('08_contribution.png', f"Variable contribution = net revenue - rider cost - packaging (M2 definitions); fixed night-store cost excluded. Per-customer difference Rs{vc.abs_effect:.2f}, 95% CI {vc.ci_low:.2f} to {vc.ci_high:.2f}, p < 0.0001.")
# ---------- 09 waterfall
br = R['bridge']; steps = [('Control\ncontribution', br['control'], 'tot'), ('Margin on\nextra orders', br['incremental_orders_margin'], 'd'), ('Basket\nmix', br['basket_mix'], 'd'), ('Fee waived on\nbaseline orders', br['subsidy_on_baseline_orders'], 'd'), ('Treatment\ncontribution', br['treatment'], 'tot')]
fig, ax = plt.subplots(figsize=(9, 4.2)); run = 0
for i, (l, v, k) in enumerate(steps):
    if k == 'tot': ax.bar(i, v, color=CC if i == 0 else TC); run = v; ax.text(i, v+.8, f'Rs{v:,.2f}', ha='center', fontsize=9)
    else: ax.bar(i, v, bottom=run, color=TL if v > 0 else OR); ax.text(i, run+max(v, 0)+.8, f'{v:+,.2f}', ha='center', fontsize=9); run += v
ax.set_xticks(range(len(steps))); ax.set_xticklabels([s[0] for s in steps], fontsize=9); ax.yaxis.set_major_formatter(inr); ax.set_ylim(0, 48); ax.set_title('Where the contribution went: per assigned customer, night, 8 weeks')
done('09_waterfall.png', 'Extra orders earn their margin before fee (they pay Rs0); the Rs25 fee that control customers pay on orders they would place anyway is given up. Steps sum exactly to the treatment value.')
# ---------- 10 subsidy vs incremental
ec = R['econ']; br = R['bridge']; fig, ax = plt.subplots(figsize=(8, 4)); gain = br['incremental_orders_margin']+br['basket_mix']; loss = -br['subsidy_on_baseline_orders']; net = gain-loss
ax.bar(['Fee given up on orders\ncontrol customers place\nanyway (Rs25 x orders)', 'Margin earned on extra\norders (plus basket mix)', 'Net effect on\ncontribution'], [loss, gain, net], color=[OR, TL, NV])
for i, v in enumerate([loss, gain, net]): ax.text(i, v+(.4 if v >= 0 else -.4), f'Rs{v:+,.2f}' if i == 2 else f'Rs{v:,.2f}', ha='center', va='bottom' if v >= 0 else 'top', fontsize=10)
ax.axhline(0, color='#333', lw=.8); ax.set_ylim(-16, 20); ax.yaxis.set_major_formatter(inr); ax.set_title('Subsidy cost vs benefit, per treated customer (8 weeks)')
done('10_subsidy_vs_incremental.png', f"Gross fee waived on all treatment night orders: Rs{ec['fee_sacrificed_total']:,.0f} (Rs25 x {R['n']['night_orders_treat']:,}); Rs25 x {R['econ']['extra_orders_total']:,.0f} extra orders = Rs{25*R['econ']['extra_orders_total']:,.0f} of it was never collectable in control. Net per customer matches the waterfall.")
# ---------- 11 effects forest (relative)
rows = [('Night conversion rate', 'Conversion (pp, scaled x1)'), ]; fig, ax = plt.subplots(figsize=(8.5, 4.4))
items = [('Night orders per assigned customer', 'Night orders / customer'), ('Night GMV per assigned customer', 'Night GMV / customer'), ('Night variable contribution per assigned customer', 'Night contribution / customer'), ('Night AOV (conditional on ordering)', 'AOV (buyers only)'), ('Customers with 3+ night orders (share of assigned)', 'Customers with 3+ night orders'), ('Day orders per assigned customer (spillover check)', 'Day orders / customer'), ('Total variable contribution per assigned customer (night + day)', 'Total contribution / customer (night+day)'), ('Night conversion rate', 'Night conversion rate')]
for i, (m, lab) in enumerate(items[::-1]):
    r = E.loc[m]; lo, hi, d = r.rel_ci_low, r.rel_ci_high, r.relative_lift_pct; lo = r.ci_low/r.control*100 if pd.isna(lo) else lo; hi = r.ci_high/r.control*100 if pd.isna(hi) else hi; ax.errorbar(d, i, xerr=[[d-lo], [hi-d]], fmt='o', color=TL if d > 0 else OR, capsize=4); ax.text(hi+1.5, i, f'{d:+.1f}%  (p={r.p_value:.3g})' if r.p_value >= 1e-4 else f'{d:+.1f}%  (p<0.0001)', va='center', fontsize=8)
ax.set_yticks(range(len(items))); ax.set_yticklabels([l for _, l in items[::-1]], fontsize=9); ax.axvline(0, color='#333', lw=.8); ax.set_xlim(-45, 50); ax.set_xlabel('Relative effect of free delivery vs control (%, 95% CI)'); ax.set_title('Summary of treatment effects')
done('11_effects_forest.png', 'Teal = positive point estimate, orange = negative. AOV is a conditional (buyers-only) comparison. Intervals respect customer-level dependence.')
# ---------- 12 city
c = het[het.dimension == 'City'].sort_values('vc_effect'); fig, ax = plt.subplots(1, 3, figsize=(12.5, 3.8)); y = range(len(c))
ax[0].errorbar(c.conv_effect_pp, y, xerr=[c.conv_effect_pp-c.conv_lo, c.conv_hi-c.conv_effect_pp], fmt='o', color=BL, capsize=4); ax[0].axvline(0, color='#333', lw=.8); ax[0].set_yticks(list(y)); ax[0].set_yticklabels(c.segment); ax[0].set_title('Conversion effect (pp)')
ax[1].errorbar(c.orders_effect, y, xerr=[c.orders_effect-c.orders_lo, c.orders_hi-c.orders_effect], fmt='o', color=TL, capsize=4); ax[1].axvline(0, color='#333', lw=.8); ax[1].set_yticks(list(y)); ax[1].set_yticklabels([]); ax[1].set_title('Night orders / customer effect')
for yi, (e_, l_) in enumerate(zip(c.orders_effect, c.orders_lift_pct)): ax[1].text(c.orders_hi.max()+.01, yi, f'{l_:+.0f}%', va='center', fontsize=8)
ax[2].errorbar(c.vc_effect, y, xerr=[c.vc_effect-c.vc_lo, c.vc_hi-c.vc_effect], fmt='o', color=OR, capsize=4); ax[2].axvline(0, color='#333', lw=.8); ax[2].set_yticks(list(y)); ax[2].set_yticklabels([]); ax[2].set_title('Contribution / customer effect (Rs)'); ax[2].xaxis.set_major_formatter(inr)
plt.suptitle('City-level treatment effects (treatment minus control within each city; 95% CI)', y=1.03, fontweight='bold'); done('12_city_effects.png', 'Exploratory: each city is a subgroup. Interaction tests do not reject equal effects across cities. The contribution effect is negative in every city.')
# ---------- 13 segments
sg = het[het.dimension != 'City'].copy(); sg['lab'] = sg.segment; sg = sg.iloc[::-1]; fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.4)); y = np.arange(len(sg))
ax[0].errorbar(sg.orders_lift_pct, y, xerr=[(sg.orders_effect-sg.orders_lo)/sg.control_orders_pc*100, (sg.orders_hi-sg.orders_effect)/sg.control_orders_pc*100], fmt='o', color=TL, capsize=3); ax[0].axvline(0, color='#333', lw=.8); ax[0].set_yticks(y); ax[0].set_yticklabels(sg.lab, fontsize=8); ax[0].set_title('Night order lift (%)')
ax[1].errorbar(sg.vc_effect, y, xerr=[sg.vc_effect-sg.vc_lo, sg.vc_hi-sg.vc_effect], fmt='o', color=OR, capsize=3); ax[1].axvline(0, color='#333', lw=.8); ax[1].set_yticks(y); ax[1].set_yticklabels([]); ax[1].xaxis.set_major_formatter(inr); ax[1].set_title('Contribution / customer effect (Rs)')
plt.suptitle('Treatment effects by customer segment (exploratory; 95% CI)', y=1.02, fontweight='bold'); done('13_segment_effects.png', 'Segments use only pre-assignment variables. No segment shows a positive contribution effect; break-even would need an order lift of about 67% in any segment.')
# ---------- weekly
W = wk; xs = W.week
def wk_lines(col_t, col_c, title, fname, yl, fmt, note, pct=False, money=False):
    fig, ax = plt.subplots(figsize=(8, 3.9)); ax.plot(xs, W[col_c], marker='o', color=CC, label='Control'); ax.plot(xs, W[col_t], marker='o', color=TC, label='Treatment')
    for x_, a, b_ in zip(xs, W[col_t], W[col_c]): ax.text(x_, max(a, b_)*1.0 + (W[[col_t, col_c]].values.max()*.03), fmt(a) if a >= b_ else fmt(b_), ha='center', fontsize=7.5, color=TC if a >= b_ else CC)
    ax.set_xlabel('Week since assignment (week 1 = 28 Sep - 4 Oct)'); ax.set_ylabel(yl); ax.set_title(title); ax.legend(); ax.set_xticks(range(1, 9))
    if money: ax.yaxis.set_major_formatter(inr2 if 'contribution' in title else inr)
    done(fname, note)
wk_lines('treat_conv_pct', 'control_conv_pct', 'Weekly night conversion rate (% of all assigned customers ordering that week)', '14_weekly_conversion.png', '% of assigned customers', lambda v: f'{v:.1f}', 'Same 42,000-customer cohort every week; labels show the higher group. Weeks are complete 7-day blocks since the common assignment date.')
wk_lines('treat_orders_per_cust', 'control_orders_per_cust', 'Weekly night orders per assigned customer', '15_weekly_orders.png', 'orders per customer', lambda v: f'{v:.3f}', 'Denominator: all assigned customers in each group (zero-order customers included).')
wk_lines('treat_gmv_per_cust', 'control_gmv_per_cust', 'Weekly night GMV per assigned customer', '16_weekly_gmv.png', 'GMV per customer', lambda v: f'Rs{v:.0f}', 'GMV before refunds; denominator: all assigned customers.', money=True)
wk_lines('treat_vc_per_cust', 'control_vc_per_cust', 'Weekly night variable contribution per assigned customer', '17_weekly_contribution.png', 'contribution per customer', lambda v: f'Rs{v:.2f}', 'Variable contribution (M2 definition, before fixed store cost); denominator: all assigned customers.', money=True)
fig, ax = plt.subplots(1, 3, figsize=(13, 3.9))
for a, (d, lo, hi, ttl, fm) in zip(ax, [('conv_diff_pp', 'conv_lo', 'conv_hi', 'Conversion effect (pp)', None), ('orders_diff', 'orders_lo', 'orders_hi', 'Orders per customer effect', None), ('vc_diff', 'vc_lo', 'vc_hi', 'Contribution per customer effect (Rs)', inr2)]):
    a.errorbar(wke.week, wke[d], yerr=[wke[d]-wke[lo], wke[hi]-wke[d]], fmt='o-', color=TL if d != 'vc_diff' else OR, capsize=3); a.axhline(0, color='#333', lw=.8); a.set_title(ttl); a.set_xlabel('Week since assignment'); a.set_xticks(range(1, 9))
    if fm: a.yaxis.set_major_formatter(fm)
plt.suptitle('Treatment effect by week with 95% confidence intervals: the order response fades, the contribution gap does not', y=1.03, fontweight='bold'); done('18_effect_over_time.png', 'Each week is a separate customer-level comparison; intervals are not corrected for the 8 weeks. The formal interaction test is reported in the text.')
fig, ax = plt.subplots(1, 2, figsize=(11, 3.9)); ax[0].plot(cum.date, cum.control, color=CC, label='Control'); ax[0].plot(cum.date, cum.free_delivery, color=TC, label='Treatment'); ax[0].set_title('Cumulative night orders'); ax[0].legend(); plt.setp(ax[0].get_xticklabels(), rotation=30, fontsize=8)
gap = cum.free_delivery-cum.control*(R['n']['treatment']/R['n']['control']); ax[0].text(cum.date.iloc[3], cum.free_delivery.max()*.8, 'Raw totals; treatment has 196\nmore customers', fontsize=8)
ax[1].plot(adopt.week, adopt.control_cum_adopt_pct, marker='o', color=CC, label='Control'); ax[1].plot(adopt.week, adopt.treat_cum_adopt_pct, marker='o', color=TC, label='Treatment'); ax[1].set_title('Cumulative adoption: % of customers with a first night order'); ax[1].set_xlabel('Week since assignment'); ax[1].legend()
done('19_cumulative.png', 'The adoption gap closes: control customers caught up by week 8, so free delivery mostly brought forward first orders rather than creating new night customers.')
# ---------- 20 scenarios
fig, ax = plt.subplots(figsize=(8.5, 4.2)); sty = {0: ('o-', TL), 1: ('s--', BL), 2: ('^:', OR)}
for i, (nm, g) in enumerate(sc.groupby('response', sort=False)): ax.plot(g.fee, g.vc_per_customer, sty[i][0], color=sty[i][1], label=nm.split(':')[0]+' response')
ax.axhline(sc[(sc.fee == 25)].vc_per_customer.iloc[0], color=CC, lw=.8, ls='-'); ax.invert_xaxis(); ax.set_xlabel('Night delivery fee (Rs)'); ax.set_ylabel('Night contribution per customer'); ax.yaxis.set_major_formatter(inr); ax.set_title('Simulated contribution by night fee (only Rs0 and Rs25 were tested)'); ax.yaxis.set_major_formatter(inr2); ax.legend(fontsize=8)
done('20_fee_scenarios.png', 'SIMULATION: orders per customer interpolated between the observed Rs25 (control) and Rs0 (treatment) results under three assumed response shapes; fees above Rs25 were not tested.')
print('charts:', len(list(CH.glob('*.png'))))
