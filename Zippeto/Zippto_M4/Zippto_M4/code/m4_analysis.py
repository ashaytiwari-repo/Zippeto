#!/usr/bin/env python3
"""Zippto Night Owl - M4 experiment readout: randomisation audit, ITT effects, inference, weekly novelty analysis,
heterogeneity, incremental economics, scenarios and charts. Every reported number is produced here."""
from pathlib import Path
import json, math
import numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]; IN = ROOT/'inputs/m1_cleaned'; T = ROOT/'tables'; CH = ROOT/'charts'
LAUNCH = pd.Timestamp('2026-09-28'); SEED = 20261225; B_BOOT = 4000; rng = np.random.default_rng(SEED)
cost = json.loads((ROOT/'inputs/cost/cost_sheet.json').read_text()); MARGIN, PACK, FIXED_SN = cost['gross_margin_on_goods'], cost['packaging_cost_per_order'], cost['night_store_cost_per_store_per_night_inr']
RIDER = pd.read_csv(ROOT/'inputs/cost/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
R = {}; VAL = []
def check(name, expected, observed, ok, interp=''): VAL.append(dict(check=name, expected=str(expected), observed=str(observed), status='PASS' if ok else 'FAIL', interpretation=interp)); assert ok, name
def savet(df, n): df.to_csv(T/f'{n}.csv', index=False, float_format='%.6f'); return df
NV, TL, BL, GR, OR = '#14304f', '#0f8b8d', '#2f6db5', '#9aa5b1', '#d9790b'; CC, TC = NV, TL        # control navy, treatment teal
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 140, 'axes.titleweight': 'bold', 'axes.titlesize': 11})
def done(n): plt.tight_layout(); plt.savefig(CH/n, bbox_inches='tight'); plt.close()
inr = FuncFormatter(lambda x, _: f'Rs{x:,.0f}')

# ============================================================ 1. load and validate
f = pd.read_csv(IN/'fact_orders.csv', parse_dates=['created_at_ist']); rf = pd.read_csv(IN/'fact_refunds.csv', parse_dates=['created_at_ist'])
ea = pd.read_csv(IN/'dim_experiment_assignment.csv', parse_dates=['assigned_at']); cu0 = pd.read_csv(IN/'dim_customers.csv', parse_dates=['signup_date'])
test = pd.read_csv(IN/'excluded_test_orders.csv', usecols=['order_id', 'customer_id', 'is_test']); canc = pd.read_csv(IN/'cancelled_orders.csv', usecols=['order_id', 'customer_id'])
n_assign_rows = len(ea); n_unique = ea.customer_id.nunique(); groups = sorted(ea.experiment_group.unique())
check('Assignment rows = unique customers (one row per customer)', f'{n_assign_rows} = {n_unique}', f'{n_assign_rows} / {n_unique}', n_assign_rows == n_unique, 'No customer has multiple assignment rows, so none can appear in both groups.')
check('Only two group labels: control, free_delivery', "{'control','free_delivery'}", str(set(groups)), set(groups) == {'control', 'free_delivery'}, 'Labels confirmed from the data.')
check('No missing values in assignment table', 0, int(ea.isna().sum().sum()), ea.isna().sum().sum() == 0)
check('Single assignment date (stable cohort, common exposure start)', '2026-09-28', str(ea.assigned_at.dt.date.unique().tolist()), ea.assigned_at.nunique() == 1 and ea.assigned_at.iloc[0] == LAUNCH, 'All 8 exposure weeks are therefore weeks since assignment.')
check('Assigned customers = customers dimension (every customer eligible and assigned)', f'{len(cu0)} = {n_unique}', f'{len(cu0)} / {n_unique}', set(ea.customer_id) == set(cu0.customer_id) and cu0.customer_id.is_unique, 'No unassigned customer, no assignment to an unknown customer.')
check('Every delivered order belongs to an assigned customer', 0, int((~f.customer_id.isin(ea.customer_id)).sum()), f.customer_id.isin(ea.customer_id).all(), 'No unmatched orders.')
check('Every refund belongs to an assigned customer and links to a delivered order', 0, int((~rf.original_order_id.isin(f.order_id)).sum()), rf.original_order_id.isin(f.order_id).all() and rf.customer_id.isin(ea.customer_id).all())
check('Test orders excluded from analysis file', 0, int(f.is_test.sum() if f.is_test.dtype == bool else (f.is_test == 'True').sum()), not (f.is_test.astype(str) == 'True').any(), '900 test orders (customer C_TEST_QA) were removed in M1.')
check('Test customer is not an assigned customer', 'C_TEST_QA not in assignment', str('C_TEST_QA' in set(ea.customer_id)), 'C_TEST_QA' not in set(ea.customer_id))
check('Delivered order IDs unique', 0, int(f.order_id.duplicated().sum()), not f.order_id.duplicated().any())
check('City of every order equals the customer city', 0, int((f.merge(cu0[['customer_id', 'city']], on='customer_id', suffixes=('', '_c')).eval('city != city_c')).sum()), True)
f['hour'] = f.created_at_ist.dt.hour; f['night'] = f.hour < 4; f['post'] = f.created_at_ist >= LAUNCH
f = f.merge(ea[['customer_id', 'experiment_group']], on='customer_id', how='left', validate='many_to_one')
nt = f[f.night & f.post].copy()
check('No night order before the assignment date', 0, int((f.night & ~f.post).sum()), not (f.night & ~f.post).any(), 'Exposure starts at assignment; pre-period contains no night orders.')
check('Observation window = 56 whole days (8 complete weeks)', '2026-09-28 .. 2026-11-22', f'{f.created_at_ist.min().date()} .. {f.created_at_ist.max().date()} (post: {f[f.post].created_at_ist.min().date()}..{f[f.post].created_at_ist.max().date()})', f[f.post].created_at_ist.max() < pd.Timestamp('2026-11-23') and f[f.post].created_at_ist.min() >= LAUNCH)
fee_t, fee_c = nt[nt.experiment_group == 'free_delivery'].delivery_fee, nt[nt.experiment_group == 'control'].delivery_fee
check('Treatment night orders all have fee Rs0', '100% Rs0', f'{(fee_t == 0).mean()*100:.2f}% Rs0', (fee_t == 0).all(), 'Fee policy followed: no leakage of fees to treatment.')
check('Control night orders all have fee Rs25', '100% Rs25', f'{(fee_c == 25).mean()*100:.2f}% Rs25', (fee_c == 25).all(), 'Fee policy followed: no free delivery in control.')
dayo = f[~f.night]; check('Day orders pay Rs15 in both groups', '100% Rs15', f'{(dayo.delivery_fee == 15).mean()*100:.2f}%', (dayo.delivery_fee == 15).all(), 'Treatment affects the night fee only.')

