#!/usr/bin/env python3
"""Zippto Night Owl - M2 unit economics. Reads inputs/ (never modified), writes datasets/, charts/, results.json.
Run: python code/m2_unit_economics.py   (every number in the report is produced here)"""
from pathlib import Path
import json, hashlib
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
IN, COST, DS, CH = ROOT/'inputs/m1_cleaned', ROOT/'inputs/cost', ROOT/'datasets', ROOT/'charts'
R = {}                         # every headline number, exported to results.json
V = []                         # validation checks
def check(name, expected, actual, ok, note=''):
    V.append(dict(check=name, expected=str(expected), actual=str(actual), result='PASS' if ok else 'FAIL', explanation=note)); assert ok, f'FAILED: {name}: {expected} vs {actual}'
def save(df, name): df.to_csv(DS/name, index=False, float_format='%.6f')

# ------------------------------------------------------------------ 1. inputs, cost rules, integrity
src_hash = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(IN.iterdir())}
cost = json.loads((COST/'cost_sheet.json').read_text())
MARGIN, PACK, NIGHT_STORE = cost['gross_margin_on_goods'], cost['packaging_cost_per_order'], cost['night_store_cost_per_store_per_night_inr']
rider_tbl = pd.read_csv(COST/'cost_rider_by_hour.csv'); assert sorted(rider_tbl.hour) == list(range(24))
RIDER = rider_tbl.set_index('hour').rider_cost_per_order
# stated rules (from the M2 brief) vs the cost files: any contradiction must be flagged, not resolved silently
stated_rider = {**{h: 58 for h in range(0, 4)}, **{h: 42 for h in (4, 5)}, **{h: 34 for h in range(6, 22)}, **{h: 42 for h in (22, 23)}}
rules_ok = (MARGIN == .22 and PACK == 7 and NIGHT_STORE == 2300 and all(RIDER[h] == v for h, v in stated_rider.items()))
check('Cost files agree with the financial rules stated in the brief', 'margin .22, packaging 7, night store 2300, 24 rider rates', f'{MARGIN}, {PACK}, {NIGHT_STORE}, rates equal={all(RIDER[h]==v for h,v in stated_rider.items())}', rules_ok)

f = pd.read_csv(IN/'fact_orders.csv', parse_dates=['created_at_ist'])
refunds = pd.read_csv(IN/'fact_refunds.csv', parse_dates=['created_at_ist'])
canc = pd.read_csv(IN/'cancelled_orders.csv'); stores = pd.read_csv(IN/'dim_stores.csv')
cust = pd.read_csv(IN/'dim_customers.csv'); expa = pd.read_csv(IN/'dim_experiment_assignment.csv')
N_FACT = len(f)
R['source_rows'] = dict(fact_orders=N_FACT, fact_refunds=len(refunds), cancelled=len(canc), customers=len(cust), stores=len(stores), experiment=len(expa))
check('fact_orders: unique order_id, all DELIVERED, no test rows', 'unique, DELIVERED, False', f'{f.order_id.is_unique}, {sorted(f.status.unique())}, {sorted(f.is_test.unique())}',
      f.order_id.is_unique and set(f.status) == {'DELIVERED'} and not f.is_test.any())
# M1 timestamp decision re-verified from the raw strings that M1 preserved (UTC rows +05:30, app rows unchanged)
raw_clock = pd.to_datetime(f.created_at_raw.str.replace('T', ' ').str.rstrip('Z'))
expect_ist = raw_clock + pd.to_timedelta(np.where(f.was_utc_converted, 330, 0), unit='m')
check('M1 timestamp rule re-verified: created_at_ist = raw clock (+05:30 only for UTC rows); UTC rows are exactly the Z / legacy_pos rows',
      '0 differences', f'{int((expect_ist != f.created_at_ist).sum())} differences', (expect_ist == f.created_at_ist).all() and (f.was_utc_converted == f.created_at_raw.str.endswith('Z')).all()
      and (f.was_utc_converted == f.source_system.eq('legacy_pos')).all())

# ------------------------------------------------------------------ 2. order-level financial model
n_before = len(f)
f = f.merge(stores[['store_id', 'city', 'night_enabled']].rename(columns={'city': 'store_city'}), on='store_id', how='left', validate='many_to_one')
f = f.merge(expa[['customer_id', 'experiment_group']], on='customer_id', how='left', validate='many_to_one')
f['rider_cost'] = f.order_hour_ist.map(RIDER)
check('Join row counts unchanged; no unmatched store/customer keys', n_before, len(f),
      len(f) == n_before and f.night_enabled.notna().all() and f.experiment_group.notna().all() and f.rider_cost.notna().all() and (f.city == f.store_city).all())
f['order_ts'] = f.created_at_ist
f['order_date'] = f.created_at_ist.dt.normalize()
f['hour'] = f.created_at_ist.dt.hour
f['is_night'] = (f.hour >= 0) & (f.hour < 4)                          # [00:00, 04:00) IST, recomputed here
f['day_part'] = np.where(f.is_night, 'Night', 'Day')
f['rider_band'] = pd.cut(f.hour, [-1, 3, 5, 21, 23], labels=['00:00-03:59', '04:00-05:59', '06:00-21:59', '22:00-23:59']).astype(str)
f['launch'] = pd.Timestamp('2026-09-28')
f['since_launch'] = f.created_at_ist >= f.launch
f['net_revenue'] = MARGIN*(f.gmv - f.discount) + f.delivery_fee
f['packaging_cost'] = PACK
f['contribution_before_fixed'] = f.net_revenue - f.rider_cost - f.packaging_cost

# ------------------------------------------------------------------ 3. store-night calendar (fixed cost)
LAST_DAY = f.order_date.max()                       # last fully observed day in the data window
def build_store_nights(orders, stores_df, first_night, last_night):
    """Every night-enabled store x every night in the window, INCLUDING store-nights with zero orders."""
    en = stores_df[stores_df.night_enabled][['store_id', 'city']]
    cal = en.merge(pd.DataFrame({'night_date': pd.date_range(first_night, last_night)}), how='cross')
    nt = orders[orders.is_night & orders.since_launch]
    agg = nt.groupby(['store_id', 'order_date']).agg(night_orders=('order_id', 'count'), gmv=('gmv', 'sum'), net_revenue=('net_revenue', 'sum'),
          rider_cost=('rider_cost', 'sum'), packaging_cost=('packaging_cost', 'sum'), cbf=('contribution_before_fixed', 'sum')).reset_index().rename(columns={'order_date': 'night_date'})
    sn = cal.merge(agg, on=['store_id', 'night_date'], how='left', validate='one_to_one')
    for c in ['night_orders', 'gmv', 'net_revenue', 'rider_cost', 'packaging_cost', 'cbf']: sn[c] = sn[c].fillna(0)
    sn['night_orders'] = sn.night_orders.astype(int)
    sn['fixed_cost'] = NIGHT_STORE
    sn['allocated_fixed'] = np.where(sn.night_orders > 0, NIGHT_STORE, 0.0)
    sn['unallocated_fixed'] = np.where(sn.night_orders == 0, NIGHT_STORE, 0.0)
    sn['cm_after_fixed'] = sn.cbf - sn.fixed_cost
    return sn
