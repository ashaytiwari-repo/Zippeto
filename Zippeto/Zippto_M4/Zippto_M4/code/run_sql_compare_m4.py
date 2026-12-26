#!/usr/bin/env python3
"""Run the M4 SQL files on a local MySQL 8.0 server and compare each result with the Python analysis."""
import subprocess, json, io, shutil, time
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; SQL = ROOT/'sql'; T = ROOT/'tables'; OUT = T/'sql_results'; OUT.mkdir(exist_ok=True); D = Path('/tmp/m4mysql'); SOCK = str(D/'s.sock')
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
def start():
    if sh(f'mysqladmin --socket={SOCK} -u root ping').returncode == 0: return
    shutil.rmtree(D, ignore_errors=True); D.mkdir(parents=True); sh(f'mkdir -p /var/run/mysqld && chown mysql:mysql /var/run/mysqld {D}')
    r = sh(f'mysqld --initialize-insecure --user=root --datadir={D}/d --log-error={D}/init.log'); assert r.returncode == 0
    sh(f'mysqld --user=root --datadir={D}/d --local-infile=1 --socket={SOCK} --skip-networking --mysqlx=OFF --daemonize --log-error={D}/err.log --innodb-buffer-pool-size=512M')
    for _ in range(60):
        if sh(f'mysqladmin --socket={SOCK} -u root ping').returncode == 0: break
        time.sleep(1)
def mysql(path, db=None):
    r = sh(f'cd {ROOT} && mysql --socket={SOCK} --local-infile=1 -u root {db or ""} -B < {path}'); assert r.returncode == 0, f'{path}: {r.stderr[:500]}'; return r.stdout
start(); cost = json.loads((ROOT/'inputs/cost/cost_sheet.json').read_text()); assert (cost['gross_margin_on_goods'], cost['packaging_cost_per_order']) == (0.22, 7.0)
mysql(SQL/'m4_00_setup.sql'); R = json.loads((T/'results.json').read_text()); rep = []; bad = []
def run(q): out = mysql(SQL/f'{q}.sql', 'zippto_m4'); (OUT/f'{q}.tsv').write_text(out); return pd.read_csv(io.StringIO(out), sep='\t')
def cmp(q, col, x, y, key):
    ok = (str(x) == str(y)) if isinstance(x, str) or isinstance(y, str) else (abs(float(x)-float(y)) <= 1e-6*max(1, abs(float(x)))+1e-6); rep.append(dict(file=q, key=key, column=col, python=x, sql=y, result='MATCH' if ok else 'MISMATCH'))
    if not ok: bad.append((q, key, col, x, y))
# 01 assignment
a = run('m4_01_assignment_validation').iloc[0]; s = R['srm']
for col, py in [('assignment_rows', R['n']['assigned']), ('unique_customers', R['n']['assigned']), ('duplicate_rows', 0), ('customers_in_both_groups', 0), ('unassigned_customers', 0), ('unmatched_orders', 0), ('distinct_assignment_dates', 1), ('treatment', s['actual_treat']), ('control', s['actual_ctl']), ('srm_chi2', s['chi2'])]: cmp('m4_01', col, py, a[col], 'all')
# 02 group metrics
g = run('m4_02_itt_metrics').set_index('group'); name = {'free_delivery': 'treatment', 'control': 'control'}
for sq, py in name.items():
    for col in [c for c in g.columns if c in R['group'][py]]: cmp('m4_02', col, R['group'][py][col], g.loc[sq, col], sq)
# 03 weekly
w = run('m4_03_weekly'); wk = pd.read_csv(T/'weekly_metrics.csv')
for _, r in wk.iterrows():
    for sq, p in [('free_delivery', 'treat'), ('control', 'control')]:
        row = w[(w.week == r.week) & (w.group == sq)].iloc[0]
        for sc_, pc_ in [('customers', 'customers'), ('converters', 'converters'), ('conv_pct', 'conv_pct'), ('orders', 'orders'), ('orders_per_cust', 'orders_per_cust'), ('gmv', 'gmv'), ('gmv_per_cust', 'gmv_per_cust'), ('vc', 'vc'), ('vc_per_cust', 'vc_per_cust')]: cmp('m4_03', sc_, r[f'{p}_{pc_}'], row[sc_], f'{sq} wk{int(r.week)}')
# 04 baseline
b = run('m4_04_baseline_balance').set_index('group'); bal = pd.read_csv(T/'baseline_balance.csv').set_index('variable')
for sq, p in [('free_delivery', 'treat'), ('control', 'control')]:
    for col, v in [('tenure_days', 'Tenure at assignment (days)'), ('pre_orders', 'Pre-launch delivered orders per customer'), ('pre_gmv', 'Pre-launch GMV per customer (Rs)'), ('share_pre_order', 'Share with >=1 pre-launch order')]: cmp('m4_04', col, bal.loc[v, f'{p}_mean'], b.loc[sq, col], sq)
# 05 city
c = run('m4_05_city'); het = pd.read_csv(T/'heterogeneity.csv'); het = het[het.dimension == 'City']
for _, r in het.iterrows():
    for sq, p in [('free_delivery', 'treat'), ('control', 'control')]:
        row = c[(c.city == r.segment) & (c.group == sq)].iloc[0]
        for sc_, pc_ in [('customers', 'n'), ('conv_pct', 'conv_pct'), ('orders_pc', 'orders_pc'), ('gmv_pc', 'gmv_pc'), ('vc_pc', 'vc_pc')]: cmp('m4_05', sc_, r[f'{p}_{pc_}'], row[sc_], f'{r.segment} {sq}')
res = pd.DataFrame(rep); res.to_csv(T/'sql_python_comparison.csv', index=False); print(f'values compared: {len(res)}; mismatches: {len(bad)}')
for b_ in bad[:20]: print('MISMATCH', b_)
(T/'sql_python_summary.json').write_text(json.dumps(dict(values_compared=len(res), mismatches=len(bad), files=sorted(res.file.unique().tolist())), indent=1))