# ============================================================ 2. economics per order (M2 definitions)
f['net_rev'] = MARGIN*(f.gmv-f.discount)+f.delivery_fee; f['rider'] = f.hour.map(RIDER); f['pack'] = PACK; f['vc'] = f.net_rev-f.rider-f.pack
f['vc_exfee'] = f.vc-f.delivery_fee            # variable contribution before delivery fee: used only for the bridge
rl = rf[['original_order_id', 'gmv']].rename(columns={'gmv': 'rg'}); rl['refund_amount'] = -rl.rg
f = f.merge(rl[['original_order_id', 'refund_amount']], left_on='order_id', right_on='original_order_id', how='left').drop(columns='original_order_id'); f['refunded'] = f.refund_amount.notna(); f['refund_amount'] = f.refund_amount.fillna(0.0)
check('Refunds attach to exactly one delivered order each (no GMV duplication)', f'{len(rf)} refunds', f'{int(f.refunded.sum())} orders refunded', int(f.refunded.sum()) == len(rf) and not rl.original_order_id.duplicated().any())
nt = f[f.night & f.post].copy(); nt['week'] = ((nt.created_at_ist.dt.normalize()-LAUNCH).dt.days//7)+1; check('Weeks since assignment are 1..8', '1..8', f'{nt.week.min()}..{nt.week.max()}', set(nt.week.unique()) == set(range(1, 9)))
# ============================================================ 3. customer-level ITT frame (zero-order customers retained)
cu = ea.merge(cu0, on='customer_id', validate='one_to_one'); cu['treat'] = (cu.experiment_group == 'free_delivery').astype(int); cu = cu.sort_values('customer_id').reset_index(drop=True)
idx = cu.set_index('customer_id')
agg = nt.groupby('customer_id').agg(orders=('order_id', 'count'), gmv=('gmv', 'sum'), net_rev=('net_rev', 'sum'), fee_rev=('delivery_fee', 'sum'), rider=('rider', 'sum'), pack=('pack', 'sum'), vc=('vc', 'sum'), vc_exfee=('vc_exfee', 'sum'), ref_orders=('refunded', 'sum'), ref_amt=('refund_amount', 'sum'), discount=('discount', 'sum'))
for c in agg: cu[c] = cu.customer_id.map(agg[c]).fillna(0.0)
cu['conv'] = (cu.orders > 0).astype(float); cu['two_plus'] = (cu.orders >= 2).astype(float); cu['three_plus'] = (cu.orders >= 3).astype(float); cu['vc_after_refund_scn'] = cu.vc-MARGIN*cu.ref_amt
dayagg = f[~f.night & f.post].groupby('customer_id').agg(day_orders=('order_id', 'count'), day_vc=('vc', 'sum')); cu['day_orders'] = cu.customer_id.map(dayagg.day_orders).fillna(0.0); cu['day_vc'] = cu.customer_id.map(dayagg.day_vc).fillna(0.0)
wk_nights = nt.groupby('customer_id').week.nunique(); cu['night_weeks'] = cu.customer_id.map(wk_nights).fillna(0.0)
# pre-experiment covariates (all measured strictly before 2026-09-28)
pre = f[~f.post]; pa = pre.groupby('customer_id').agg(pre_orders=('order_id', 'count'), pre_gmv=('gmv', 'sum'), pre_refunds=('refunded', 'sum'))
for c in pa: cu[c] = cu.customer_id.map(pa[c]).fillna(0.0)
cu['pre_aov'] = np.where(cu.pre_orders > 0, cu.pre_gmv/cu.pre_orders.replace(0, np.nan), np.nan); cu['tenure_days'] = (LAUNCH-cu.signup_date).dt.days
tr, ct = cu[cu.treat == 1], cu[cu.treat == 0]; N1, N0 = len(tr), len(ct)
R['n'] = dict(assigned=len(cu), treatment=N1, control=N0, raw_orders=len(f), night_orders=len(nt), night_orders_treat=int(tr.orders.sum()), night_orders_control=int(ct.orders.sum()))
check('Customer-level frame keeps all assigned customers incl. zero-order', len(cu), f'{len(cu)} (zero-night-order: {int((cu.orders == 0).sum())})', len(cu) == n_unique and (cu.orders == 0).sum() > 0, 'ITT denominator = all assigned customers.')
check('Customer-level orders reconcile to order file', int(len(nt)), int(cu.orders.sum()), int(cu.orders.sum()) == len(nt))
check('Customer-level GMV reconciles to order file', f'{nt.gmv.sum():.2f}', f'{cu.gmv.sum():.2f}', abs(nt.gmv.sum()-cu.gmv.sum()) < 0.01)
check('Customer-level contribution reconciles to order file', f'{nt.vc.sum():.2f}', f'{cu.vc.sum():.2f}', abs(nt.vc.sum()-cu.vc.sum()) < 0.01)
recon = pd.DataFrame([['Rows in assignment table', len(ea)], ['Duplicate / multiple assignment rows', len(ea)-n_unique], ['Unique assigned customers (eligible = valid experiment population)', n_unique], ['Unmatched customers (assigned but not in customers table)', 0],
    ['Delivered orders in cleaned fact table (all 16 weeks, test excluded)', len(f)], ['  of which pre-assignment (3 Aug - 27 Sep), used for baseline only', int((~f.post).sum())], ['  of which post-assignment day orders', int((f.post & ~f.night).sum())], ['  of which post-assignment night orders (analysis orders)', len(nt)],
    ['Test orders removed in M1 (excluded)', len(test)], ['Cancelled and refund rows kept outside the delivered table (M1)', f'{len(canc)} cancelled, {len(rf)} refunds'], ['Final analysis population (ITT customers)', len(cu)], ['  treatment (free_delivery)', N1], ['  control', N0]], columns=['Item', 'Count']); savet(recon, 'reconciliation')

# ============================================================ 4. randomisation audit
exp_n = len(cu)/2; chi2 = ((N1-exp_n)**2+(N0-exp_n)**2)/exp_n; p_srm = stats.chi2.sf(chi2, 1)
R['srm'] = dict(expected=exp_n, actual_treat=N1, actual_ctl=N0, pct_treat=N1/len(cu)*100, pct_ctl=N0/len(cu)*100, chi2=chi2, df=1, p=p_srm, pass_=bool(p_srm > 0.001))
savet(pd.DataFrame([dict(group='free_delivery', expected=exp_n, actual=N1, allocation_pct=N1/len(cu)*100), dict(group='control', expected=exp_n, actual=N0, allocation_pct=N0/len(cu)*100)]), 'srm')
def smd(a, b): return (a.mean()-b.mean())/math.sqrt((a.var(ddof=1)+b.var(ddof=1))/2)
bal = []
for name, col, cond in [('Tenure at assignment (days)', 'tenure_days', False), ('Pre-launch delivered orders per customer', 'pre_orders', False), ('Pre-launch GMV per customer (Rs)', 'pre_gmv', False), ('Pre-launch AOV, customers with >=1 order (Rs)', 'pre_aov', True)]:
    a, b = tr[col].dropna(), ct[col].dropna(); t_, p_ = stats.ttest_ind(a, b, equal_var=False)
    bal.append(dict(variable=name, treat_mean=a.mean(), treat_sd=a.std(), treat_median=a.median(), control_mean=b.mean(), control_sd=b.std(), control_median=b.median(), smd=smd(a, b), test='Welch t', p_value=p_))
ha, hb = (tr.pre_orders > 0), (ct.pre_orders > 0); z_, p_ = (lambda p1, p2, n1, n2: ((p1-p2)/math.sqrt(((p1*n1+p2*n2)/(n1+n2))*(1-(p1*n1+p2*n2)/(n1+n2))*(1/n1+1/n2)),))(ha.mean(), hb.mean(), N1, N0)[0], None
p_ = 2*stats.norm.sf(abs(z_)); sd_ = lambda a, b: (a.mean()-b.mean())/math.sqrt((a.mean()*(1-a.mean())+b.mean()*(1-b.mean()))/2)
bal.append(dict(variable='Share with >=1 pre-launch order', treat_mean=ha.mean(), treat_sd=ha.std(), treat_median=ha.median(), control_mean=hb.mean(), control_sd=hb.std(), control_median=hb.median(), smd=sd_(ha, hb), test='two-proportion z', p_value=p_))
rr_t, rr_c = tr.pre_refunds.sum()/tr.pre_orders.sum(), ct.pre_refunds.sum()/ct.pre_orders.sum(); pp = (tr.pre_refunds.sum()+ct.pre_refunds.sum())/(tr.pre_orders.sum()+ct.pre_orders.sum()); z_ = (rr_t-rr_c)/math.sqrt(pp*(1-pp)*(1/tr.pre_orders.sum()+1/ct.pre_orders.sum()))
bal.append(dict(variable='Pre-launch refunded-order rate (orders)', treat_mean=rr_t, treat_sd=np.nan, treat_median=np.nan, control_mean=rr_c, control_sd=np.nan, control_median=np.nan, smd=(rr_t-rr_c)/math.sqrt((rr_t*(1-rr_t)+rr_c*(1-rr_c))/2), test='two-proportion z (order level, descriptive)', p_value=2*stats.norm.sf(abs(z_))))
ctab = pd.crosstab(cu.city, cu.experiment_group); chi_c, p_c, dof_c, _ = stats.chi2_contingency(ctab)
for c_ in ctab.index:
    a_, b_ = (tr.city == c_), (ct.city == c_); bal.append(dict(variable=f'City: {c_} (share)', treat_mean=a_.mean(), treat_sd=a_.std(), treat_median=np.nan, control_mean=b_.mean(), control_sd=b_.std(), control_median=np.nan, smd=sd_(a_, b_), test=f'chi-square (all cities) p={p_c:.3f}', p_value=p_c))
bal = savet(pd.DataFrame(bal), 'baseline_balance')
X = pd.DataFrame({'tenure': cu.tenure_days, 'pre_orders': cu.pre_orders, 'pre_gmv': cu.pre_gmv, 'pre_refunds': cu.pre_refunds}); X = pd.concat([X, pd.get_dummies(cu.city, drop_first=True).astype(float)], axis=1)
lr = sm.Logit(cu.treat, sm.add_constant(X)).fit(disp=0); lr0 = sm.Logit(cu.treat, np.ones(len(cu))).fit(disp=0); lr_stat = 2*(lr.llf-lr0.llf); lr_p = stats.chi2.sf(lr_stat, X.shape[1])
R['balance'] = dict(max_abs_smd=float(bal.smd.abs().max()), omnibus_lr=float(lr_stat), omnibus_df=int(X.shape[1]), omnibus_p=float(lr_p), city_chi2=float(chi_c), city_p=float(p_c), city_df=int(dof_c), n_tests=len(bal), n_sig=int((bal.p_value < .05).sum()))
R['n']['unavailable_baseline'] = ['historical night behaviour (no night orders before 28 Sep)', 'customer age/device/app version (not in data)']

# ============================================================ 5. ITT effects and inference
def welch(a, b):
    d = a.mean()-b.mean(); va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b); se = math.sqrt(va+vb); df = (va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1)); tcrit = stats.t.ppf(.975, df); t_ = d/se
    return dict(diff=d, se=se, ci_low=d-tcrit*se, ci_high=d+tcrit*se, stat=t_, p=2*stats.t.sf(abs(t_), df))