sn = build_store_nights(f, stores, '2026-09-28', LAST_DAY)
# unit test of the zero-order logic: remove one store-night's orders and confirm the row survives with 2,300 unallocated
_k = sn.iloc[0]; _t = build_store_nights(f[~((f.store_id == _k.store_id) & (f.order_date == _k.night_date))], stores, '2026-09-28', LAST_DAY)
_r = _t[(_t.store_id == _k.store_id) & (_t.night_date == _k.night_date)].iloc[0]
check('Zero-order store-nights are retained with the full fixed cost (function test on a modified copy)', 'row kept, orders 0, unallocated 2300',
      f'rows {len(_t)}, orders {_r.night_orders}, unallocated {_r.unallocated_fixed:.0f}', len(_t) == len(sn) and _r.night_orders == 0 and _r.unallocated_fixed == NIGHT_STORE)
# allocate the fixed cost to individual night orders
f = f.merge(sn[['store_id', 'night_date', 'night_orders']].rename(columns={'night_date': 'order_date', 'night_orders': 'store_night_orders'}),
            on=['store_id', 'order_date'], how='left', validate='many_to_one')
elig = f.is_night & f.since_launch
f['store_night_orders'] = np.where(elig, f.store_night_orders, np.nan)
f['fixed_store_cost_alloc'] = np.where(elig, NIGHT_STORE/f.store_night_orders, 0.0)
f['contribution_margin'] = f.contribution_before_fixed - f.fixed_store_cost_alloc
f['cm_pct'] = np.where(f.net_revenue > 0, f.contribution_margin/f.net_revenue*100, np.nan)
f['weekday'] = f.order_date.dt.day_name(); f['is_weekend'] = f.order_date.dt.dayofweek >= 5
f['on_time'] = f.delivered_minutes <= f.promised_minutes
f['discounted'] = f.discount > 0
q = f[f.since_launch].gmv.quantile([.25, .5, .75]).to_dict(); R['gmv_quartiles'] = q
f['basket_band'] = pd.cut(f.gmv, [-np.inf, q[.25], q[.5], q[.75], np.inf], labels=[f'Q1 (<= Rs{q[.25]:.0f})', f'Q2 (to Rs{q[.5]:.0f})', f'Q3 (to Rs{q[.75]:.0f})', f'Q4 (> Rs{q[.75]:.0f})']).astype(str)

# ------------------------------------------------------------------ 4. helpers
def summ(d, nights_fixed=None):
    """Aggregate economics for a slice of orders. Fixed cost = allocated cost sitting on those orders (+ optional unallocated)."""
    n = len(d)
    o = dict(delivered_orders=n, gmv=d.gmv.sum(), discounts=d.discount.sum(), delivery_fees=d.delivery_fee.sum(), net_revenue=d.net_revenue.sum(),
             rider_cost=d.rider_cost.sum(), packaging_cost=d.packaging_cost.sum(), contribution_before_fixed=d.contribution_before_fixed.sum(),
             allocated_fixed_cost=d.fixed_store_cost_alloc.sum())
    o['contribution_margin'] = o['contribution_before_fixed'] - o['allocated_fixed_cost']
    o['aov'] = o['gmv']/n if n else np.nan
    o['net_revenue_per_order'] = o['net_revenue']/n if n else np.nan
    o['cbf_per_order'] = o['contribution_before_fixed']/n if n else np.nan
    o['cm_per_order'] = o['contribution_margin']/n if n else np.nan
    o['cm_pct'] = o['contribution_margin']/o['net_revenue']*100 if o['net_revenue'] > 0 else np.nan
    return o
L = f[f.since_launch]; Lnight, Lday = L[L.is_night], L[~L.is_night]
UNALLOC = sn.unallocated_fixed.sum(); TOTAL_FIXED = sn.fixed_cost.sum()

# ------------------------------------------------------------------ A / B overall and night vs day
def block(d, fixed_total, unalloc):
    s = summ(d); s['total_fixed_cost'] = fixed_total; s['unallocated_fixed_cost'] = unalloc
    s['contribution_margin_total'] = s['contribution_before_fixed'] - fixed_total      # includes unallocated (zero-order) fixed cost
    s['cm_per_order_total'] = s['contribution_margin_total']/s['delivered_orders']; s['cm_pct_total'] = s['contribution_margin_total']/s['net_revenue']*100
    return s
R['overall_all_16_weeks'] = block(f, TOTAL_FIXED, UNALLOC)
R['overall_since_launch'] = block(L, TOTAL_FIXED, UNALLOC)
R['pre_launch'] = block(f[~f.since_launch], 0, 0)
R['night'] = block(Lnight, TOTAL_FIXED, UNALLOC); R['day'] = block(Lday, 0, 0)
R['cm_per_order_gap_day_minus_night'] = R['day']['cm_per_order_total'] - R['night']['cm_per_order_total']
R['store_nights'] = dict(total=len(sn), zero_order=int((sn.night_orders == 0).sum()), eligible_stores=int(stores.night_enabled.sum()), nights=int(sn.night_date.nunique()),
                         first=str(sn.night_date.min().date()), last=str(sn.night_date.max().date()))
night_cmp = pd.DataFrame({'Night': R['night'], 'Day': R['day'], 'All since launch': R['overall_since_launch']}).T
save(night_cmp.reset_index().rename(columns={'index': 'segment'}), 'night_vs_day_unit_economics.csv')

# ------------------------------------------------------------------ C hourly
rows = []
for h in range(24):
    d = L[L.hour == h]; s = summ(d)
    rows.append(dict(hour=h, segment='Night' if h < 4 else 'Day', orders=s['delivered_orders'], gmv=s['gmv'], avg_order_value=s['aov'], avg_discount=d.discount.mean(),
        avg_delivery_fee=d.delivery_fee.mean(), avg_net_revenue=s['net_revenue_per_order'], rider_cost_per_order=d.rider_cost.mean(), packaging_cost_per_order=PACK,
        fixed_cost_alloc_per_order=(s['allocated_fixed_cost']/s['delivered_orders'] if s['delivered_orders'] else np.nan), contribution_before_fixed_per_order=s['cbf_per_order'],
        total_contribution_margin=s['contribution_margin'], cm_per_order=s['cm_per_order'], cm_pct=s['cm_pct']))
hourly = pd.DataFrame(rows); hourly['note'] = np.where(hourly.orders == 0, 'no orders in this hour (stores take no orders 04:00-05:59); per-order metrics undefined', '')
save(hourly, 'hourly_unit_economics.csv')
active = hourly[hourly.orders > 0]
med_vol, med_cm = active.orders.median(), active.cm_per_order.median()
R['hourly'] = dict(best=active.loc[active.cm_per_order.idxmax(), ['hour', 'cm_per_order']].to_dict(), worst=active.loc[active.cm_per_order.idxmin(), ['hour', 'cm_per_order']].to_dict(), hours_without_orders=hourly[hourly.orders == 0].hour.tolist(),
    negative_hours=active[active.cm_per_order < 0].hour.tolist(), high_vol_weak=active[(active.orders > med_vol) & (active.cm_per_order < med_cm)].hour.tolist(),
    low_vol_strong=active[(active.orders < med_vol) & (active.cm_per_order > med_cm)].hour.tolist(), median_orders=med_vol, median_cm=med_cm)

