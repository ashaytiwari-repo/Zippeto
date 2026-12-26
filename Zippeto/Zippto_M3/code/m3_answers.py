#!/usr/bin/env python3
"""Zippto Night Owl - M3: answers to the 12 business questions, computed from the M1 cleaned files and the raw orders file."""
from pathlib import Path
import json, math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]; IN = ROOT/'inputs/m1_cleaned'; T = ROOT/'tables'; CH = ROOT/'charts'
LAUNCH = pd.Timestamp('2026-09-28')
cost = json.loads((ROOT/'inputs/cost/cost_sheet.json').read_text())
MARGIN, PACK, STORE_NIGHT = cost['gross_margin_on_goods'], cost['packaging_cost_per_order'], cost['night_store_cost_per_store_per_night_inr']
RIDER = pd.read_csv(ROOT/'inputs/cost/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
A = {}
def tab(name, df): df.to_csv(T/f'{name}.csv', index=False, float_format='%.6f'); return df

f = pd.read_csv(IN/'fact_orders.csv', parse_dates=['created_at_ist'])
rf = pd.read_csv(IN/'fact_refunds.csv', parse_dates=['created_at_ist'])
stores = pd.read_csv(IN/'dim_stores.csv'); expa = pd.read_csv(IN/'dim_experiment_assignment.csv')
raw = pd.read_csv(ROOT/'inputs/raw/orders.csv', dtype=str, keep_default_na=False)

# ---- shared preparation: every band is recomputed from created_at_ist (not taken from M1 flags)
f['hour'] = f.created_at_ist.dt.hour; f['is_night'] = f.hour < 4; f['since_launch'] = f.created_at_ist >= LAUNCH
f['seg'] = np.where(f.is_night, 'Night', 'Day')
f['net_revenue'] = MARGIN*(f.gmv-f.discount)+f.delivery_fee; f['rider'] = f.hour.map(RIDER); f['pack'] = PACK; f['cbf'] = f.net_revenue-f.rider-f.pack
LAST = f.created_at_ist.dt.normalize().max()
r = rf[['original_order_id', 'order_id', 'gmv']].rename(columns={'order_id': 'refund_id', 'gmv': 'refund_gmv_signed'}); r['refund_amount'] = -r.refund_gmv_signed
link = r.merge(f[['order_id', 'city', 'seg', 'since_launch', 'gmv']], left_on='original_order_id', right_on='order_id', how='left', validate='many_to_one')
assert link.order_id.notna().all() and link.original_order_id.is_unique and len(link) == len(rf)
A['refund_flag_differs_from_order_band'] = int((rf.is_night_ist.values != link.seg.eq('Night').values).sum())

# ---- Q1
A['q1'] = dict(delivered=len(f), unique=int(f.order_id.nunique()), m1_reconciliation=340249-3702-900-10005-8661); assert A['q1']['delivered'] == A['q1']['m1_reconciliation'] == 316981
# ---- Q2
q2 = pd.concat([f.groupby('city').gmv.sum().rename('delivered_gmv'), link.groupby('city').refund_amount.sum().rename('refund_amount')], axis=1).reset_index()
q2['net_gmv'] = q2.delivered_gmv-q2.refund_amount; q2['share_pct'] = q2.net_gmv/q2.net_gmv.sum()*100; q2 = q2.sort_values('net_gmv', ascending=False).reset_index(drop=True); q2['rank'] = q2.index+1; tab('q2_net_gmv_by_city', q2)
A['q2'] = dict(rows=q2.to_dict('records'), total_delivered_gmv=f.gmv.sum(), total_refunds=link.refund_amount.sum(), total_net=q2.net_gmv.sum(), top=q2.city.iloc[0])
# ---- Q3
rows = []
for scope, d in [('all_16_weeks', f), ('since_launch', f[f.since_launch])]:
    n = int(d.is_night.sum()); dd = int((~d.is_night).sum()); rows.append(dict(scope=scope, night_orders=n, day_orders=dd, total_orders=n+dd, night_share_pct=n/(n+dd)*100, day_share_pct=dd/(n+dd)*100))
q3 = tab('q3_night_share', pd.DataFrame(rows)); A['q3'] = q3.to_dict('records')
# ---- Q4
rows = []
for scope, d in [('all_16_weeks', f), ('since_launch', f[f.since_launch])]:
    n, dy = d[d.is_night], d[~d.is_night]; na, da = n.gmv.sum()/len(n), dy.gmv.sum()/len(dy)
    rows.append(dict(scope=scope, night_orders=len(n), night_gmv=n.gmv.sum(), night_aov=na, day_orders=len(dy), day_gmv=dy.gmv.sum(), day_aov=da, abs_diff=na-da, pct_diff=(na/da-1)*100))
q4 = tab('q4_aov', pd.DataFrame(rows)); A['q4'] = q4.to_dict('records')
# ---- Q5
inv = int((f.delivered_minutes.isna() | (f.delivered_minutes < 0) | f.promised_minutes.isna()).sum())
f['on_time'] = f.delivered_minutes <= f.promised_minutes; f['within10'] = f.delivered_minutes <= 10; rows = []
for scope, d in [('all_16_weeks', f), ('since_launch', f[f.since_launch])]:
    for s in ['Night', 'Day']:
        x = d[d.seg == s]; rows.append(dict(scope=scope, segment=s, valid_orders=len(x), on_time_orders=int(x.on_time.sum()), on_time_pct=x.on_time.mean()*100, late_pct=(1-x.on_time.mean())*100,
          promise_minutes=','.join(str(int(v)) for v in sorted(x.promised_minutes.unique())), avg_delivered_minutes=x.delivered_minutes.mean(), within_10min_pct=x.within10.mean()*100, avg_minutes_late=(x.delivered_minutes-x.promised_minutes)[~x.on_time].mean()))
q5 = tab('q5_on_time', pd.DataFrame(rows)); A['q5'] = dict(rows=q5.to_dict('records'), invalid_rows=inv)
# ---- Q6 / Q7 (M2 method: fixed cost over every store-night incl. zero-order)
L = f[f.since_launch].copy(); nights = pd.date_range(LAUNCH, LAST); en = stores[stores.night_enabled]
cal = en[['store_id', 'city']].merge(pd.DataFrame({'night_date': nights}), how='cross')
nt = L[L.is_night].assign(night_date=lambda d: d.created_at_ist.dt.normalize()).groupby(['store_id', 'night_date']).agg(night_orders=('order_id', 'count'), cbf=('cbf', 'sum')).reset_index()
sn = cal.merge(nt, how='left', on=['store_id', 'night_date']).fillna({'night_orders': 0, 'cbf': 0}); sn['fixed'] = STORE_NIGHT
A['store_nights'] = dict(total=len(sn), zero_order=int((sn.night_orders == 0).sum()), stores=len(en), nights=len(nights), min_orders=int(sn.night_orders.min()), last_night=str(LAST.date()))
rows = []
for s, d, fx in [('Night', L[L.is_night], float(sn.fixed.sum())), ('Day', L[~L.is_night], 0.0)]:
    n = len(d); e = dict(segment=s, orders=n, gmv=d.gmv.sum(), discount=d.discount.sum(), delivery_fee=d.delivery_fee.sum(), net_revenue=d.net_revenue.sum(), rider=d.rider.sum(), packaging=d.pack.sum(), cbf=d.cbf.sum(), fixed=fx, cm=d.cbf.sum()-fx)
    e.update(net_rev_per_order=e['net_revenue']/n, rider_per_order=e['rider']/n, pack_per_order=PACK, cbf_per_order=e['cbf']/n, fixed_per_order=fx/n, cm_per_order=e['cm']/n, cm_pct=e['cm']/e['net_revenue']*100); rows.append(e)
q6 = tab('q6_contribution', pd.DataFrame(rows)); A['q6'] = q6.to_dict('records'); qs = q6.set_index('segment'); A['q6_gap'] = qs.loc['Day', 'cm_per_order']-qs.loc['Night', 'cm_per_order']
A['q6_all_period'] = {s: dict(orders=int((f.seg == s).sum()), cbf_per_order=float(f[f.seg == s].cbf.mean())) for s in ['Night', 'Day']}
rows = []
for c, d in L[L.is_night].groupby('city'):
    s_ = sn[sn.city == c]; fx = s_.fixed.sum(); rows.append(dict(city=c, night_orders=len(d), store_nights=len(s_), zero_order_store_nights=int((s_.night_orders == 0).sum()), orders_per_store_night=len(d)/len(s_), net_revenue=d.net_revenue.sum(), cbf=d.cbf.sum(), cbf_per_order=d.cbf.mean(),
      fixed_cost=fx, fixed_per_order=fx/len(d), cm=d.cbf.sum()-fx, cm_per_order=(d.cbf.sum()-fx)/len(d), cm_pct=(d.cbf.sum()-fx)/d.net_revenue.sum()*100, day_cm_per_order=L[(~L.is_night) & (L.city == c)].cbf.mean(), city_gmv_all=f[f.city == c].gmv.sum()))
q7 = pd.DataFrame(rows).sort_values('cm_per_order', ascending=False).reset_index(drop=True); q7['rank_best_to_worst'] = q7.index+1; tab('q7_night_cm_by_city', q7); A['q7'] = q7.to_dict('records')
# ---- Q8
N = L[L.is_night]; per = N.groupby('customer_id').size(); n_cust = len(per); one = int((per == 1).sum()); rep = int((per >= 2).sum())
nights_per = N.assign(d=N.created_at_ist.dt.normalize()).groupby('customer_id').d.nunique(); rep_nights = int((nights_per >= 2).sum())
A['q8'] = dict(unique_night_customers=n_cust, one_order=one, two_plus=rep, repeat_rate_pct=rep/n_cust*100, night_orders=len(N), orders_per_night_customer=len(N)/n_cust, median=float(per.median()), max=int(per.max()),
  repeat_on_distinct_nights=rep_nights, repeat_rate_distinct_nights_pct=rep_nights/n_cust*100, share_of_all_customers_pct=n_cust/len(expa)*100, freq_dist={int(k): int(v) for k, v in per.value_counts().sort_index().items()})
cg = expa.set_index('customer_id').experiment_group; rows = []
for g_, ids in per.groupby(cg.reindex(per.index).values): rows.append(dict(group=g_, night_customers=len(ids), two_plus=int((ids >= 2).sum()), repeat_rate_pct=(ids >= 2).mean()*100, orders_per_night_customer=ids.mean()))
q8g = tab('q8_by_group', pd.DataFrame(rows)); A['q8_group'] = q8g.to_dict('records')
ccity = N.drop_duplicates('customer_id').set_index('customer_id').city; rows = []
for c, ids in per.groupby(ccity.reindex(per.index).values): rows.append(dict(city=c, night_customers=len(ids), two_plus=int((ids >= 2).sum()), repeat_rate_pct=(ids >= 2).mean()*100, orders_per_night_customer=ids.mean()))
q8c = tab('q8_by_city', pd.DataFrame(rows)); A['q8_city'] = q8c.to_dict('records')
first = N.groupby('customer_id').created_at_ist.min(); early = per[first < LAUNCH+pd.Timedelta(days=28)]; late = per[first >= LAUNCH+pd.Timedelta(days=28)]
A['q8_censoring'] = dict(early_n=len(early), early_rate=float((early >= 2).mean()*100), late_n=len(late), late_rate=float((late >= 2).mean()*100))
day_c = set(L[~L.is_night].customer_id); A['q8_day_overlap_pct'] = float(np.mean([c in day_c for c in per.index])*100)
# ---- Q9 (attribution by original order)
rows = []; link['gmv_o'] = link.gmv
for scope in ['since_launch', 'all_16_weeks']:
    for s in ['Night', 'Day']:
        d = f[(f.seg == s) & ((f.since_launch) if scope == 'since_launch' else True)]; rl = link[(link.seg == s) & ((link.since_launch) if scope == 'since_launch' else True)]
        rows.append(dict(scope=scope, segment=s, delivered_orders=len(d), delivered_gmv=d.gmv.sum(), refunded_orders=len(rl), refund_gmv=rl.refund_amount.sum(), refund_gmv_rate_pct=rl.refund_amount.sum()/d.gmv.sum()*100, refund_order_rate_pct=len(rl)/len(d)*100,
          aov=d.gmv.mean(), avg_refunded_order_gmv=rl.gmv_o.mean(), avg_refund_amount=rl.refund_amount.mean(), avg_refund_share_of_order_pct=(rl.refund_amount/rl.gmv_o).mean()*100, full_refunds=int((rl.refund_amount >= rl.gmv_o-0.005).sum())))
q9 = tab('q9_refunds', pd.DataFrame(rows)); A['q9'] = q9.to_dict('records')
x = q9[q9.scope == 'since_launch'].set_index('segment'); nn, dd_ = x.loc['Night'], x.loc['Day']
p1, p2, n1, n2 = nn.refund_order_rate_pct/100, dd_.refund_order_rate_pct/100, nn.delivered_orders, dd_.delivered_orders; pp = (p1*n1+p2*n2)/(n1+n2); zz = (p1-p2)/math.sqrt(pp*(1-pp)*(1/n1+1/n2))
A['q9_test'] = dict(z=zz, p=math.erfc(abs(zz)/math.sqrt(2)), diff_orders_pp=(p1-p2)*100, diff_gmv_pp=nn.refund_gmv_rate_pct-dd_.refund_gmv_rate_pct, ratio_gmv=nn.refund_gmv_rate_pct/dd_.refund_gmv_rate_pct, ratio_orders=p1/p2)
A['q9_bridge'] = {s: dict(order_rate=float(x.loc[s].refund_order_rate_pct), avg_refund_over_aov=float(x.loc[s].avg_refund_amount/x.loc[s].aov), gmv_rate=float(x.loc[s].refund_gmv_rate_pct)) for s in ['Night', 'Day']}
re_ = link.merge(rf[['original_order_id', 'created_at_ist']], on='original_order_id'); re_ = re_[re_.since_launch]; re_['rband'] = np.where(re_.created_at_ist.dt.hour < 4, 'Night', 'Day')
A['q9_wrong_time'] = {s: float(re_[re_.rband == s].refund_amount.sum()/f[(f.seg == s) & f.since_launch].gmv.sum()*100) for s in ['Night', 'Day']}
# ---- Q10 / Q11 (raw file)
vc = raw.order_id.value_counts(); excess = len(raw)-raw.order_id.nunique()
A['q10'] = dict(raw_rows=len(raw), unique_ids=int(raw.order_id.nunique()), excess_rows=excess, repeated_id_groups=int((vc > 1).sum()), rows_in_groups=int(vc[vc > 1].sum()), max_group=int(vc.max()), pct_removed=excess/len(raw)*100, exact_duplicate_rows=int(raw.duplicated().sum()))
zmask = raw.created_at.str.endswith('Z')
A['q11'] = dict(utc_rows=int(zmask.sum()), app_rows=int((~zmask).sum()), total=len(raw), z_all_legacy=bool((raw.source_system[zmask] == 'legacy_pos').all()), unmarked_all_app=bool((raw.source_system[~zmask] == 'app').all()), utc_pct=float(zmask.mean()*100))
raw['row_id'] = np.arange(len(raw)); raw['sig'] = raw.customer_id+'|'+raw.store_id+'|'+raw.rider_id+'|'+raw.city+'|'+raw.created_at+'|'+raw.source_system+'|'+raw.status+'|'+raw.gmv+'|'+raw.discount+'|'+raw.delivery_fee+'|'+raw.promo_code+'|'+raw.promised_minutes+'|'+raw.delivered_minutes+'|'+raw.is_test
rs = raw[raw.order_id.isin(vc[vc > 1].index)].assign(k=lambda d: d.source_system.ne('app')).sort_values(['order_id', 'k', 'row_id']); first_ = rs.groupby('order_id').head(1).set_index('order_id'); rem = rs[rs.duplicated('order_id')]
cat = np.where(rem.source_system.values != first_.loc[rem.order_id, 'source_system'].values, 'Cross-system copy', np.where(rem.sig.values == first_.loc[rem.order_id, 'sig'].values, 'Exact duplicate', 'Same-system city variant'))
dc = pd.crosstab(cat, rem.status.values); dc['Total'] = dc.sum(axis=1); dc.loc['Total'] = dc.sum(); dcr = dc.reset_index(); dcr.columns = ['category'] + list(dcr.columns[1:]); tab('q10_duplicate_categories', dcr); A['q10_cat'] = dcr.to_dict('records')
raw_clock = pd.to_datetime(f.created_at_raw.str.replace('T', ' ').str.rstrip('Z')); wrong_night = raw_clock.dt.hour < 4; C = f.since_launch
A['q11_impact'] = dict(delivered_utc_rows=int(f.was_utc_converted.sum()), delivered_app_rows=int((~f.was_utc_converted).sum()), cohort=int(C.sum()), true_night=int((C & f.is_night).sum()), wrong_night=int((C & wrong_night).sum()),
  night_as_day=int((C & f.is_night & ~wrong_night).sum()), day_as_night=int((C & ~f.is_night & wrong_night).sum()), true_share=float((C & f.is_night).sum()/C.sum()*100), wrong_share=float((C & wrong_night).sum()/C.sum()*100),
  all_period_changed_class=int((f.is_night != wrong_night).sum()), shift_check=bool(((f.created_at_ist-raw_clock) == pd.to_timedelta(np.where(f.was_utc_converted, 330, 0), unit='m')).all()))
# ---- Q12 (intention to treat)
assert expa.customer_id.is_unique and set(expa.experiment_group) == {'free_delivery', 'control'} and f.customer_id.isin(expa.customer_id).all() and expa.assigned_at.nunique() == 1
def per_customer(mask, col=None):
    d = f[mask]; s = d.groupby('customer_id').size() if col is None else d.groupby('customer_id')[col].sum(); return s.reindex(expa.customer_id, fill_value=0).astype(float)
metrics = {'night_orders': per_customer(f.since_launch & f.is_night), 'all_orders_since_launch': per_customer(f.since_launch), 'day_orders': per_customer(f.since_launch & ~f.is_night),
           'night_cbf': per_customer(f.since_launch & f.is_night, 'cbf'), 'total_cbf': per_customer(f.since_launch, 'cbf'), 'pre_launch_orders': per_customer(~f.since_launch)}
grp = expa.set_index('customer_id').experiment_group; rows = []
for k, s in metrics.items():
    a, b = s[grp.reindex(s.index) == 'free_delivery'], s[grp.reindex(s.index) == 'control']; d_ = a.mean()-b.mean(); se = math.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); z_ = d_/se
    se_l = math.sqrt(a.var(ddof=1)/len(a)/b.mean()**2+a.mean()**2*b.var(ddof=1)/len(b)/b.mean()**4)
    rows.append(dict(metric=k, free_customers=len(a), control_customers=len(b), free_total=a.sum(), control_total=b.sum(), free_per_customer=a.mean(), control_per_customer=b.mean(), abs_diff=d_, lift_pct=(a.mean()/b.mean()-1)*100,
      ci_low=d_-1.96*se, ci_high=d_+1.96*se, lift_ci_low=((a.mean()/b.mean()-1)-1.96*se_l)*100, lift_ci_high=((a.mean()/b.mean()-1)+1.96*se_l)*100, z=z_, p_value=math.erfc(abs(z_)/math.sqrt(2))))