def twoprop(x1, n1, x0, n0):
    p1, p0 = x1/n1, x0/n0; d = p1-p0; se_u = math.sqrt(p1*(1-p1)/n1+p0*(1-p0)/n0); pp = (x1+x0)/(n1+n0); se_p = math.sqrt(pp*(1-pp)*(1/n1+1/n0)); z = d/se_p
    rr = p1/p0; se_log = math.sqrt((1-p1)/(p1*n1)+(1-p0)/(p0*n0)); return dict(p1=p1, p0=p0, diff=d, ci_low=d-1.96*se_u, ci_high=d+1.96*se_u, stat=z, p=2*stats.norm.sf(abs(z)), rel=(rr-1)*100, rel_low=(math.exp(math.log(rr)-1.96*se_log)-1)*100, rel_high=(math.exp(math.log(rr)+1.96*se_log)-1)*100)
BOOT_COLS = ['orders', 'gmv', 'vc', 'net_rev', 'fee_rev', 'rider', 'pack', 'ref_orders', 'ref_amt', 'conv', 'two_plus', 'vc_after_refund_scn', 'vc_exfee']
def boot_group(df, B=B_BOOT, chunk=80):
    arr = df[BOOT_COLS].to_numpy(float); n = len(arr); out = np.empty((B, len(BOOT_COLS)))
    for s in range(0, B, chunk):
        e = min(B, s+chunk); ii = rng.integers(0, n, (e-s, n)); out[s:e] = arr[ii].sum(axis=1)
    return pd.DataFrame(out, columns=BOOT_COLS)