# ------------------------------------------------------------------ D city
rows = []
for c, d in L.groupby('city'):
    s = summ(d); dn, dd = d[d.is_night], d[~d.is_night]; sc = sn[sn.city == c]; sN, sD = summ(dn), summ(dd)
    tot_fixed = sc.fixed_cost.sum(); unalloc = sc.unallocated_fixed.sum()
    rows.append(dict(city=c, delivered_orders=len(d), night_orders=len(dn), day_orders=len(dd), night_share_pct=len(dn)/len(d)*100, gmv=s['gmv'], net_revenue=s['net_revenue'],
        discounts=s['discounts'], rider_cost=s['rider_cost'], packaging_cost=s['packaging_cost'], fixed_night_store_cost=tot_fixed, unallocated_fixed_cost=unalloc,
        contribution_before_fixed=s['contribution_before_fixed'], contribution_margin=s['contribution_before_fixed']-tot_fixed,
        cm_per_order=(s['contribution_before_fixed']-tot_fixed)/len(d), cm_pct=(s['contribution_before_fixed']-tot_fixed)/s['net_revenue']*100,
        night_cm_total=sN['contribution_before_fixed']-tot_fixed, night_cm_per_order=(sN['contribution_before_fixed']-tot_fixed)/len(dn), night_cm_pct=(sN['contribution_before_fixed']-tot_fixed)/sN['net_revenue']*100,
        night_cbf_per_order=sN['cbf_per_order'], day_cm_per_order=sD['cm_per_order'], day_cm_pct=sD['cm_pct'], fixed_cost_per_night_order=tot_fixed/len(dn),
        night_aov=sN['aov'], day_aov=sD['aov']))
city = pd.DataFrame(rows).sort_values('cm_per_order', ascending=False); save(city, 'city_unit_economics.csv')
R['city'] = dict(best=city.iloc[0].city, worst=city.iloc[-1].city, worst_night=city.sort_values('night_cm_per_order').iloc[0].city,
                 max_night_volume=city.sort_values('night_orders').iloc[-1].city, max_fixed_burden=city.sort_values('fixed_cost_per_night_order').iloc[-1].city)

# ------------------------------------------------------------------ E store
rows = []
for sid, g in sn.groupby('store_id'):
    d = Lnight[Lnight.store_id == sid]; s = summ(d)
    rows.append(dict(store_id=sid, city=g.city.iloc[0], store_nights=len(g), active_store_nights=int((g.night_orders > 0).sum()), zero_order_store_nights=int((g.night_orders == 0).sum()),
        zero_order_share_pct=(g.night_orders == 0).mean()*100, night_orders=len(d), avg_orders_per_active_night=d.shape[0]/max((g.night_orders > 0).sum(), 1), min_orders_night=g.night_orders.min(), max_orders_night=g.night_orders.max(),
        fixed_cost_total=g.fixed_cost.sum(), allocated_fixed_cost=g.allocated_fixed.sum(), unallocated_fixed_cost=g.unallocated_fixed.sum(), net_revenue=s['net_revenue'],
        variable_costs=s['rider_cost']+s['packaging_cost'], contribution_before_fixed=s['contribution_before_fixed'], contribution_after_fixed=s['contribution_before_fixed']-g.fixed_cost.sum(),
        cm_per_night_order=(s['contribution_before_fixed']-g.fixed_cost.sum())/len(d), fixed_cost_per_night_order=g.fixed_cost.sum()/len(d), cbf_per_night_order=s['cbf_per_order'],
        store_nights_cm_positive=int((g.cm_after_fixed >= 0).sum())))
store = pd.DataFrame(rows).sort_values('contribution_after_fixed', ascending=False)
store['rank_contribution'] = store.contribution_after_fixed.rank(ascending=False).astype(int); store['rank_volume'] = store.night_orders.rank(ascending=False).astype(int)
save(store, 'store_unit_economics.csv')
sn_out = sn.copy(); sn_out['night_date'] = sn_out.night_date.dt.date
sn_out['weekday'] = pd.to_datetime(sn_out.night_date).dt.day_name()
# ------------------------------------------------------------------ F break-even
be_rows = []
def be_row(level, key, orders_total, store_nights, cbf_total, fixed_per_sn):
    cbf_per = cbf_total/orders_total
    be = fixed_per_sn/cbf_per if cbf_per > 0 else np.nan
    return dict(level=level, key=key, night_orders=orders_total, store_nights=store_nights, avg_orders_per_store_night=orders_total/store_nights, cbf_per_night_order=cbf_per,
                fixed_cost_per_store_night=fixed_per_sn, break_even_orders_per_store_night=be, break_even_gap_orders=orders_total/store_nights-be if cbf_per > 0 else np.nan,
                additional_orders_needed=max(be-orders_total/store_nights, 0) if cbf_per > 0 else np.nan, break_even_achievable=bool(cbf_per > 0))
be_rows.append(be_row('overall', 'all night-enabled stores', len(Lnight), len(sn), Lnight.contribution_before_fixed.sum(), NIGHT_STORE))
for c, g in sn.groupby('city'): be_rows.append(be_row('city', c, int(g.night_orders.sum()), len(g), g.cbf.sum(), NIGHT_STORE))
for sid, g in sn.groupby('store_id'): be_rows.append(be_row('store', sid, int(g.night_orders.sum()), len(g), g.cbf.sum(), NIGHT_STORE))
be = pd.DataFrame(be_rows)
st_be = be[be.level == 'store'].set_index('key').break_even_orders_per_store_night
sn['store_be_orders'] = sn.store_id.map(st_be); sn['reached_be_threshold'] = sn.night_orders >= sn.store_be_orders
sn['reached_be_actual'] = sn.cm_after_fixed >= 0; sn['gap_to_be_orders'] = sn.night_orders - sn.store_be_orders
sn_out = sn.copy(); sn_out['night_date'] = sn_out.night_date.dt.date; sn_out['weekday'] = pd.to_datetime(sn_out.night_date).dt.day_name()
save(sn_out, 'store_night_economics.csv')
be['store_nights_reaching_break_even_actual_pct'] = np.nan; be['store_nights_reaching_break_even_threshold_pct'] = np.nan
for i, r in be.iterrows():
    g = sn if r.level == 'overall' else sn[sn.city == r.key] if r.level == 'city' else sn[sn.store_id == r.key]
    be.loc[i, 'store_nights_reaching_break_even_actual_pct'] = g.reached_be_actual.mean()*100
    be.loc[i, 'store_nights_reaching_break_even_threshold_pct'] = g.reached_be_threshold.mean()*100
save(be, 'break_even_analysis.csv')
R['break_even'] = dict(overall=be[be.level == 'overall'].iloc[0].to_dict(), pct_actual=sn.reached_be_actual.mean()*100, pct_threshold=sn.reached_be_threshold.mean()*100,
                       n_store_nights_cm_positive=int(sn.reached_be_actual.sum()))