q12 = tab('q12_experiment', pd.DataFrame(rows)); A['q12'] = q12.to_dict('records'); A['q12_groups'] = expa.experiment_group.value_counts().to_dict()
A['q12_fee_given_up'] = float(f[f.since_launch & f.is_night & (f.delivery_fee == 0)].shape[0]*25.0); A['q12_zero_customers'] = {g_: int(((metrics['night_orders'] == 0) & (grp == g_)).sum()) for g_ in ['free_delivery', 'control']}
A['q12_free_night_fee_orders'] = int((f.since_launch & f.is_night & (f.delivery_fee == 0)).sum())
# ---- cross-checks against M1 and M2 reports
def r2(x): return round(float(x), 2)
n_, d_ = qs.loc['Night'], qs.loc['Day']; qr = q12.set_index('metric')
chk = [('Q1 delivered orders', 'M1 reconciliation', 316981, A['q1']['delivered']),
 ('Q3 night share since launch %', 'M1 (16.89%)', 16.89, r2(q3[q3.scope == 'since_launch'].night_share_pct.iloc[0])),
 ('Q4 night AOV (since launch)', 'M2 (475.08)', 475.08, r2(q4[q4.scope == 'since_launch'].night_aov.iloc[0])), ('Q4 day AOV (since launch)', 'M2 (575.30)', 575.30, r2(q4[q4.scope == 'since_launch'].day_aov.iloc[0])),
 ('Q5 night on-time % (since launch)', 'M2 (80.3%)', 80.3, round(q5[(q5.scope == 'since_launch') & (q5.segment == 'Night')].on_time_pct.iloc[0], 1)),
 ('Q5 day on-time % (all 16 wks)', 'M1 (66.55%)', 66.55, r2(q5[(q5.scope == 'all_16_weeks') & (q5.segment == 'Day')].on_time_pct.iloc[0])),
 ('Q5 day on-time % (since launch)', 'M2 (66.6%)', 66.6, round(q5[(q5.scope == 'since_launch') & (q5.segment == 'Day')].on_time_pct.iloc[0], 1)),
 ('Q6 night contribution before fixed (INR)', 'M2 (1,429,287)', 1429287, round(n_.cbf)), ('Q6 night fixed cost (INR)', 'M2 (2,060,800)', 2060800, round(n_.fixed)), ('Q6 night CM total (INR)', 'M2 (-631,513)', -631513, round(n_.cm)),
 ('Q6 night CM per order', 'M2 (-21.52)', -21.52, r2(n_.cm_per_order)), ('Q6 day CM per order', 'M2 (97.17)', 97.17, r2(d_.cm_per_order)),
 ('Q9 night refund GMV rate %', 'M1/M2 (2.72%)', 2.72, r2(nn.refund_gmv_rate_pct)), ('Q9 day refund GMV rate %', 'M1 (1.81%)', 1.81, r2(dd_.refund_gmv_rate_pct)),
 ('Q9 night rate if refund timestamp used %', 'M1 (3.63%)', 3.63, r2(A['q9_wrong_time']['Night'])), ('Q9 day rate if refund timestamp used %', 'M1 (1.66%)', 1.66, r2(A['q9_wrong_time']['Day'])),
 ('Q10 duplicate excess rows', 'M1 (3,702)', 3702, A['q10']['excess_rows']), ('Q10 unique order IDs', 'M1 (336,547)', 336547, A['q10']['unique_ids']),
 ('Q11 UTC rows', 'M1 (102,224)', 102224, A['q11']['utc_rows']), ('Q11 app rows', 'M1 (238,025)', 238025, A['q11']['app_rows']),
 ('Q11 night orders if UTC read as IST', 'M1 (23,876)', 23876, A['q11_impact']['wrong_night']), ('Q11 true night labelled day', 'M1 (8,769)', 8769, A['q11_impact']['night_as_day']), ('Q11 day labelled night', 'M1 (3,302)', 3302, A['q11_impact']['day_as_night']),
 ('Q12 night orders/customer, free', 'M2 (0.7467)', 0.7467, round(qr.loc['night_orders'].free_per_customer, 4)), ('Q12 night orders/customer, control', 'M2 (0.6501)', 0.6501, round(qr.loc['night_orders'].control_per_customer, 4)),
 ('Q12 lift %', 'M2 (14.9%)', 14.9, round(qr.loc['night_orders'].lift_pct, 1)), ('Q12 night CBF per customer, free', 'M2 (27.82)', 27.82, r2(qr.loc['night_cbf'].free_per_customer)), ('Q12 night CBF per customer, control', 'M2 (40.30)', 40.30, r2(qr.loc['night_cbf'].control_per_customer))]