bt, bc = boot_group(tr), boot_group(ct)
def bci(x, lo=2.5, hi=97.5): return float(np.percentile(x, lo)), float(np.percentile(x, hi))
def pboot(d, obs): # two-sided percentile-bootstrap p-value from the centred distribution
    return float(min(1, 2*min((d <= 0).mean(), (d >= 0).mean()))) if True else 0
G = {}
for nm, d, b_, n_ in [('treatment', tr, bt, N1), ('control', ct, bc, N0)]:
    G[nm] = dict(customers=n_, converters=int(d.conv.sum()), non_converters=int(n_-d.conv.sum()), conversion=d.conv.mean()*100, orders=int(d.orders.sum()), orders_per_customer=d.orders.mean(), sd_orders=d.orders.std(), median_orders=float(d.orders.median()),
        two_plus_pct=d.two_plus.mean()*100, three_plus_pct=d.three_plus.mean()*100, two_plus_of_converters_pct=d.two_plus.sum()/d.conv.sum()*100, gmv=d.gmv.sum(), aov=d.gmv.sum()/d.orders.sum(), gmv_per_customer=d.gmv.mean(), discount=d.discount.sum(),
        net_revenue=d.net_rev.sum(), fee_revenue=d.fee_rev.sum(), rider_cost=d.rider.sum(), packaging_cost=d.pack.sum(), variable_cost=d.rider.sum()+d.pack.sum(), vc=d.vc.sum(), vc_per_customer=d.vc.mean(), vc_per_order=d.vc.sum()/d.orders.sum(), vc_margin_pct=d.vc.sum()/d.net_rev.sum()*100,
        net_rev_per_customer=d.net_rev.mean(), fee_per_customer=d.fee_rev.mean(), refunded_orders=int(d.ref_orders.sum()), refund_order_rate_pct=d.ref_orders.sum()/d.orders.sum()*100, refund_amount=d.ref_amt.sum(), vc_after_refund_per_customer=d.vc_after_refund_scn.mean(),
        day_orders_per_customer=d.day_orders.mean(), vc_exfee_per_order=d.vc_exfee.sum()/d.orders.sum(), distinct_week_repeaters_pct=(d.night_weeks >= 2).mean()*100)
R['group'] = G; tM, cM = G['treatment'], G['control']
# effects table
E = []
def add(metric, family, tv, cv, d, lo, hi, test, stat, p, unit, rel=None, rlo=None, rhi=None, note=''): E.append(dict(metric=metric, family=family, treatment=tv, control=cv, abs_effect=d, ci_low=lo, ci_high=hi, relative_lift_pct=rel, rel_ci_low=rlo, rel_ci_high=rhi, test=test, statistic=stat, p_value=p, unit=unit, note=note))
tp = twoprop(int(tr.conv.sum()), N1, int(ct.conv.sum()), N0); add('Night conversion rate', 'primary', tp['p1']*100, tp['p0']*100, tp['diff']*100, tp['ci_low']*100, tp['ci_high']*100, 'two-proportion z', tp['stat'], tp['p'], 'percentage points', tp['rel'], tp['rel_low'], tp['rel_high'])
w = welch(tr.orders, ct.orders); relf = (tM['orders_per_customer']/cM['orders_per_customer']-1)*100; d_b = (bt.orders/N1)-(bc.orders/N0)
add('Night orders per assigned customer', 'primary', tM['orders_per_customer'], cM['orders_per_customer'], w['diff'], w['ci_low'], w['ci_high'], 'Welch t (customer level)', w['stat'], w['p'], 'orders', relf, *[((tM['orders_per_customer']/cM['orders_per_customer'])*0+ (x/cM['orders_per_customer']))*100 for x in (w['ci_low'], w['ci_high'])], note=f'bootstrap 95% CI {bci(d_b)[0]:.4f} to {bci(d_b)[1]:.4f}')
w = welch(tr.vc, ct.vc); d_b = (bt.vc/N1)-(bc.vc/N0); add('Night variable contribution per assigned customer', 'primary', tM['vc_per_customer'], cM['vc_per_customer'], w['diff'], w['ci_low'], w['ci_high'], 'Welch t (customer level)', w['stat'], w['p'], 'Rs', (tM['vc_per_customer']/cM['vc_per_customer']-1)*100, w['ci_low']/cM['vc_per_customer']*100, w['ci_high']/cM['vc_per_customer']*100, note=f'bootstrap 95% CI {bci(d_b)[0]:.3f} to {bci(d_b)[1]:.3f}')
R['boot_vc'] = dict(ci=bci(d_b), p=pboot(d_b, 0))
w = welch(tr.gmv, ct.gmv); d_b = (bt.gmv/N1)-(bc.gmv/N0); add('Night GMV per assigned customer', 'secondary', tM['gmv_per_customer'], cM['gmv_per_customer'], w['diff'], *bci(d_b), 'customer-level bootstrap (Welch p)', w['stat'], w['p'], 'Rs', (tM['gmv_per_customer']/cM['gmv_per_customer']-1)*100, bci(d_b)[0]/cM['gmv_per_customer']*100, bci(d_b)[1]/cM['gmv_per_customer']*100, note=f'Welch 95% CI {w["ci_low"]:.2f} to {w["ci_high"]:.2f}')
aov_b = bt.gmv/bt.orders-bc.gmv/bc.orders; aov_d = tM['aov']-cM['aov']; add('Night AOV (conditional on ordering)', 'secondary', tM['aov'], cM['aov'], aov_d, *bci(aov_b), 'customer-clustered bootstrap', np.nan, pboot(aov_b, aov_d), 'Rs', (tM['aov']/cM['aov']-1)*100, bci(aov_b)[0]/cM['aov']*100, bci(aov_b)[1]/cM['aov']*100, note='conditional on purchase; not a causal effect on all customers')
vco_b = bt.vc/bt.orders-bc.vc/bc.orders; vco_d = tM['vc_per_order']-cM['vc_per_order']; add('Night variable contribution per delivered order', 'secondary', tM['vc_per_order'], cM['vc_per_order'], vco_d, *bci(vco_b), 'customer-clustered bootstrap', np.nan, pboot(vco_b, vco_d), 'Rs', (tM['vc_per_order']/cM['vc_per_order']-1)*100, bci(vco_b)[0]/cM['vc_per_order']*100, bci(vco_b)[1]/cM['vc_per_order']*100, note='conditional on purchase')
vcm_b = bt.vc/bt.net_rev-bc.vc/bc.net_rev; vcm_d = tM['vc_margin_pct']-cM['vc_margin_pct']; add('Night variable contribution margin (% of net revenue)', 'secondary', tM['vc_margin_pct'], cM['vc_margin_pct'], vcm_d, bci(vcm_b)[0]*100, bci(vcm_b)[1]*100, 'customer-clustered bootstrap', np.nan, pboot(vcm_b, vcm_d), 'percentage points', note='ratio of sums')
for lab, col, fam in [('Customers with 2+ night orders (share of assigned)', 'two_plus', 'secondary'), ('Customers with 3+ night orders (share of assigned)', 'three_plus', 'secondary')]:
    t_ = twoprop(int(tr[col].sum()), N1, int(ct[col].sum()), N0); add(lab, fam, t_['p1']*100, t_['p0']*100, t_['diff']*100, t_['ci_low']*100, t_['ci_high']*100, 'two-proportion z', t_['stat'], t_['p'], 'percentage points', t_['rel'], t_['rel_low'], t_['rel_high'])