# ------------------------------------------------------------------ G sensitivity
sens_rows = []
night_cbf, all_cbf = Lnight.contribution_before_fixed.sum(), L.contribution_before_fixed.sum()
def srow(name, kind, night_cm, overall_cm, note='', n_night=None, n_all=None):
    n_night = len(Lnight) if n_night is None else n_night; n_all = len(L) if n_all is None else n_all
    sens_rows.append(dict(scenario=name, label=kind, night_orders_in_scenario=n_night, night_cm_total=night_cm, night_cm_per_order=night_cm/n_night, overall_cm_total=overall_cm, overall_cm_per_order=overall_cm/n_all,
                     change_in_night_cm_vs_actual=night_cm-(night_cbf-TOTAL_FIXED), note=note))
for p in [0, .1, .2, .3]:
    srow('Current fixed cost' if p == 0 else f'Fixed store cost -{int(p*100)}%', 'Actual' if p == 0 else 'Scenario', night_cbf-TOTAL_FIXED*(1-p), all_cbf-TOTAL_FIXED*(1-p), 'fixed cost only; rider and packaging unchanged')
be_fixed = night_cbf/len(sn); R['breakeven_fixed_cost_per_store_night'] = be_fixed; R['breakeven_fixed_cut_pct'] = (1-be_fixed/NIGHT_STORE)*100
srow('Fixed cost at break-even level', 'Scenario', 0.0, all_cbf-night_cbf, f'fixed cost per store-night that makes night CM = 0 (Rs{be_fixed:,.2f})')
ranked = store.sort_values('contribution_after_fixed')            # worst first
for k in range(1, 9):
    drop = ranked.head(k).store_id; keep = sn[~sn.store_id.isin(drop)]
    ncm = keep.cbf.sum()-keep.fixed_cost.sum(); lost_orders = int(sn[sn.store_id.isin(drop)].night_orders.sum())
    srow(f'Close {k} lowest-contribution night store(s)', 'Scenario', ncm, ncm+Lday.contribution_before_fixed.sum(), f'their {lost_orders:,} night orders are lost (not re-routed); no location data to model re-routing', n_night=len(Lnight)-lost_orders, n_all=len(L)-lost_orders)
neg = ranked[ranked.contribution_after_fixed < 0].store_id; keep = sn[~sn.store_id.isin(neg)]
srow(f'Close all {len(neg)} stores with negative night contribution', 'Scenario', keep.cbf.sum()-keep.fixed_cost.sum(), keep.cbf.sum()-keep.fixed_cost.sum()+Lday.contribution_before_fixed.sum(), 'orders at closed stores lost', n_night=int(keep.night_orders.sum()), n_all=len(Lday)+int(keep.night_orders.sum()))
fw = Lnight[(Lnight.delivery_fee == 0)]; fw_gain = len(fw)*25.0
srow('Remove free-delivery waiver at night (fee Rs25 for all night orders)', 'Scenario', night_cbf-TOTAL_FIXED+fw_gain, all_cbf-TOTAL_FIXED+fw_gain, f'+Rs25 x {len(fw):,} waived orders; assumes order volume unchanged (experiment shows volume may fall)')
for p in [.1, .2]:
    saving = Lnight.rider_cost.sum()*p
    srow(f'Night rider cost -{int(p*100)}% (separate scenario)', 'Scenario', night_cbf-TOTAL_FIXED+saving, all_cbf-TOTAL_FIXED+saving, 'rider cost lever, separate from fixed-cost scenarios')

# ------------------------------------------------------------------ H utilisation
bins = [-1, 0, 5, 10, 19, 29, 39, 49, 1000]; labels = ['0 (zero-order)', '1-5', '6-10', '11-19', '20-29', '30-39', '40-49', '50+']
sn['volume_bucket'] = pd.cut(sn.night_orders, bins, labels=labels)
util = sn.groupby('volume_bucket', observed=False).agg(store_nights=('night_orders', 'size'), orders=('night_orders', 'sum'), net_revenue=('net_revenue', 'sum'), cbf=('cbf', 'sum'),
        fixed=('fixed_cost', 'sum')).reset_index()
util['pct_store_nights'] = util.store_nights/len(sn)*100; util['cm_after_fixed'] = util.cbf-util.fixed
util['cm_per_store_night'] = util.cm_after_fixed/util.store_nights.replace(0, np.nan); util['cm_per_order'] = util.cm_after_fixed/util.orders.replace(0, np.nan)
save(util, 'utilization_by_order_volume_bucket.csv')
R['util'] = dict(orders_per_store_night=len(Lnight)/len(sn), median=float(sn.night_orders.median()), min=int(sn.night_orders.min()), max=int(sn.night_orders.max()),
    pct_zero=float((sn.night_orders == 0).mean()*100), pct_1_5=float(sn.night_orders.between(1, 5).mean()*100), pct_6_10=float(sn.night_orders.between(6, 10).mean()*100), pct_gt10=float((sn.night_orders > 10).mean()*100))
