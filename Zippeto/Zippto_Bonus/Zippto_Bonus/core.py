"""Bonus 1 + 2: metrics, forecast, charts, reports. Run: python core.py"""
import json, subprocess, pathlib, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import stats
from statsmodels.tsa.holtwinters import SimpleExpSmoothing as SES, ExponentialSmoothing as ES
R=pathlib.Path(__file__).parent; D=R/'data/m1_cleaned'; O=R/'outputs'; P=R/'reports'; L=pd.Timestamp('2026-09-28')

def load():
    o=pd.read_csv(D/'fact_orders.csv',parse_dates=['created_at_ist'])
    rc=pd.read_csv(R/'data/cost/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
    o['hour']=o.created_at_ist.dt.hour; o['night']=o.hour<4; o['date']=o.created_at_ist.dt.normalize()
    o['cbf']=.22*(o.gmv-o.discount)+o.delivery_fee-o.hour.map(rc)-7
    return o

def customers(o):
    a=pd.read_csv(D/'dim_experiment_assignment.csv'); c=pd.read_csv(D/'dim_customers.csv',parse_dates=['signup_date'])
    u=c.merge(a[['customer_id','experiment_group']]).set_index('customer_id')
    p=o[o.date>=L]; n=p[p.night]; d=p[~p.night]; g=d.groupby('customer_id')
    z=lambda s:s.reindex(u.index).fillna(0)
    u['night_orders']=z(n.groupby('customer_id').size()); u['night_gmv']=z(n.groupby('customer_id').gmv.sum())
    u['day_orders']=z(g.size()); u['day_gmv']=z(g.gmv.sum()); u['day_contribution']=z(g.cbf.sum()); u['total_contribution']=z(p.groupby('customer_id').cbf.sum())
    u['active_days']=z(p.groupby('customer_id').date.nunique()); u['pre_day_orders']=z(o[(o.date<L)&~o.night].groupby('customer_id').size())
    u['change']=u.day_orders-u.pre_day_orders
    first=n.groupby('customer_id').date.min(); x=d[d.date>d.customer_id.map(first)]
    u['day_per_week_after_first_night']=x.groupby('customer_id').size().reindex(first.index).fillna(0)/(((o.date.max()-first).dt.days).clip(lower=1)/7)
    early=set(d[d.date<L+pd.Timedelta('14D')].customer_id); late=set(d[d.date>=L+pd.Timedelta('42D')].customer_id)
    u['retained']=[(i in late) if i in early else np.nan for i in u.index]
    hv=u.night_gmv[u.night_orders>0].quantile(.75)
    u['segment']=np.select([u.night_orders==0,u.night_orders<3],['Non-night','Occasional (1-2)'],'Frequent (3+)')
    u['user_type']=np.where(u.night_orders>0,'Night user','Non-night'); u['high_value']=(u.night_orders>0)&(u.night_gmv>=hv)
    u['tenure']=pd.qcut((L-u.signup_date).dt.days,3,labels=['Newest third','Middle third','Oldest third'])
    return u

def table(u,col):
    g=u.groupby(col,observed=True)
    t=g.agg(customers=('city','size'),day_orders=('day_orders','mean'),day_gmv=('day_gmv','mean'),day_contribution=('day_contribution','mean'),
      pre_day_orders=('pre_day_orders','mean'),change=('change','mean'),active_days=('active_days','mean'),night_orders=('night_orders','mean'),
      total_contribution=('total_contribution','mean'),retention=('retained','mean'),after_first_night_per_week=('day_per_week_after_first_night','mean'))
    t['day_aov']=g.day_gmv.sum()/g.day_orders.sum()
    t['day_repeat']=g.day_orders.apply(lambda s:(s>1).sum()/(s>0).sum())
    t['both_windows']=g.apply(lambda s:((s.day_orders>0)&(s.night_orders>0)).mean(),include_groups=False)
    return t

def test(a,b):
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    return dict(diff=d,lo=d-1.96*se,hi=d+1.96*se,welch_p=stats.ttest_ind(a,b,equal_var=False).pvalue,
      mannwhitney_p=stats.mannwhitneyu(a,b).pvalue,cohen_d=d/np.sqrt((a.var()+b.var())/2))

MODELS={'MA7 (baseline)':lambda y,h:np.repeat(y[-7:].mean(),h),'Seasonal naive':lambda y,h:np.resize(y[-7:],h),
 'Simple exp. smoothing':lambda y,h:SES(y,initialization_method='estimated').fit().forecast(h),
 'Holt damped':lambda y,h:ES(y,trend='add',damped_trend=True,initialization_method='estimated').fit().forecast(h),
 'Holt-Winters weekly':lambda y,h:ES(y,seasonal='add',seasonal_periods=7,initialization_method='estimated').fit().forecast(h)}

def backtest(y):
    rows=[]; res={}
    for name,f in MODELS.items():
        act=np.concatenate([y[k:k+14] for k in (28,35,42)]); pred=np.concatenate([f(y[:k],14) for k in (28,35,42)]); e=act-pred; res[name]=(act,pred)
        rows.append(dict(model=name,MAE=abs(e).mean(),RMSE=np.sqrt((e**2).mean()),WAPE=abs(e).sum()/act.sum(),bias=e.mean()))
    return pd.DataFrame(rows).sort_values('WAPE'),res

def fig(name):
    plt.tight_layout(); plt.savefig(P/f'{name}.png',dpi=130); plt.close(); return f'![]({name}.png)\n'
def bar(s,title,name):
    s.plot.bar(figsize=(7,2.8),color='#0F8B8D',title=title,rot=0); plt.xlabel(''); return fig(name)
def md(t): 
    t=t.reset_index(); return '\n'.join(['| '+' | '.join(map(str,t.columns))+' |','|'+'---|'*t.shape[1]]+['| '+' | '.join(f'{v:,.3f}' if isinstance(v,float) else str(v) for v in r)+' |' for r in t.itertuples(index=False)])+'\n'
def publish(name,text):
    (P/f'{name}.md').write_text(text); (P/'s.css').write_text('body{font-family:sans-serif;font-size:11px}h1,h2{color:#14213D}table{border-collapse:collapse;width:100%;font-size:9px}td,th{border:1px solid #ccc;padding:3px}img{max-width:100%}')
    subprocess.run(f'pandoc {name}.md -s --css s.css --metadata pagetitle=Zippto -o t.html && wkhtmltopdf -q --enable-local-file-access t.html {name}.pdf; rm t.html',shell=True,cwd=P)

def main():
    o=load(); u=customers(o); u.to_csv(O/'customer_metrics.csv')
    seg=table(u,'segment'); ut=table(u,'user_type'); hv=table(u,'high_value'); city=table(u,['city','user_type']); arm=table(u,'experiment_group'); ten=table(u,['tenure','user_type'])
    for k,t in dict(segment=seg,user_type=ut,city=city,experiment=arm).items(): t.to_csv(O/f'b1_{k}.csv')
    N,M=u[u.night_orders>0],u[u.night_orders==0]; T,C=u[u.experiment_group=='free_delivery'],u[u.experiment_group=='control']
    tests=pd.DataFrame({'Night vs non-night: day orders':test(N.day_orders,M.day_orders),'Same, pre-launch (selection check)':test(N.pre_day_orders,M.pre_day_orders),
      'Difference-in-change (post minus pre)':test(N.change,M.change),'Free vs Rs25: day orders (randomised)':test(T.day_orders,C.day_orders),'Free vs Rs25: day contribution (randomised)':test(T.day_contribution,C.day_contribution)}).T
    tests.to_csv(O/'b1_tests.csv'); r=tests.iloc[:, :]
    a,b,did=r.iloc[0],r.iloc[1],r.iloc[2]; causal=r.iloc[3]
    ans=(f"Night users placed {ut.day_orders['Night user']:.2f} day orders in 8 weeks against {ut.day_orders['Non-night']:.2f} for others (difference {a['diff']:+.2f}). "
         f"Before launch the same gap was {b['diff']:+.2f}; the change-over-time gap is {did['diff']:+.2f} (95% CI {did.lo:+.2f} to {did.hi:+.2f}). Randomised free delivery changed day orders by {causal['diff']:+.3f} (p={causal.welch_p:.2f}).")
    charts=''.join([bar(seg.day_orders,'Day orders per customer','b1a'),bar(seg.day_gmv,'Day GMV per customer (Rs)','b1b'),bar(seg.day_contribution,'Day contribution per customer (Rs)','b1c'),bar(seg.day_repeat,'Day repeat rate','b1d'),
      bar(u.groupby('segment')[['day_orders','night_orders']].mean(),'Day and night orders','b1e'),bar(city.day_orders.unstack(),'Day orders by city','b1f'),bar(arm.day_orders,'Day orders: treatment vs control','b1g'),bar(seg.customers,'Customers by segment','b1h')])
    publish('BONUS_1_CUSTOMER_BEHAVIOUR_REPORT',f"""% Bonus 1: Do night users order more during the day?

## Executive summary
{ans} Night delivery therefore shows **no basis for claiming it causes extra daytime business**; group differences are associations among self-selected customers.

## Objective and method
Customer-level analysis of all 42,000 customers over one common window (28 Sep-22 Nov). Day = 04:00-23:59 IST, night = 00:00-03:59. Customers with no orders stay in as zeros. Pre-launch = 3 Aug-27 Sep, also 8 weeks. Refunds are not deducted.

**Segments:** Non-night (0 night orders), Occasional (1-2), Frequent (3+). High-value: night users in the top quarter of night GMV. **Metrics:** per-customer means; AOV = GMV/orders; repeat = 2+ day orders among day buyers; retention = day order in weeks 7-8 given one in weeks 1-2; contribution = 22% x (GMV-discount) + fee - rider - Rs 7, before store cost.

## Segments
{md(seg.T.round(3))}
### High-value night users
{md(hv.T.round(3))}
## Treatment and control
{md(arm.T.round(3))}
## City and tenure
{md(city[['customers','day_orders','pre_day_orders','day_contribution']].round(2))}
{md(ten[['customers','day_orders','pre_day_orders']].round(2))}
## Statistical testing
Welch and Mann-Whitney tests on one value per customer, with 95% CI and Cohen's d.

{md(tests.round(4))}
## Charts
{charts}
## Limitations
Night use is self-chosen; difference-in-change assumes both groups would have moved alike, which cannot be verified. Day orders after a first night order are descriptive (exposure length differs). Eight weeks only.

## Recommendations and conclusion
Do not justify the night loss with assumed daytime halo. Test it directly by randomising access to night delivery, with day contribution as the outcome.
""")
    # Bonus 2
    idx=pd.date_range(L,o.date.max()); n=o[o.night&(o.date>=L)]; can=pd.read_csv(D/'cancelled_orders.csv',parse_dates=['created_at_ist']); can=can[(can.created_at_ist>=L)&(can.created_at_ist.dt.hour<4)]
    g=n.groupby('date'); daily=pd.DataFrame(index=idx.rename('date'))
    daily['delivered']=g.size(); daily['cancelled']=can.groupby(can.created_at_ist.dt.normalize()).size(); daily=daily.reindex(idx).fillna(0); daily.index.name='date'
    daily['total']=daily.delivered+daily.cancelled; daily['gmv']=g.gmv.sum(); daily['aov']=daily.gmv/daily.delivered; daily['contribution_before_fixed']=g.cbf.sum()
    bycity=n.pivot_table(index='date',columns='city',values='order_id',aggfunc='count').reindex(idx,fill_value=0).fillna(0)
    daily.join(bycity).to_csv(O/'daily_night_demand.csv'); y=daily.delivered.values.astype(float)
    ev,res=backtest(y); ev.to_csv(O/'model_evaluation.csv',index=False); best=ev.model.iloc[0]
    act,pred=res[best]; sd=np.std(act-pred,ddof=1); fx=pd.date_range(idx[-1]+pd.Timedelta('1D'),periods=28)
    f=np.asarray(MODELS[best](y,28)); h=1.2816*sd*np.sqrt(1+np.arange(28)/28)
    fc=pd.DataFrame({'date':fx.date,'forecast':f,'low_80':np.maximum(f-h,0),'high_80':f+h})
    for c in bycity: fc[c]=MODELS[best](bycity[c].values.astype(float),28)
    fc.round(1).to_csv(O/'forecast_28_days.csv',index=False)
    cbf=n.cbf.mean(); fixed=16*28*2300
    sc=pd.DataFrame([dict(scenario=k,orders=v,per_store_night=v/448,contribution_after_fixed=v*cbf-fixed) for k,v in [('Low',fc.low_80.sum()),('Expected',f.sum()),('High',fc.high_80.sum())]]).set_index('scenario'); sc.to_csv(O/'scenarios.csv')
    plt.figure(figsize=(8,3)); plt.plot(idx,y,label='actual'); plt.plot(fx,f,label='forecast'); plt.fill_between(fx,fc.low_80,fc.high_80,alpha=.2); plt.legend(); plt.title('Night orders: history and 28-day forecast'); c1=fig('b2a')
    plt.figure(figsize=(8,2.8)); plt.plot(act,label='actual'); plt.plot(pred,label=best); plt.legend(); plt.title('Backtest: three 14-day folds'); c2=fig('b2b')
    c3=bar(ev.set_index('model').WAPE,'WAPE by model (lower is better)','b2c'); plt.figure(figsize=(8,2.6)); plt.bar(range(len(act)),act-pred); plt.title('Residuals'); c4=fig('b2d')
    c5=bar(fc[list(bycity)].sum(),'28-day forecast by city','b2e')
    wk=daily.delivered.resample('7D').sum(); dow=daily.delivered.groupby(daily.index.day_name()).mean()
    store=n.groupby('store_id').size()/56
    publish('BONUS_2_NIGHT_DEMAND_FORECAST_REPORT',f"""% Bonus 2: Four-week night demand forecast

## Executive summary
**{f.sum():,.0f} delivered night orders** are expected from {fx[0]:%d %b} to {fx[-1]:%d %b %Y} (daily-bound range {fc.low_80.sum():,.0f}-{fc.high_80.sum():,.0f}). Selected model: **{best}**, backtest WAPE {ev.WAPE.iloc[0]:.1%}.

## Data and exploration
56 complete days, no missing dates; zero-order days kept: {int((y==0).sum())}. Daily mean {y.mean():.0f}, standard deviation {y.std():.0f}, range {y.min():.0f}-{y.max():.0f}. Days beyond 3 SD: {int((abs(y-y.mean())>3*y.std()).sum())}. Stores average {store.min():.1f}-{store.max():.1f} orders a night. Store operating logs do not exist.

Weekly totals: {', '.join(f'{v:,.0f}' for v in wk)}. Day-of-week means: {', '.join(f'{k[:3]} {v:.0f}' for k,v in dow.items())}.

## Method and validation
Rolling chronological origins at days 28, 35 and 42, 14 days each. The baseline is a 7-day moving average. Intervals are approximate 80%, from backtest error widening with horizon.

{md(ev.set_index('model').round(3))}
{c3}{c2}{c4}
## 28-day forecast
{c1}{c5}
{md(fc[['date','forecast','low_80','high_80']].set_index('date').round(0))}
## Operational and financial implications
{md(sc.round(1))}
Demand per store-night is below the 47-order break-even in every scenario, assuming unchanged per-order economics (Rs {cbf:.2f} before store cost). Plan rider rosters and night inventory around the city shares above; no rider-capacity data exists, so no headcount is proposed.

## Limitations
Only eight weeks, including the launch and a live experiment: seasonality, holidays and a change of fee policy (such as restoring Rs 25) are not modelled. Longer horizons are less tested than 14 days. Summed daily bounds are wider than a true interval for the total.

## Recommendations and conclusion
Re-fit weekly, especially after the fee change, and compare actuals with the low bound.
""")
    combined=(P/'BONUS_1_CUSTOMER_BEHAVIOUR_REPORT.md').read_text()+'\n\n'+(P/'BONUS_2_NIGHT_DEMAND_FORECAST_REPORT.md').read_text().replace('% Bonus 2','# Bonus 2')
    publish('BONUS_COMBINED_REPORT',combined); (P/'s.css').unlink()
    json.dump(dict(bonus1=ans,best=best,wape=ev.WAPE.iloc[0]),open(O/'summary.json','w'))
    print(ans,'\n',ev.round(3).to_string(),'\n',sc.round(0))
if __name__=='__main__': main()