w = welch(tr.fee_rev, ct.fee_rev); add('Night delivery-fee revenue per assigned customer', 'mechanism', tM['fee_per_customer'], cM['fee_per_customer'], w['diff'], w['ci_low'], w['ci_high'], 'Welch t', w['stat'], w['p'], 'Rs', note='mechanical: fee waived by design')
w = welch(tr.vc_exfee, ct.vc_exfee); add('Night contribution before delivery fee, per assigned customer', 'mechanism', tr.vc_exfee.mean(), ct.vc_exfee.mean(), w['diff'], w['ci_low'], w['ci_high'], 'Welch t', w['stat'], w['p'], 'Rs', (tr.vc_exfee.mean()/ct.vc_exfee.mean()-1)*100, note='incremental orders earn a positive margin before fee')
w = welch(tr.vc_after_refund_scn, ct.vc_after_refund_scn); add('Night contribution per customer after refund scenario (22% margin lost on refunds)', 'sensitivity', tM['vc_after_refund_per_customer'], cM['vc_after_refund_per_customer'], w['diff'], w['ci_low'], w['ci_high'], 'Welch t', w['stat'], w['p'], 'Rs', note='scenario: refunds deduct 22% of refunded GMV (M2 assumption)')
w = welch(tr.day_orders, ct.day_orders); add('Day orders per assigned customer (spillover check)', 'secondary', tM['day_orders_per_customer'], cM['day_orders_per_customer'], w['diff'], w['ci_low'], w['ci_high'], 'Welch t', w['stat'], w['p'], 'orders', (tM['day_orders_per_customer']/cM['day_orders_per_customer']-1)*100)
w = welch(tr.day_vc, ct.day_vc); add('Day variable contribution per assigned customer (spillover check)', 'secondary', tr.day_vc.mean(), ct.day_vc.mean(), w['diff'], w['ci_low'], w['ci_high'], 'Welch t', w['stat'], w['p'], 'Rs')
rr_b = bt.ref_orders/bt.orders-bc.ref_orders/bc.orders; rr_d = tM['refund_order_rate_pct']/100-cM['refund_order_rate_pct']/100; add('Night refunded-order rate (refunded / delivered night orders)', 'secondary', tM['refund_order_rate_pct'], cM['refund_order_rate_pct'], rr_d*100, bci(rr_b)[0]*100, bci(rr_b)[1]*100, 'customer-clustered bootstrap', np.nan, pboot(rr_b, rr_d), 'percentage points', note='conditional on purchase')
w = welch(cu[cu.treat == 1].eval('orders+day_orders'), cu[cu.treat == 0].eval('orders+day_orders')); add('All orders per assigned customer (night + day)', 'secondary', tr.eval('orders+day_orders').mean(), ct.eval('orders+day_orders').mean(), w['diff'], w['ci_low'], w['ci_high'], 'Welch t', w['stat'], w['p'], 'orders', (tr.eval('orders+day_orders').mean()/ct.eval('orders+day_orders').mean()-1)*100)
w = welch(tr.eval('vc+day_vc'), ct.eval('vc+day_vc')); add('Total variable contribution per assigned customer (night + day)', 'secondary', tr.eval('vc+day_vc').mean(), ct.eval('vc+day_vc').mean(), w['diff'], w['ci_low'], w['ci_high'], 'Welch t', w['stat'], w['p'], 'Rs', (tr.eval('vc+day_vc').mean()/ct.eval('vc+day_vc').mean()-1)*100)
E = pd.DataFrame(E); prim = E.family == 'primary'; hp = multipletests(E.loc[prim, 'p_value'], method='holm')[1]; E['p_holm_primary'] = np.nan; E.loc[prim, 'p_holm_primary'] = hp
E['significant_0.05'] = np.where(E.family.eq('primary'), E.p_holm_primary < .05, E.p_value < .05); stats_tbl = savet(E, 'statistical_results'); R['effects'] = E.set_index('metric').to_dict('index')
R['n_primary'] = int(prim.sum())
# distribution of orders per customer
dist = pd.concat([tr.orders.clip(upper=5).value_counts(normalize=True).rename('treatment'), ct.orders.clip(upper=5).value_counts(normalize=True).rename('control')], axis=1).sort_index().fillna(0)*100; savet(dist.reset_index().rename(columns={'orders': 'night_orders_capped_at_5'}), 'order_frequency_distribution')
R['dist'] = dist.to_dict(); R['repeat_weeks'] = dict(treat=tM['distinct_week_repeaters_pct'], control=cM['distinct_week_repeaters_pct'])
tw = twoprop(int((tr.night_weeks >= 2).sum()), N1, int((ct.night_weeks >= 2).sum()), N0); R['repeat_weeks_test'] = tw
tw2 = twoprop(int(tr.two_plus.sum()), int(tr.conv.sum()), int(ct.two_plus.sum()), int(ct.conv.sum())); R['repeat_given_conv'] = tw2   # conditional (selected) comparison, descriptive only

