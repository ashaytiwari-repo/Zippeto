#!/usr/bin/env python3
"""Start a local MySQL 8.0 server, load the data, execute every SQL file and compare each result with the Python answers."""
import subprocess, json, io, shutil, time, os, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; SQL = ROOT/'sql'; T = ROOT/'tables'; OUT = T/'sql_results'; OUT.mkdir(exist_ok=True)
D = Path('/tmp/m3mysql'); SOCK = str(D/'s.sock')
def sh(cmd, **k): return subprocess.run(cmd, shell=True, capture_output=True, text=True, **k)
def start():
    if (D/'s.sock').exists() and sh(f'mysqladmin --socket={SOCK} -u root ping').returncode == 0: return
    shutil.rmtree(D, ignore_errors=True); D.mkdir(parents=True); sh(f'mkdir -p /var/run/mysqld && chown mysql:mysql /var/run/mysqld {D}')
    r = sh(f'mysqld --initialize-insecure --user=root --datadir={D}/d --log-error={D}/init.log'); assert r.returncode == 0, open(f'{D}/init.log').read()[-800:]
    sh(f'mysqld --user=root --datadir={D}/d --local-infile=1 --socket={SOCK} --skip-networking --mysqlx=OFF --daemonize --log-error={D}/err.log --innodb-buffer-pool-size=512M')
    for _ in range(60):
        if sh(f'mysqladmin --socket={SOCK} -u root ping').returncode == 0: break
        time.sleep(1)
def mysql(path, db=None):
    r = sh(f'cd {ROOT} && mysql --socket={SOCK} --local-infile=1 -u root {db or ""} -B --column-names < {path}'); assert r.returncode == 0, f'{path}: {r.stderr[:600]}'; return r.stdout
start()
# the cost parameters typed into 00_setup.sql must equal the cost files
cost = json.loads((ROOT/'inputs/cost/cost_sheet.json').read_text()); assert (cost['gross_margin_on_goods'], cost['packaging_cost_per_order'], cost['night_store_cost_per_store_per_night_inr']) == (0.22, 7.0, 2300.0)
mysql(SQL/'00_setup.sql')
A = json.loads((T/'answers.json').read_text()); rep = []
def run(q): 
    out = mysql(SQL/f'{q}.sql', 'zippto_m3'); (OUT/f'{q}.tsv').write_text(out); df = pd.read_csv(io.StringIO(out), sep='\t', na_values=['NULL']); return df
def compare(q, sql_df, py_df, keys):
    py_df = py_df.copy(); sql_df = sql_df.copy()
    for k in keys: py_df[k] = py_df[k].astype(str); sql_df[k] = sql_df[k].astype(str)
    m = py_df.merge(sql_df, on=keys, suffixes=('_py', '_sql'), how='outer', indicator=True) if keys else None
    if keys: assert (m._merge == 'both').all(), f'{q}: row mismatch\n{m[m._merge != "both"]}'
    else: m = pd.concat([py_df.reset_index(drop=True).add_suffix('_py'), sql_df.reset_index(drop=True).add_suffix('_sql')], axis=1)
    n = 0; bad = []
    for c in [c for c in py_df.columns if c not in keys and c in sql_df.columns]:
        a, b = m[c+'_py'], m[c+'_sql']
        for i in range(len(m)):
            x, y = a.iloc[i], b.iloc[i]
            if isinstance(x, str) or isinstance(y, str): ok = str(x) == str(y)
            else: ok = (pd.isna(x) and pd.isna(y)) or abs(float(x)-float(y)) <= 1e-6*max(1, abs(float(x))) + 1e-6
            n += 1
            if not ok: bad.append((q, c, m.iloc[i][keys].tolist() if keys else i, x, y))
        rep.append(dict(question=q, column=c, rows=len(m), result='MATCH' if not any(b_[1] == c for b_ in bad) else 'MISMATCH'))
    return n, bad
tests = [('q02_net_gmv_by_city', 'q2_net_gmv_by_city', ['city']), ('q03_night_share', 'q3_night_share', ['scope']), ('q04_aov', 'q4_aov', ['scope']), ('q05_on_time', 'q5_on_time', ['scope', 'segment']),
         ('q06_contribution', 'q6_contribution', ['segment']), ('q07_night_cm_by_city', 'q7_night_cm_by_city', ['city']), ('q08b_night_repeat_by_group', 'q8_by_group', ['group']), ('q09_refunds', 'q9_refunds', ['scope', 'segment']),
         ('q10b_duplicate_categories', 'q10_duplicate_categories', ['category']), ('q12_experiment', 'q12_experiment', ['metric'])]
allbad = []; total = 0
for q, tname, keys in tests:
    s = run(q); p = pd.read_csv(T/f'{tname}.csv'); n, bad = compare(q, s, p, keys); total += n; allbad += bad
# single-row answers
def one(q, d, skip=()):
    global total
    s = run(q).iloc[0]; n = 0
    for k, v in d.items():
        if k in s.index and k not in skip and not isinstance(v, (dict, list)):
            x, y = float(v), float(s[k]); ok = abs(x-y) <= 1e-6*max(1, abs(x))+1e-6; n += 1
            rep.append(dict(question=q, column=k, rows=1, result='MATCH' if ok else 'MISMATCH'))
            if not ok: allbad.append((q, k, 'single', v, s[k]))
    total += n
one('q01_total_delivered', A['q1']); one('q08_night_repeat', A['q8']); one('q10_duplicates', A['q10']); one('q11_utc_rows', A['q11']); one('q11b_night_misclassification', A['q11_impact'])
res = pd.DataFrame(rep); res.to_csv(T/'sql_python_comparison.csv', index=False)
print(f'values compared: {total}; mismatches: {len(allbad)}'); print(res.result.value_counts().to_dict())
for b in allbad: print('MISMATCH', b)
(T/'sql_python_summary.json').write_text(json.dumps(dict(values_compared=total, mismatches=len(allbad), columns_checked=len(res), questions=sorted(res.question.unique().tolist())), indent=1))