wk = Lnight.groupby('weekday').agg(orders=('order_id', 'count'), cbf=('contribution_before_fixed', 'sum')).reindex(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'])
nights_per_wd = sn.groupby(pd.to_datetime(sn.night_date).dt.day_name()).night_date.nunique(); wk['nights_in_window'] = nights_per_wd
wk['orders_per_store_night'] = wk.orders/(wk.nights_in_window*R['store_nights']['eligible_stores']); wk['fixed_cost'] = wk.nights_in_window*R['store_nights']['eligible_stores']*NIGHT_STORE
wk['cm_after_fixed'] = wk.cbf-wk.fixed_cost; wk['cm_per_order'] = wk.cm_after_fixed/wk.orders; wk = wk.reset_index(); save(wk, 'night_by_weekday.csv')
wkend = sn.assign(we=pd.to_datetime(sn.night_date).dt.dayofweek >= 5).groupby('we').agg(store_nights=('night_orders', 'size'), orders=('night_orders', 'sum'), cbf=('cbf', 'sum'), fixed=('fixed_cost', 'sum'))
wkend['cm'] = wkend.cbf-wkend.fixed; wkend['cm_per_order'] = wkend.cm/wkend.orders; wkend['orders_per_store_night'] = wkend.orders/wkend.store_nights
R['weekend'] = wkend.rename(index={True: 'weekend', False: 'weekday'}).to_dict('index')

# ------------------------------------------------------------------ extras
ex = {}
# demand concentration (16 stores: top 10/20/25% -> ceil -> 2/4/4 stores; actual store share is reported)
sv = store.sort_values('night_orders', ascending=False); tot = sv.night_orders.sum(); conc = []
for p in [.10, .20, .25]:
    k = int(np.ceil(len(sv)*p)); conc.append(dict(top_pct_of_stores=int(p*100), stores_used=k, actual_store_share_pct=k/len(sv)*100, share_of_night_orders_pct=sv.night_orders.head(k).sum()/tot*100))
conc = pd.DataFrame(conc); save(conc, 'night_demand_concentration.csv'); ex['concentration'] = conc.to_dict('records')
ex['city_share_of_night_orders'] = (Lnight.city.value_counts(normalize=True)*100).to_dict()
# discount dependency
def dsum(d):
    return dict(orders=len(d), avg_gmv=d.gmv.mean(), avg_discount=d.discount.mean(), discount_pct_gmv=d.discount.sum()/d.gmv.sum()*100, cbf_per_order=d.contribution_before_fixed.mean(),
                net_revenue_per_order=d.net_revenue.mean(), cm_per_order=d.contribution_margin.mean())
disc = pd.DataFrame({f'{dp} / {"discounted" if v else "no discount"}': dsum(g) for (dp, v), g in L.groupby(['day_part', 'discounted'])}).T.reset_index().rename(columns={'index': 'segment'})
save(disc, 'discount_dependency.csv'); ex['discount_table'] = disc.to_dict('records')
ex['discount_share_of_orders_pct'] = {k: float(v) for k, v in (L.groupby('day_part').discounted.mean()*100).items()}
ex['discount_vs_gmv_spearman'] = float(L[L.discounted][['gmv', 'discount']].corr(method='spearman').iloc[0, 1])
ex['avg_gmv_discounted_vs_not'] = {k: float(v) for k, v in L.groupby('discounted').gmv.mean().items()}
ex['promo_by_daypart'] = L.groupby(['day_part', L.promo_code.fillna('none')]).size().unstack(fill_value=0).to_dict('index')
dc = L.groupby('city').agg(discount=('discount', 'sum'), gmv=('gmv', 'sum')); ex['discount_pct_gmv_by_city'] = (dc.discount/dc.gmv*100).to_dict()
# delivery fee impact
fee = []
for seg, d in [('Night', Lnight), ('Day', Lday)]:
    fee.append(dict(segment=seg, orders=len(d), avg_fee=d.delivery_fee.mean(), fee_share_of_net_revenue_pct=d.delivery_fee.sum()/d.net_revenue.sum()*100,
                    fee_covers_rider_cost_pct=d.delivery_fee.sum()/d.rider_cost.sum()*100, margin_revenue_per_order=(MARGIN*(d.gmv-d.discount)).mean(), rider_cost_per_order=d.rider_cost.mean()))
for g, d in Lnight.groupby('experiment_group'):
    fee.append(dict(segment=f'Night / {g}', orders=len(d), avg_fee=d.delivery_fee.mean(), fee_share_of_net_revenue_pct=d.delivery_fee.sum()/d.net_revenue.sum()*100,
                    fee_covers_rider_cost_pct=d.delivery_fee.sum()/d.rider_cost.sum()*100, margin_revenue_per_order=(MARGIN*(d.gmv-d.discount)).mean(), rider_cost_per_order=d.rider_cost.mean()))
fee = pd.DataFrame(fee); save(fee, 'delivery_fee_impact.csv'); ex['fee'] = fee.to_dict('records')
# basket bands
bb = []
for (dp, b), d in L.groupby(['day_part', 'basket_band']): s = summ(d); bb.append(dict(day_part=dp, basket_band=b, orders=len(d), avg_gmv=s['aov'], net_revenue_per_order=s['net_revenue_per_order'], cbf_per_order=s['cbf_per_order'],
        cm_per_order=s['cm_per_order'], share_orders_negative_cbf_pct=(d.contribution_before_fixed < 0).mean()*100))
bb = pd.DataFrame(bb); save(bb, 'basket_band_economics.csv'); ex['basket'] = bb.to_dict('records')
# operational efficiency
op = []
for key, d in [('Night', Lnight), ('Day', Lday)] + [(f'Night / {c}', g) for c, g in Lnight.groupby('city')]:
    op.append(dict(segment=key, orders=len(d), on_time_pct=d.on_time.mean()*100, avg_delivered_minutes=d.delivered_minutes.mean(), pct_promised_10=(d.promised_minutes == 10).mean()*100))
op = pd.DataFrame(op); save(op, 'operational_efficiency.csv'); ex['ops'] = op.to_dict('records')
ex['on_time_vs_cbf_night'] = {k: float(v) for k, v in Lnight.groupby('on_time').contribution_before_fixed.mean().items()}
# experiment (random assignment -> the group difference is an experimental, not merely observational, comparison)
users = expa.experiment_group.value_counts(); exp_rows = []
for g in ['free_delivery', 'control']:
    n_users = int(users[g]); dn, dd = Lnight[Lnight.experiment_group == g], Lday[Lday.experiment_group == g]
    exp_rows.append(dict(group=g, assigned_users=n_users, night_orders=len(dn), night_orders_per_user=len(dn)/n_users, day_orders=len(dd), day_orders_per_user=len(dd)/n_users,
        avg_night_fee=dn.delivery_fee.mean(), night_cbf_per_order=dn.contribution_before_fixed.mean(), night_cbf_total=dn.contribution_before_fixed.sum(), night_cbf_per_assigned_user=dn.contribution_before_fixed.sum()/n_users,
        day_cbf_per_assigned_user=dd.contribution_before_fixed.sum()/n_users, night_aov=dn.gmv.mean()))
exp = pd.DataFrame(exp_rows); save(exp, 'experiment_economics.csv')
fr, ct = exp.set_index('group').loc['free_delivery'], exp.set_index('group').loc['control']
ex['experiment'] = dict(rows=exp.to_dict('records'), night_lift_pct=(fr.night_orders_per_user/ct.night_orders_per_user-1)*100, day_lift_pct=(fr.day_orders_per_user/ct.day_orders_per_user-1)*100,
    cbf_per_user_diff=fr.night_cbf_per_assigned_user-ct.night_cbf_per_assigned_user, cbf_per_user_lift_pct=(fr.night_cbf_per_assigned_user/ct.night_cbf_per_assigned_user-1)*100,
    waived_orders=len(fw), waived_fee_given_up=fw_gain)

# experiment significance (Welch normal approximation on per-assigned-user counts, zeros included) and an experiment-based fee scenario
def per_user(d, grp):
    ids = expa[expa.experiment_group == grp].customer_id
    return d[d.experiment_group == grp].groupby('customer_id').size().reindex(ids, fill_value=0).values.astype(float)
def diff_ci(a, b):
    dlt = a.mean()-b.mean(); se = np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); return dict(diff=dlt, ci_low=dlt-1.96*se, ci_high=dlt+1.96*se, z=dlt/se)
ex['experiment']['night_orders_per_user_diff'] = diff_ci(per_user(Lnight, 'free_delivery'), per_user(Lnight, 'control'))
ex['experiment']['day_orders_per_user_diff'] = diff_ci(per_user(Lday, 'free_delivery'), per_user(Lday, 'control'))
_users_free = int(users['free_delivery']); _ctl = exp.set_index('group').loc['control']
_new_cbf = _ctl.night_cbf_total + _users_free*_ctl.night_cbf_per_assigned_user      # free-group users behave like control users
_new_orders = _ctl.night_orders + _users_free*_ctl.night_orders_per_user
srow('Revert free-delivery group to control terms (Rs25 fee; volume falls to control per-user rate)', 'Scenario', _new_cbf-TOTAL_FIXED, _new_cbf-TOTAL_FIXED+Lday.contribution_before_fixed.sum(),
     f'uses the randomised experiment: night orders fall to ~{_new_orders:,.0f}; per-order fixed cost allocation would rise; day volume held at actual', n_night=int(round(_new_orders)), n_all=len(Lday)+int(round(_new_orders)))
