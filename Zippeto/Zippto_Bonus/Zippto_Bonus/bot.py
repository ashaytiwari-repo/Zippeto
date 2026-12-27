"""Ask the Data: the LLM picks an approved metric and explains; Python computes. No SQL or code from the model is ever run."""
import os, json, re, pandas as pd, core
o=core.load(); u=core.customers(o); p=o[o.date>=core.L]; n=p[p.night]; d=p[~p.night]; O=core.O; CITIES=sorted(o.city.unique())
fc=pd.read_csv(O/'forecast_28_days.csv'); sc=pd.read_csv(O/'scenarios.csv',index_col=0); FIX=16*56*2300
T,C=u[u.experiment_group=='free_delivery'],u[u.experiment_group=='control']
def by(c,df): return df[df.city==c] if c else df
def night_after(c): x=by(c,n); return x.cbf.sum()-(515200 if c else FIX)
S='M1 cleaned fact_orders'; F='outputs/forecast_28_days.csv'; CU='outputs/customer_metrics.csv'; W='28 Sep-22 Nov 2026'
# key: (keywords, function(city), unit, definition, source, window, city filter allowed)
M={
'delivered_orders':('delivered orders|how many orders',lambda c:len(by(c,o)),'orders','Delivered orders',S,'3 Aug-22 Nov 2026',1),
'gmv':('gmv',lambda c:by(c,o).gmv.sum(),'Rs','Delivered GMV before refunds',S,'3 Aug-22 Nov 2026',1),
'aov':('aov|average order value',lambda c:by(c,o).gmv.mean(),'Rs','GMV / delivered orders',S,'3 Aug-22 Nov 2026',1),
'top_city_orders':('city highest demand|most orders',lambda c:o.city.value_counts().to_dict(),'orders','Delivered orders by city',S,'3 Aug-22 Nov 2026',0),
'night_orders':('night orders|how many night orders',lambda c:len(by(c,n)),'orders','00:00-03:59 IST delivered orders',S,W,1),
'night_share':('night share|share of night',lambda c:100*len(by(c,n))/len(by(c,p)),'%','Night / all delivered since launch',S,W,1),
'top_city_night':('city highest night demand',lambda c:n.city.value_counts().to_dict(),'orders','Night orders by city',S,W,0),
'day_vs_night':('day compare night|day versus night',lambda c:{'Day AOV':by(c,d).gmv.mean(),'Night AOV':by(c,n).gmv.mean(),'Day contribution/order':by(c,d).cbf.mean(),'Night before store cost':by(c,n).cbf.mean()},'Rs','Per-order comparison',S,W,1),
'night_users_day':('night users order more|during the day',lambda c:by(c,u.assign()).groupby('user_type').day_orders.mean().to_dict(),'day orders/customer','Association, not causal',CU,W,1),
'top_segment_day_gmv':('segment daytime gmv|segment highest',lambda c:by(c,u).groupby('segment').day_gmv.mean().to_dict(),'Rs/customer','Mean day GMV by segment',CU,W,1),
'repeat_rate':('repeat',lambda c:100*(lambda s:(s>1).mean())(by(c,p).groupby('customer_id').size()),'%','Customers with 2+ delivered orders / ordering customers',S,W,1),
'treatment_vs_control':('treatment control|perform against',lambda c:{'Free night orders/customer':by(c,T).night_orders.mean(),'Rs25 night orders/customer':by(c,C).night_orders.mean()},'orders','All assigned customers (ITT)',CU,W,1),
'frequency_lift':('lift|increase night order frequency|free night delivery increase',lambda c:100*(by(c,T).night_orders.mean()/by(c,C).night_orders.mean()-1),'%','Relative lift per assigned customer; lift faded to about zero by week 8 (M4)',CU,W,1),
'contribution_per_assigned':('per assigned customer',lambda c:{g:by(c,n[n.customer_id.isin(x.index)]).cbf.sum()/len(by(c,x)) for g,x in [('Free',T),('Rs25',C)]},'Rs','Night contribution before store cost / assigned customers',S,W,1),
'night_before_fixed':('before fixed',lambda c:by(c,n).cbf.sum(),'Rs','22% x (GMV-discount) + fee - rider - 7',S,W,1),
'night_after_fixed':('after fixed',night_after,'Rs','Less Rs 2,300 per night store per night',S,W,1),
'best_city_financial':('performs best financially|best city',lambda c:{k:night_after(k) for k in CITIES},'Rs','Night contribution after store cost',S,W,0),
'break_even':('break even|breakeven',lambda c:2300/by(c,n).cbf.mean(),'orders per store-night','2,300 / night contribution per order',S,W,1),
'fixed_cut_20':('decreases by 20|fixed cost',lambda c:n.cbf.sum()-.8*FIX,'Rs','Scenario: store cost -20%, orders unchanged',S,W,0),
'forecast_total':('forecast|next 28',lambda c:fc[c or 'forecast'].sum(),'night orders','28-day model forecast',F,f'{fc.date.iloc[0]} to {fc.date.iloc[-1]}',1),
'forecast_top_city':('city highest predicted demand|predicted demand',lambda c:fc[CITIES].sum().to_dict(),'night orders','28-day forecast by city',F,'next 28 days',0),
'forecast_low':('low demand|low scenario',lambda c:sc.orders['Low'],'night orders','Sum of daily lower 80% bounds',F,'next 28 days',0)}