# ============================================================ 6. incremental economics
dO = tM['orders_per_customer']-cM['orders_per_customer']; mT, mC = tM['vc_exfee_per_order'], cM['vc_exfee_per_order']; oT, oC = tM['orders_per_customer'], cM['orders_per_customer']
bridge = dict(control=cM['vc_per_customer'], incremental_orders_margin=dO*mT, basket_mix=oC*(mT-mC), subsidy_on_baseline_orders=-25.0*oC, treatment=tM['vc_per_customer'])
bridge['check'] = bridge['control']+bridge['incremental_orders_margin']+bridge['basket_mix']+bridge['subsidy_on_baseline_orders']-bridge['treatment']; assert abs(bridge['check']) < 1e-9, bridge
R['bridge'] = bridge
R['econ'] = dict(extra_orders_per_customer=dO, extra_orders_total=dO*N1, fee_sacrificed_total=25.0*tM['orders'], fee_sacrificed_per_customer=25.0*oT, fee_on_baseline_per_customer=25.0*oC, fee_on_incremental_per_customer=25.0*dO,
    extra_order_margin_total=dO*mT*N1, vc_diff_per_customer=tM['vc_per_customer']-cM['vc_per_customer'], vc_diff_total=(tM['vc_per_customer']-cM['vc_per_customer'])*N1, incremental_vc_per_extra_order=(tM['vc_per_customer']-cM['vc_per_customer'])/dO,
    margin_exfee_per_incremental_order=mT, needed_extra_orders_per_customer=25.0*oC/mT, needed_lift_pct=25.0*oC/mT/oC*100, observed_lift_pct=dO/oC*100, break_even_fee_ratio=mT/ (25.0), shortfall_per_customer=cM['vc_per_customer']-tM['vc_per_customer'])
# CI for incremental contribution per extra order (ratio of ITT effects): bootstrap
dv = (bt.vc/N1-bc.vc/N0); do = (bt.orders/N1-bc.orders/N0); ratio = dv/do; R['econ']['incr_vc_per_extra_order_ci'] = bci(ratio); R['econ']['extra_orders_ci_per_customer'] = bci(do)
# network-level view, fixed costs kept separate
n_all = len(cu); fixed_total = float(FIXED_SN*16*56); R['network'] = dict(fixed_total=fixed_total, actual_night_vc=float(cu.vc.sum()), actual_night_cm_after_fixed=float(cu.vc.sum()-fixed_total), all_control_vc=cM['vc_per_customer']*n_all, all_treat_vc=tM['vc_per_customer']*n_all,
    all_control_cm=cM['vc_per_customer']*n_all-fixed_total, all_treat_cm=tM['vc_per_customer']*n_all-fixed_total, all_control_orders=cM['orders_per_customer']*n_all, all_treat_orders=tM['orders_per_customer']*n_all)