sens = pd.DataFrame(sens_rows)
save(sens, 'sensitivity_analysis.csv')
# refunds: NOT in the brief's contribution formula -> reported separately as a labelled scenario (assumes the 22% goods margin on refunded GMV is lost)
rf = refunds.merge(f[['order_id', 'is_night', 'since_launch']], left_on='original_order_id', right_on='order_id', how='left', suffixes=('', '_o'), validate='one_to_one')
assert rf.is_night.notna().all(); rf['refund_amount'] = -rf.gmv; rfl = rf[rf.since_launch]
ex['refund_scenario'] = {k: dict(refunded_gmv=float(g.refund_amount.sum()), margin_lost_at_22pct=float(g.refund_amount.sum()*MARGIN)) for k, g in [('Night', rfl[rfl.is_night]), ('Day', rfl[~rfl.is_night])]}
ex['refund_scenario']['night_cm_total_after_refund_scenario'] = (night_cbf-TOTAL_FIXED) - ex['refund_scenario']['Night']['margin_lost_at_22pct']
ex['refund_scenario']['day_cbf_after_refund_scenario'] = Lday.contribution_before_fixed.sum() - ex['refund_scenario']['Day']['margin_lost_at_22pct']
R['extras'] = ex
# cost-driver decomposition for night (since launch)
nn = R['night']
R['night_cost_stack'] = dict(goods_margin=MARGIN*(Lnight.gmv-Lnight.discount).sum(), delivery_fees=nn['delivery_fees'], rider=nn['rider_cost'], packaging=nn['packaging_cost'], fixed=TOTAL_FIXED, net_revenue=nn['net_revenue'])
R['night_cost_stack']['total_costs'] = nn['rider_cost']+nn['packaging_cost']+TOTAL_FIXED
R['night_unit'] = dict(net_rev=nn['net_revenue_per_order'], rider=nn['rider_cost']/nn['delivered_orders'], pack=PACK, fixed=TOTAL_FIXED/nn['delivered_orders'], cbf=nn['cbf_per_order'], cm=nn['cm_per_order_total'])
R['day_unit'] = dict(net_rev=R['day']['net_revenue_per_order'], rider=R['day']['rider_cost']/R['day']['delivered_orders'], pack=PACK, cbf=R['day']['cbf_per_order'], cm=R['day']['cm_per_order_total'])
R['night_cm_pct_by_city_negative'] = city[city.night_cm_per_order < 0].city.tolist()

# ------------------------------------------------------------------ order-level export
oc = ['order_id', 'customer_id', 'city', 'store_id', 'order_ts', 'order_date', 'hour', 'rider_band', 'day_part', 'since_launch', 'weekday', 'experiment_group', 'gmv', 'discount', 'delivery_fee',
      'net_revenue', 'rider_cost', 'packaging_cost', 'store_night_orders', 'fixed_store_cost_alloc', 'contribution_before_fixed', 'contribution_margin', 'cm_pct', 'basket_band', 'on_time']
oo = f[oc].rename(columns={'order_ts': 'order_timestamp_ist', 'hour': 'order_hour', 'rider_band': 'hour_band', 'store_night_orders': 'eligible_night_orders_at_store_that_night'})
oo['order_date'] = oo.order_date.dt.date; oo['cm_pct_flag'] = np.where(f.net_revenue > 0, 'ok', 'net_revenue<=0: pct not defined')
save(oo, 'order_level_unit_economics.csv')

# ------------------------------------------------------------------ validation (all executed)
tol = 1e-6
check('1 Every delivered order exactly once', f'{N_FACT} unique', f'{oo.order_id.nunique()} unique of {len(oo)}', oo.order_id.is_unique and len(oo) == N_FACT)
src = pd.read_csv(IN/'fact_orders.csv', usecols=['order_id', 'gmv', 'discount', 'delivery_fee'])
check('2 Order counts match before/after every join', N_FACT, len(f), len(f) == N_FACT)
check('3 GMV reconciles to fact_orders (also night+day, hourly, city)', f'{src.gmv.sum():.2f}', f'{f.gmv.sum():.2f} / {Lnight.gmv.sum()+Lday.gmv.sum()+f[~f.since_launch].gmv.sum():.2f}', abs(src.gmv.sum()-f.gmv.sum()) < 0.005 and abs(hourly.gmv.sum()-L.gmv.sum()) < 0.005 and abs(city.gmv.sum()-L.gmv.sum()) < 0.005)
check('4 Discounts reconcile to fact_orders', f'{src.discount.sum():.2f}', f'{f.discount.sum():.2f}', abs(src.discount.sum()-f.discount.sum()) < 0.005 and abs(src.delivery_fee.sum()-f.delivery_fee.sum()) < 0.005)
nr = 0.22*(f.gmv-f.discount)+f.delivery_fee
check('5 Net revenue = 22% x (GMV - discount) + fee (independent recompute, every order)', 'max abs diff < 1e-9', f'{(nr-f.net_revenue).abs().max():.2e}', (nr-f.net_revenue).abs().max() < 1e-9)
rid = np.select([f.hour < 4, f.hour < 6, f.hour < 22], [58, 42, 34], 42)
check('6 Rider cost matches the brief\'s hour bands (hours 3, 21, 22 spot-checked; hours 4-5 have no orders so the Rs42 morning rate is never applied)', '0 mismatches', f'{int((rid != f.rider_cost).sum())} mismatches', (rid == f.rider_cost).all() and set(f[f.hour.isin([3, 21, 22])].rider_cost) == {58, 42, 34})
check('7 Packaging = Rs7 x delivered orders', f'{7*N_FACT:,.0f}', f'{f.packaging_cost.sum():,.0f}', f.packaging_cost.sum() == 7*N_FACT)
exp_sn = len(stores[stores.night_enabled])*((LAST_DAY-pd.Timestamp('2026-09-28')).days+1)
check('8 Fixed cost covers every eligible store-night (incl. zero-order)', f'{exp_sn} store-nights = Rs{exp_sn*2300:,.0f}', f'{len(sn)} rows = Rs{sn.fixed_cost.sum():,.0f}; zero-order rows {int((sn.night_orders==0).sum())}', len(sn) == exp_sn and sn.fixed_cost.sum() == exp_sn*2300)
check('9 Allocated + unallocated = total fixed cost', f'{TOTAL_FIXED:,.2f}', f'{sn.allocated_fixed.sum()+sn.unallocated_fixed.sum():,.2f} (order-level allocated {f.fixed_store_cost_alloc.sum():,.2f})',
      abs(sn.allocated_fixed.sum()+sn.unallocated_fixed.sum()-TOTAL_FIXED) < tol and abs(f.fixed_store_cost_alloc.sum()-sn.allocated_fixed.sum()) < 1e-4)