def client():
    k=os.environ.get('GROQ_API_KEY')
    if not k: return None
    from openai import OpenAI
    return OpenAI(api_key=k,base_url='https://api.groq.com/openai/v1',timeout=20,max_retries=1)
def llm(instr,text): return client().responses.create(model='openai/gpt-oss-20b',instructions=instr,input=text).output_text

def keyword(q):
    s=re.sub(r'[^a-z0-9 ]',' ',q.lower()); words=set(s.split())
    score={k:max((len(x.split()) for x in v[0].split('|') if set(x.split())<=words),default=0) for k,v in M.items()}
    k=max(score,key=score.get); return k if score[k] else None

def ask(q):
    q=q[:300]; mode='fallback'; key=None; note=''
    city=next((c for c in CITIES if c.lower() in q.lower()),None)
    if client():
        try:
            j=llm('Return only JSON {"metric":<key or null>}. Keys: '+json.dumps({k:v[3] for k,v in M.items()}),q)
            key=json.loads(re.search(r'\{.*\}',j,re.S).group())['metric']; mode='groq'
        except Exception as e: note=f'Groq unavailable ({type(e).__name__}); used fallback.'
    if key not in M: key=keyword(q)
    if not key: return dict(metric=None,answer='I can only answer from approved metrics. Try orders, GMV, night demand, experiment, contribution or forecast.',mode=mode,note=note)
    _,fn,unit,defn,src,win,ok=M[key]; city=city if ok else None; v=fn(city)
    v={k:float(x) for k,x in v.items()} if isinstance(v,dict) else float(v)
    fmt=lambda x:f'{x:,.0f}' if abs(x)>=1000 else f'{x:,.2f}'
    text='; '.join(f'{k}: {fmt(x)}' for k,x in v.items()) if isinstance(v,dict) else fmt(v)
    r=dict(metric=key,value=v,answer=f'{text} {unit}',date_range=win,filters=city or 'All cities',definition=defn,source=src,mode=mode,note=note,insight=defn+'.')
    if mode=='groq':
        try:
            s=llm('Explain in two sentences for a manager. Use only numbers given. Claim no causes.',json.dumps(r))
            nums=lambda t:set(re.findall(r'\d+(?:\.\d+)?',t.replace(',','')))
            if nums(s)<=nums(json.dumps(r).replace(',','')): r['insight']=s
        except Exception as e: r['note']=f'Explanation unavailable ({type(e).__name__}).'
    return r