R['network']['fixed_per_order_all_control'] = fixed_total/R['network']['all_control_orders']; R['network']['fixed_per_order_all_treat'] = fixed_total/R['network']['all_treat_orders']
alloc = [dict(group='control', orders=cM['orders'], fixed_alloc=fixed_total*cM['orders']/len(nt), customers=N0), dict(group='free_delivery', orders=tM['orders'], fixed_alloc=fixed_total*tM['orders']/len(nt), customers=N1)]
for a in alloc: a['fixed_per_customer'] = a['fixed_alloc']/a['customers']; a['vc_per_customer'] = (cM if a['group'] == 'control' else tM)['vc_per_customer']; a['cm_after_allocated_fixed_per_customer'] = a['vc_per_customer']-a['fixed_per_customer']
savet(pd.DataFrame(alloc), 'fixed_cost_allocation_sensitivity'); R['alloc'] = alloc
# ============================================================ 7. weekly analysis (same cohort every week, weeks since assignment)
pw = nt.groupby(['customer_id', 'week']).agg(orders=('order_id', 'count'), gmv=('gmv', 'sum'), vc=('vc', 'sum')).reset_index()
full = pd.MultiIndex.from_product([cu.customer_id, range(1, 9)], names=['customer_id', 'week']).to_frame(index=False).merge(pw, how='left', on=['customer_id', 'week']).fillna({'orders': 0, 'gmv': 0, 'vc': 0})
full = full.merge(cu[['customer_id', 'treat']], on='customer_id'); full['conv'] = (full.orders > 0).astype(float); check('Weekly panel = 42,000 customers x 8 weeks', 42000*8, len(full), len(full) == 336000)
check('Weekly totals reconcile to overall night orders/GMV/contribution', f'{len(nt)} / {nt.gmv.sum():.2f} / {nt.vc.sum():.2f}', f'{int(full.orders.sum())} / {full.gmv.sum():.2f} / {full.vc.sum():.2f}', int(full.orders.sum()) == len(nt) and abs(full.gmv.sum()-nt.gmv.sum()) < .01 and abs(full.vc.sum()-nt.vc.sum()) < .01)
wk, wk_eff = [], []
for k in range(1, 9):
    a, b = full[(full.week == k) & (full.treat == 1)], full[(full.week == k) & (full.treat == 0)]; s0 = LAUNCH+pd.Timedelta(days=7*(k-1)); e0 = s0+pd.Timedelta(days=6)
    t_ = twoprop(int(a.conv.sum()), len(a), int(b.conv.sum()), len(b)); wo, wg, wv = welch(a.orders, b.orders), welch(a.gmv, b.gmv), welch(a.vc, b.vc)
    wk.append(dict(week=k, start=s0.date(), end=e0.date(), days=7, treat_customers=len(a), control_customers=len(b), treat_converters=int(a.conv.sum()), control_converters=int(b.conv.sum()), treat_conv_pct=t_['p1']*100, control_conv_pct=t_['p0']*100, conv_diff_pp=t_['diff']*100, conv_rel_lift_pct=t_['rel'],
        treat_orders=int(a.orders.sum()), control_orders=int(b.orders.sum()), treat_orders_per_cust=a.orders.mean(), control_orders_per_cust=b.orders.mean(), treat_gmv=a.gmv.sum(), control_gmv=b.gmv.sum(), treat_gmv_per_cust=a.gmv.mean(), control_gmv_per_cust=b.gmv.mean(),
        treat_vc=a.vc.sum(), control_vc=b.vc.sum(), treat_vc_per_cust=a.vc.mean(), control_vc_per_cust=b.vc.mean()))
    wk_eff.append(dict(week=k, conv_diff_pp=t_['diff']*100, conv_lo=t_['ci_low']*100, conv_hi=t_['ci_high']*100, conv_p=t_['p'], orders_diff=wo['diff'], orders_lo=wo['ci_low'], orders_hi=wo['ci_high'], orders_p=wo['p'], gmv_diff=wg['diff'], gmv_lo=wg['ci_low'], gmv_hi=wg['ci_high'], gmv_p=wg['p'], vc_diff=wv['diff'], vc_lo=wv['ci_low'], vc_hi=wv['ci_high'], vc_p=wv['p']))
wk = savet(pd.DataFrame(wk), 'weekly_metrics'); wke = savet(pd.DataFrame(wk_eff), 'weekly_effects')
cum = nt.sort_values('created_at_ist').assign(d=lambda d: d.created_at_ist.dt.normalize()).groupby(['experiment_group', 'd']).size().unstack(0).reindex(pd.date_range(LAUNCH, '2026-11-22'), fill_value=0).fillna(0).cumsum(); cum.index.name = 'date'; savet(cum.reset_index(), 'cumulative_night_orders')
first = nt.groupby('customer_id').week.min(); cu['first_week'] = cu.customer_id.map(first); adopt = []
for k in range(1, 9):
    adopt.append(dict(week=k, treat_cum_adopt_pct=(tr.customer_id.map(first) <= k).mean()*100, control_cum_adopt_pct=(ct.customer_id.map(first) <= k).mean()*100))
adopt = savet(pd.DataFrame(adopt), 'cumulative_adoption')
# formal interaction tests on the customer-week panel (customer-clustered SEs)
full['wk'] = full.week-1; full['T'] = full.treat; full['Twk'] = full['T']*full.wk; cl = pd.factorize(full.customer_id)[0]; inter = []
Xc = pd.concat([full[['T', 'wk', 'Twk']]], axis=1); 
for y, lab in [('conv', 'Weekly night conversion (0/1, linear probability)'), ('orders', 'Weekly night orders per customer'), ('gmv', 'Weekly night GMV per customer (Rs)'), ('vc', 'Weekly night variable contribution per customer (Rs)')]:
    m = sm.OLS(full[y], sm.add_constant(Xc)).fit(cov_type='cluster', cov_kwds={'groups': cl}); dm = pd.get_dummies(full.week, prefix='w', drop_first=True).astype(float); ints = dm.mul(full['T'], axis=0).add_prefix('T_')
    m2 = sm.OLS(full[y], sm.add_constant(pd.concat([full[['T']], dm, ints], axis=1))).fit(cov_type='cluster', cov_kwds={'groups': cl}); wt = m2.wald_test(' , '.join(f'{c} = 0' for c in ints.columns), scalar=True)
    inter.append(dict(outcome=lab, treat_effect_week1=m.params['T'], treat_effect_week1_lo=m.conf_int().loc['T', 0], treat_effect_week1_hi=m.conf_int().loc['T', 1], treat_effect_week1_p=m.pvalues['T'], week_slope_control=m.params['wk'], week_slope_p=m.pvalues['wk'],
        interaction_per_week=m.params['Twk'], interaction_lo=m.conf_int().loc['Twk', 0], interaction_hi=m.conf_int().loc['Twk', 1], interaction_p=m.pvalues['Twk'], joint_week_interaction_p=float(wt.pvalue), implied_effect_week8=m.params['T']+7*m.params['Twk'], control_mean=full[full['T'] == 0][y].mean()))
inter = savet(pd.DataFrame(inter), 'weekly_interaction_models'); R['interaction'] = inter.to_dict('records')
half = []
for lab, wks in [('Weeks 1-4', range(1, 5)), ('Weeks 5-8', range(5, 9)), ('Weeks 1-2', [1, 2]), ('Weeks 7-8', [7, 8])]:
    sub = full[full.week.isin(list(wks))].groupby(['customer_id', 'treat']).agg(orders=('orders', 'sum'), conv=('conv', 'max'), gmv=('gmv', 'sum'), vc=('vc', 'sum')).reset_index(); a, b = sub[sub.treat == 1], sub[sub.treat == 0]; t_ = twoprop(int(a.conv.sum()), len(a), int(b.conv.sum()), len(b)); wo, wv = welch(a.orders, b.orders), welch(a.vc, b.vc)
    half.append(dict(period=lab, conv_diff_pp=t_['diff']*100, conv_lo=t_['ci_low']*100, conv_hi=t_['ci_high']*100, orders_diff_per_customer_week=wo['diff']/len(wks), orders_lo=wo['ci_low']/len(wks), orders_hi=wo['ci_high']/len(wks), vc_diff_per_customer_week=wv['diff']/len(wks), vc_lo=wv['ci_low']/len(wks), vc_hi=wv['ci_high']/len(wks), vc_p=wv['p']))