check('10 Night + day orders = delivered orders', N_FACT, f'{int(f.is_night.sum())}+{int((~f.is_night).sum())}', f.is_night.sum()+(~f.is_night).sum() == N_FACT)
check('11 24 hourly order counts sum to total (since launch and all period)', f'{len(L)} / {N_FACT}', f'{int(hourly.orders.sum())} / {int(f.groupby("hour").size().sum())}', hourly.orders.sum() == len(L) and f.groupby('hour').size().sum() == N_FACT and len(hourly) == 24)
check('12 City totals reconcile (orders, GMV, net revenue, CM)', f'{len(L)}, {L.net_revenue.sum():.2f}', f'{int(city.delivered_orders.sum())}, {city.net_revenue.sum():.2f}',
      city.delivered_orders.sum() == len(L) and abs(city.net_revenue.sum()-L.net_revenue.sum()) < 1e-4 and abs(city.contribution_margin.sum()-(all_cbf-TOTAL_FIXED)) < 1e-4)
check('13 Store totals reconcile to the night operation', f'{len(Lnight)}, CM {night_cbf-TOTAL_FIXED:,.2f}', f'{int(store.night_orders.sum())}, CM {store.contribution_after_fixed.sum():,.2f}',
      store.night_orders.sum() == len(Lnight) and abs(store.contribution_after_fixed.sum()-(night_cbf-TOTAL_FIXED)) < 1e-4 and abs(store.fixed_cost_total.sum()-TOTAL_FIXED) < tol)
bad = dict(gmv_le0=(f.gmv <= 0).sum(), disc_lt0=(f.discount < 0).sum(), disc_gt_gmv=(f.discount > f.gmv).sum(), fee_lt0=(f.delivery_fee < 0).sum(), rider_le0=(f.rider_cost <= 0).sum(), nr_le0=(f.net_revenue <= 0).sum())
check('14 No negative / impossible monetary values', 'all zero', str({k: int(v) for k, v in bad.items()}), sum(bad.values()) == 0)
_e = hourly[hourly.orders == 0]
check('15 Division-by-zero guards: no order has net revenue <= 0; empty hours and zero-order store-nights are handled without division', '0 undefined order-level CM%; empty hours show NaN (not 0/inf)', f'{int(oo.cm_pct.isna().sum())} undefined; empty hours {_e.hour.tolist()} with per-order metrics NaN={bool(_e[["cm_per_order","avg_order_value"]].isna().all().all())}; zero-order store-nights {int((sn.night_orders==0).sum())}',
      oo.cm_pct.isna().sum() == 0 and _e[['cm_per_order', 'avg_order_value']].isna().all().all() and np.isfinite(hourly[hourly.orders > 0].select_dtypes('number')).all().all(), 'Hours 04 and 05 have no orders at all (earliest order of the day is 06:00 IST), so their per-order metrics are undefined and reported as blank.')
check('16 No duplicate order_id after joins / in order-level output', 0, int(oo.order_id.duplicated().sum()), not oo.order_id.duplicated().any())
miss = f[['rider_cost', 'packaging_cost', 'net_revenue']].isna().sum().sum()
check('17 No missing cost assignments', 0, int(miss), miss == 0 and (f[f.is_night & f.since_launch].fixed_store_cost_alloc > 0).all())
check('18 Night = [00:00,04:00) IST: recomputed flag equals M1 flag, boundary hours 3 vs 4 correct, no pre-launch night orders, no night order at non-night store',
      '0 differences', f'{int((f.is_night != f.is_night_ist).sum())} diff; hr3 night={f[f.hour==3].is_night.all()}, hr4 night={f[f.hour==4].is_night.any()}; pre-launch night {int((f.is_night & ~f.since_launch).sum())}; non-enabled {int((f.is_night & ~f.night_enabled).sum())}',
      (f.is_night == f.is_night_ist).all() and f[f.hour == 3].is_night.all() and not f[f.hour == 4].is_night.any() and not (f.is_night & ~f.since_launch).any() and not (f.is_night & ~f.night_enabled).any())
check('19 Allocation: each store-night with orders allocates exactly Rs2,300 across its orders', '0 store-nights off', f'{int(((f[elig].groupby(["store_id","order_date"]).fixed_store_cost_alloc.sum()-2300).abs()>1e-6).sum())} off', ((f[elig].groupby(['store_id', 'order_date']).fixed_store_cost_alloc.sum()-2300).abs() < 1e-6).all())
check('20 Contribution identity: CM = net revenue - rider - packaging - fixed (aggregate)', f'{L.net_revenue.sum()-L.rider_cost.sum()-L.packaging_cost.sum()-TOTAL_FIXED:,.2f}', f'{L.contribution_margin.sum():,.2f}', abs(L.net_revenue.sum()-L.rider_cost.sum()-L.packaging_cost.sum()-TOTAL_FIXED-L.contribution_margin.sum()) < 1e-4)
check('21 Cancelled and refund rows excluded from the delivered model', '0 overlap', f'{len(set(canc.order_id)&set(f.order_id))} cancelled, {len(set(refunds.order_id)&set(f.order_id))} refund-id overlaps', not (set(canc.order_id) & set(f.order_id)) and not (set(refunds.order_id) & set(f.order_id)))
check('22 Source files unmodified during run', 'hashes equal', 'equal', src_hash == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(IN.iterdir())})
save(pd.DataFrame(V), 'validation_results.csv'); R['validation'] = dict(total=len(V), passed=sum(v['result'] == 'PASS' for v in V))
R['source_hashes'] = src_hash; R['window'] = dict(first_order=str(f.created_at_ist.min()), last_order=str(f.created_at_ist.max()), launch='2026-09-28')
R['pre_launch_orders'] = int((~f.since_launch).sum())