for _, rw in q7.iterrows():
    e_ = {'Bengaluru': -1.77, 'Mumbai': -9.41, 'Gurugram': -50.65, 'Hyderabad': -52.14}[rw.city]; chk.append((f'Q7 {rw.city} night CM/order', f'M2 ({e_})', e_, r2(rw.cm_per_order)))
xc = pd.DataFrame(chk, columns=['check', 'reference', 'reported', 'recomputed']); xc['status'] = np.where((xc.reported-xc.recomputed).abs() < 1e-9, 'MATCH', 'DIFFERENT'); tab('crosscheck_m1_m2', xc)
A['crosscheck'] = dict(total=len(xc), match=int((xc.status == 'MATCH').sum()), different=xc[xc.status != 'MATCH'].to_dict('records'))
# ---- charts
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 130}); NV, OR, RD, TL = '#14304f', '#d9790b', '#b5403a', '#0f8b8d'; inrf = FuncFormatter(lambda x, _: f'Rs{x:,.0f}')
fig, ax = plt.subplots(figsize=(6.5, 3.6)); ax.bar(q2.city, q2.net_gmv/1e6, color=NV); ax.set_ylabel('Net GMV (Rs million)'); ax.set_title('Q2. Net GMV by city, 16 weeks')
for i, v in enumerate(q2.net_gmv/1e6): ax.text(i, v, f'{v:,.2f}', ha='center', va='bottom')
plt.tight_layout(); plt.savefig(CH/'q2_net_gmv_city.png'); plt.close()
fig, ax = plt.subplots(figsize=(6.5, 3.6)); qq = q7.sort_values('cm_per_order'); ax.barh(qq.city, qq.cm_per_order, color=RD); ax.axvline(0, color='k', lw=.8); ax.set_xlim(qq.cm_per_order.min()*1.35, 6); ax.xaxis.set_major_formatter(inrf); ax.set_title('Q7. Night contribution margin per order by city (since launch)')
for i, v in enumerate(qq.cm_per_order): ax.text(v, i, f' Rs{v:,.2f}', va='center', ha='right' if v < 0 else 'left')
plt.tight_layout(); plt.savefig(CH/'q7_night_cm_city.png'); plt.close()
fig, ax = plt.subplots(1, 2, figsize=(9, 3.6)); xs = q9[q9.scope == 'since_launch'].set_index('segment').loc[['Night', 'Day']]
ax[0].bar(xs.index, xs.refund_gmv_rate_pct, color=[NV, OR]); ax[0].set_title('Refund GMV / delivered GMV (%)'); ax[1].bar(xs.index, xs.refund_order_rate_pct, color=[NV, OR]); ax[1].set_title('Refunded orders / delivered orders (%)')
for a_, col in zip(ax, ['refund_gmv_rate_pct', 'refund_order_rate_pct']):
    for i, v in enumerate(xs[col]): a_.text(i, v, f'{v:.2f}%', ha='center', va='bottom')