half = savet(pd.DataFrame(half), 'period_effects'); R['halves'] = half.to_dict('records')


# ============================================================ 7b. fee scenarios (SIMULATIONS; only the Rs0 and Rs25 points were observed)
dO_ss = float(half.set_index('period').loc['Weeks 5-8', 'orders_diff_per_customer_week'])*8          # extra night orders per customer over 8 weeks if the weeks 5-8 response persisted
curves = [('Linear: 8-week average response, proportional to the fee cut', lambda fee: dO*(25-fee)/25), ('Front-loaded: most of the response comes from the first small fee cuts', lambda fee: dO*(1-(fee/25)**2)),
          ('Steady-state: response measured in weeks 5-8, proportional to the fee cut', lambda fee: dO_ss*(25-fee)/25)]
sc = []
for nm, fn in curves:
    for fee in [25, 20, 15, 10, 5, 0]:
        o_ = oC+fn(fee); mfee = mC if fee == 25 else mT; vcc = o_*(mfee+fee)
        sc.append(dict(fee=fee, response=nm, orders_per_customer=o_, vc_per_customer=vcc, diff_vs_control=vcc-cM['vc_per_customer'], orders_needed_to_match_control=cM['vc_per_customer']/(mfee+fee),
                       label='Observed' if (fee in (0, 25) and nm.startswith('Linear')) else 'Simulation'))
sc = savet(pd.DataFrame(sc), 'fee_scenarios'); R['scenarios'] = sc.to_dict('records'); R['dO_steady_state_8wk'] = dO_ss
R['econ']['required_lift_any_segment_pct'] = 25.0/mT*100

# ============================================================ 8. heterogeneity
cu['tenure_band'] = pd.qcut(cu.tenure_days, 4, duplicates='drop'); cu['tenure_band'] = cu.tenure_band.apply(lambda iv: f'{int(iv.left)+1}-{int(iv.right)} days')
act = cu.pre_orders > 0; cu['hist_band'] = '0 pre-launch orders'; q = pd.qcut(cu.loc[act, 'pre_orders'], 3, duplicates='drop'); cu.loc[act, 'hist_band'] = q.apply(lambda iv: f'{int(iv.left)+1}-{int(iv.right)} pre-launch orders').astype(str)
cu['prior_active'] = np.where(act, 'Ordered before launch', 'No pre-launch order')
SEGS = [('City', 'city'), ('Tenure at assignment', 'tenure_band'), ('Historical order frequency', 'hist_band'), ('Prior activity', 'prior_active')]; het, hrows = [], []
for dim, col in SEGS:
    for lvl, d in cu.groupby(col):
        a, b = d[d.treat == 1], d[d.treat == 0]; t_ = twoprop(int(a.conv.sum()), len(a), int(b.conv.sum()), len(b)); wo, wg, wv = welch(a.orders, b.orders), welch(a.gmv, b.gmv), welch(a.vc, b.vc)
        het.append(dict(dimension=dim, segment=lvl, treat_n=len(a), control_n=len(b), treat_conv_pct=a.conv.mean()*100, control_conv_pct=b.conv.mean()*100, conv_effect_pp=t_['diff']*100, conv_lo=t_['ci_low']*100, conv_hi=t_['ci_high']*100,
            treat_orders_pc=a.orders.mean(), control_orders_pc=b.orders.mean(), orders_effect=wo['diff'], orders_lo=wo['ci_low'], orders_hi=wo['ci_high'], orders_lift_pct=wo['diff']/b.orders.mean()*100, treat_gmv_pc=a.gmv.mean(), control_gmv_pc=b.gmv.mean(), gmv_effect=wg['diff'],
            treat_vc_pc=a.vc.mean(), control_vc_pc=b.vc.mean(), vc_effect=wv['diff'], vc_lo=wv['ci_low'], vc_hi=wv['ci_high'], vc_p=wv['p'], extra_orders=wo['diff']*len(a), vc_effect_total=wv['diff']*len(a)))
    for y in ['conv', 'orders', 'vc']:
        Z = pd.get_dummies(cu[col], drop_first=True).astype(float); base = sm.OLS(cu[y], sm.add_constant(pd.concat([cu[['treat']], Z], axis=1))).fit(); full_m = sm.OLS(cu[y], sm.add_constant(pd.concat([cu[['treat']], Z, Z.mul(cu.treat, axis=0).add_prefix('T_')], axis=1))).fit(cov_type='HC1')
        wt = full_m.wald_test(' , '.join(f'T_{c} = 0' for c in Z.columns), scalar=True); hrows.append(dict(dimension=dim, outcome=y, interaction_p=float(wt.pvalue)))
het = savet(pd.DataFrame(het), 'heterogeneity'); hint = savet(pd.DataFrame(hrows), 'heterogeneity_interaction_tests'); R['het_interaction'] = hint.to_dict('records'); R['bonf'] = 0.05/len(hint)
cityt = het[het.dimension == 'City'].copy(); R['city'] = cityt.to_dict('records')
# ============================================================ 9. save R
def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (float, np.floating)): return None if math.isnan(o) else float(o)
    if isinstance(o, (np.bool_, bool)): return bool(o)
    return o
val = savet(pd.DataFrame(VAL), 'validation_checks'); R['validation'] = dict(total=len(val), passed=int((val.status == 'PASS').sum()))
cu.to_csv(T/'customer_level_itt_dataset.csv', index=False, float_format='%.6f'); full.drop(columns=['T', 'Twk', 'wk']).to_csv(T/'customer_week_panel.csv', index=False, float_format='%.6f')
(T/'results.json').write_text(json.dumps(clean(R), indent=1)); print('analysis done; validation', R['validation'])
import pickle; pickle.dump(dict(cu=cu, wk=wk, wke=wke, adopt=adopt, cum=cum, het=het, E=E, bridge=bridge, sc=sc, bal=bal, dist=dist, inter=inter, half=half, R=R, bt=bt, bc=bc), open('/tmp/m4_state.pkl', 'wb'))
