#!/usr/bin/env python3
"""Supporting (Python-only, labelled as such) numbers used in the interpretation sections."""
from pathlib import Path
import json, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; IN = ROOT/'inputs/m1_cleaned'; T = ROOT/'tables'; LAUNCH = pd.Timestamp('2026-09-28')
f = pd.read_csv(IN/'fact_orders.csv', parse_dates=['created_at_ist']); rf = pd.read_csv(IN/'fact_refunds.csv'); expa = pd.read_csv(IN/'dim_experiment_assignment.csv')
f['night'] = f.created_at_ist.dt.hour < 4; L = f[f.created_at_ist >= LAUNCH]; X = {}
day = L[~L.night].groupby('customer_id').size(); night = L[L.night].groupby('customer_id').size()
X['day_customers'] = len(day); X['day_repeat_rate_pct'] = float((day >= 2).mean()*100); X['day_orders_per_day_customer'] = float(day.mean())
ids = expa.customer_id; dpu = day.reindex(ids, fill_value=0); nc = ids.isin(night.index)
X['day_orders_per_user_night_customers'] = float(dpu[nc.values].mean()); X['day_orders_per_user_other_customers'] = float(dpu[~nc.values].mean())
# like-for-like benchmark: repeat rate among DAY customers whose first day order falls in the first 4 weeks, at the same two-order threshold
first_day = L[~L.night].groupby('customer_id').created_at_ist.min(); e = day[first_day < LAUNCH+pd.Timedelta(days=28)]; X['day_repeat_rate_first4w_pct'] = float((e >= 2).mean()*100); X['day_first4w_n'] = len(e)
# refund rates by city and band (original-order attribution), since launch
r = rf[['original_order_id', 'gmv']].rename(columns={'gmv': 'rg'}).merge(L[['order_id', 'city', 'night']], left_on='original_order_id', right_on='order_id')
rows = []
for (c, n), d in L.groupby(['city', 'night']):
    rr = r[(r.city == c) & (r.night == n)]; rows.append(dict(city=c, segment='Night' if n else 'Day', delivered_orders=len(d), refunded_orders=len(rr), refund_order_rate_pct=len(rr)/len(d)*100, refund_gmv_rate_pct=-rr.rg.sum()/d.gmv.sum()*100))
pd.DataFrame(rows).to_csv(T/'extra_refund_by_city.csv', index=False, float_format='%.4f')
rc = f.merge(rf[['original_order_id', 'gmv']].rename(columns={'gmv': 'rg'}), left_on='order_id', right_on='original_order_id', how='left').groupby('city').apply(lambda d: -d.rg.sum()/d.gmv.sum()*100, include_groups=False)
X['refund_gmv_rate_by_city_all_pct'] = rc.to_dict()
json.dump(X, open(T/'extras.json', 'w'), indent=1); print(json.dumps(X, indent=1)); print(pd.DataFrame(rows).round(2))