plt.suptitle('Q9. Refund rates by original order band (since launch)', y=1.02); plt.tight_layout(); plt.savefig(CH/'q9_refund_rates.png', bbox_inches='tight'); plt.close()
fig, ax = plt.subplots(figsize=(6.5, 3.6)); fd = A['q8']['freq_dist']; ks = sorted(fd); ax.bar([str(k) for k in ks], [fd[k] for k in ks], color=NV); ax.set_xlabel('Delivered night orders per customer'); ax.set_ylabel('Customers'); ax.set_title(f"Q8. Night customers by number of night orders (n={A['q8']['unique_night_customers']:,})"); plt.tight_layout(); plt.savefig(CH/'q8_night_frequency.png'); plt.close()
fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
for a_, m_, ttl in [(ax[0], 'night_orders', 'Night orders per assigned customer'), (ax[1], 'night_cbf', 'Night contribution before fixed cost per assigned customer')]:
    rw = qr.loc[m_]; vals = [rw.control_per_customer, rw.free_per_customer]; a_.bar(['Control', 'Free delivery'], vals, color=[OR, TL]); a_.set_title(ttl, fontsize=9)
    for i, v in enumerate(vals): a_.text(i, v, f'{v:,.4f}' if m_ == 'night_orders' else f'Rs{v:,.2f}', ha='center', va='bottom')