# ------------------------------------------------------------------ charts
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 130})
RS = FuncFormatter(lambda x, _: f'Rs{x:,.0f}'); NIGHT_C, DAY_C, NEG_C = '#2b3a67', '#e0a458', '#b5403a'
def done(name): plt.tight_layout(); plt.savefig(CH/name); plt.close()
# 1
fig, ax = plt.subplots(1, 2, figsize=(9, 4))
vals = [R['night']['cm_per_order_total'], R['day']['cm_per_order_total']]
ax[0].bar(['Night', 'Day'], vals, color=[NIGHT_C, DAY_C]); ax[0].axhline(0, color='k', lw=.8); ax[0].yaxis.set_major_formatter(RS); ax[0].set_title('Contribution margin per order (since launch)')
for i, v in enumerate(vals): ax[0].text(i, v, f'Rs{v:,.2f}', ha='center', va='bottom' if v >= 0 else 'top')
tot = [R['night']['contribution_margin_total']/1e5, R['day']['contribution_margin_total']/1e5]
ax[1].bar(['Night', 'Day'], tot, color=[NIGHT_C, DAY_C]); ax[1].axhline(0, color='k', lw=.8); ax[1].set_title('Total contribution margin (Rs lakh)')
for i, v in enumerate(tot): ax[1].text(i, v, f'{v:,.2f}', ha='center', va='bottom' if v >= 0 else 'top')
done('01_night_vs_day_cm.png')
# 2
fig, ax = plt.subplots(figsize=(10, 4.2)); ax.bar(hourly.hour, hourly.cm_per_order.fillna(0), color=[NEG_C if v < 0 else (NIGHT_C if h < 4 else DAY_C) for h, v in zip(hourly.hour, hourly.cm_per_order)]); ax.text(4.5, 2, 'no orders\n04:00-05:59', ha='center', fontsize=8, color='grey')
ax.axhline(0, color='k', lw=.8); ax.set_xticks(range(24)); ax.yaxis.set_major_formatter(RS); ax.set_xlabel('Order hour (IST)'); ax.set_ylabel('CM per order'); ax.set_title('Contribution margin per order by hour, since launch (red = negative; navy = night hours)'); done('02_cm_per_order_by_hour.png')
# 3
fig, ax = plt.subplots(figsize=(7, 4)); c2 = city.sort_values('cm_per_order'); ax.barh(c2.city, c2.cm_per_order, color=[NEG_C if v < 0 else NIGHT_C for v in c2.cm_per_order]); ax.axvline(0, color='k', lw=.8)
ax.xaxis.set_major_formatter(RS); ax.set_title('Contribution margin per order by city (all orders since launch)')
for i, v in enumerate(c2.cm_per_order): ax.text(v, i, f' Rs{v:,.2f}', va='center', ha='left' if v >= 0 else 'right')
done('03_cm_per_order_by_city.png')
# 4
fig, ax = plt.subplots(figsize=(8, 4.2)); x = np.arange(len(city)); w = .38; cs = city.sort_values('city')
ax.bar(x-w/2, cs.night_cm_per_order, w, label='Night', color=NIGHT_C); ax.bar(x+w/2, cs.day_cm_per_order, w, label='Day', color=DAY_C); ax.set_xticks(x); ax.set_xticklabels(cs.city); ax.axhline(0, color='k', lw=.8)
ax.yaxis.set_major_formatter(RS); ax.set_title('Night vs day contribution margin per order, by city (since launch)'); ax.legend(); done('04_city_night_vs_day.png')
# 5
fig, ax = plt.subplots(figsize=(9, 5)); s2 = store.sort_values('contribution_after_fixed'); ax.barh(s2.store_id, s2.contribution_after_fixed/1e3, color=[NEG_C if v < 0 else NIGHT_C for v in s2.contribution_after_fixed])
ax.axvline(0, color='k', lw=.8); ax.set_xlabel('Night contribution after fixed store cost (Rs thousand, 56 nights)'); ax.set_title('Store-level night contribution ranking'); done('05_store_ranking.png')
# 6
fig, ax = plt.subplots(figsize=(8, 4)); ax.hist(sn.night_orders, bins=range(0, int(sn.night_orders.max())+5, 3), color=NIGHT_C, edgecolor='white')
ax.axvline(R['break_even']['overall']['break_even_orders_per_store_night'], color=NEG_C, ls='--', label=f"Break-even ~{R['break_even']['overall']['break_even_orders_per_store_night']:.1f} orders (average economics)"); ax.legend()
ax.set_xlabel('Delivered night orders in a store-night'); ax.set_ylabel('Number of store-nights'); ax.set_title(f'Distribution of orders per night-enabled store-night (n={len(sn)})'); done('06_store_night_distribution.png')
# 7
fig, ax = plt.subplots(figsize=(8, 4)); cs_ = R['night_cost_stack']
items = [('Goods margin\n(22%)', cs_['goods_margin']), ('Delivery fees', cs_['delivery_fees']), ('Rider (variable)', -cs_['rider']), ('Packaging (variable)', -cs_['packaging']), ('Fixed store (night)', -cs_['fixed'])]
ax.bar([i[0] for i in items], [i[1]/1e5 for i in items], color=[NIGHT_C, NIGHT_C, DAY_C, DAY_C, NEG_C]); ax.axhline(0, color='k', lw=.8); ax.set_ylabel('Rs lakh'); ax.set_title('Night operation since launch: revenue vs variable and fixed costs')
for i, (_, v) in enumerate(items): ax.text(i, v/1e5, f'{v/1e5:,.2f}', ha='center', va='bottom' if v >= 0 else 'top')
done('07_cost_breakdown_night.png')
# 8
fig, ax = plt.subplots(figsize=(9, 4.6)); sb = be[be.level == 'store'].merge(store[['store_id']], on='store_id' if 'store_id' in be else 'key', how='left') if False else be[be.level == 'store'].sort_values('avg_orders_per_store_night')
xx = np.arange(len(sb)); ax.bar(xx-.2, sb.avg_orders_per_store_night, .4, label='Actual avg night orders', color=NIGHT_C); ax.bar(xx+.2, sb.break_even_orders_per_store_night, .4, label='Break-even orders', color=NEG_C)
ax.set_xticks(xx); ax.set_xticklabels(sb.key, rotation=60); ax.set_ylabel('Orders per store-night'); ax.set_title('Actual vs break-even night orders per store-night (store-specific economics)'); ax.legend(); done('08_actual_vs_breakeven.png')
# 9
fig, ax = plt.subplots(figsize=(9, 4.4)); sp = sens[sens.scenario.str.startswith(('Current', 'Fixed store cost', 'Fixed cost at', 'Remove free', 'Revert free', 'Night rider'))]
ax.barh(sp.scenario, sp.night_cm_total/1e5, color=[NEG_C if v < 0 else NIGHT_C for v in sp.night_cm_total]); ax.axvline(0, color='k', lw=.8); ax.invert_yaxis(); ax.set_xlabel('Total night contribution margin (Rs lakh, since launch)')
ax.set_title('Sensitivity: night contribution under scenarios (first bar = actual)'); done('09_sensitivity.png')
# 10
fig, ax = plt.subplots(1, 2, figsize=(10, 4)); ax[0].bar(wk.weekday.str[:3], wk.orders_per_store_night, color=NIGHT_C); ax[0].set_title('Night orders per store-night by weekday'); ax[0].set_ylabel('Orders')
ax[1].bar(wk.weekday.str[:3], wk.cm_per_order, color=[NEG_C if v < 0 else NIGHT_C for v in wk.cm_per_order]); ax[1].axhline(0, color='k', lw=.8); ax[1].yaxis.set_major_formatter(RS); ax[1].set_title('Night CM per order by weekday'); done('10_night_by_weekday.png')
# 11 experiment
fig, ax = plt.subplots(1, 2, figsize=(9, 4)); e2 = exp.set_index('group')
ax[0].bar(e2.index, e2.night_orders_per_user, color=[NIGHT_C, DAY_C]); ax[0].set_title('Night orders per assigned user'); ax[1].bar(e2.index, e2.night_cbf_per_assigned_user, color=[NIGHT_C, DAY_C]); ax[1].yaxis.set_major_formatter(RS); ax[1].set_title('Night contribution before fixed cost per assigned user'); done('11_experiment_groups.png')

def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, pd.Timestamp): return str(o)
    return o
(ROOT/'datasets/results.json').write_text(json.dumps(clean(R), indent=1))
print('validation', R['validation']); print(json.dumps(clean({k: R[k] for k in ['night', 'day', 'overall_since_launch', 'store_nights', 'util', 'city', 'hourly']}), indent=1)[:6000])