plt.suptitle('Q12. Free delivery raised orders and lowered contribution (intention to treat)', y=1.02); plt.tight_layout(); plt.savefig(CH/'q12_experiment.png', bbox_inches='tight'); plt.close()
fig, ax = plt.subplots(figsize=(6.5, 3.6)); i_ = A['q11_impact']; ax.bar(['Correct IST', 'UTC read as IST'], [i_['true_night'], i_['wrong_night']], color=[NV, RD]); ax.set_ylabel('Night orders (post-launch delivered cohort)'); ax.set_title('Q11. Night orders counted: correct vs uncorrected timestamps')
for k, v in enumerate([i_['true_night'], i_['wrong_night']]): ax.text(k, v, f'{v:,}', ha='center', va='bottom')
plt.tight_layout(); plt.savefig(CH/'q11_night_misclassification.png'); plt.close()
def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, (np.floating, float)): return None if math.isnan(o) else float(o)
    if isinstance(o, np.bool_): return bool(o)
    return o
(T/'answers.json').write_text(json.dumps(clean(A), indent=1))
print(json.dumps(clean({k: A[k] for k in ['q1', 'q3', 'q4', 'q8', 'q8_censoring', 'q8_day_overlap_pct', 'q9_test', 'q9_bridge', 'q9_wrong_time', 'q10', 'q11', 'q11_impact', 'crosscheck', 'store_nights', 'refund_flag_differs_from_order_band', 'q12_zero_customers', 'q12_free_night_fee_orders']}), indent=1))
