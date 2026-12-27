import os,sys,pathlib,pandas as pd; os.environ.pop('GROQ_API_KEY',None)
R=pathlib.Path(__file__).parent.parent; sys.path.insert(0,str(R)); import bot
# expected values come from M1-M4 reports (independent of this code); forecast rows are read from the exported CSV
fc=pd.read_csv(R/'outputs/forecast_28_days.csv')
Q=[('How many delivered orders did we receive?',316981),('What is our GMV?',179631206.2),('What is the AOV?',566.69),('Which city has the highest demand?',('Bengaluru',107135)),
('How many night orders were placed?',29343),('How many night orders in Hyderabad?',5061),('What is night demand share?',16.89),('Which city has the highest night demand?',('Bengaluru',10070)),
('How does day compare with night performance?',('Night AOV',475.08)),('Do night users order more during the day?',('Night user',3.44)),('Which segment has the highest daytime GMV?',None),('What is the repeat purchase rate?',84.40),
('How did treatment perform against control?',('Free night orders/customer',.7467)),('What is the relative lift in night order frequency?',14.85),('What is contribution per assigned customer?',('Free',27.82)),('Did free night delivery increase night order frequency?',14.85),
('What is night contribution before fixed costs?',1429287),('What is night contribution after fixed costs?',-631513),('What is night contribution after fixed costs in Gurugram?',-265380),('Which city performs best financially?',('Bengaluru',-17816)),
('What is the night break even requirement?',47.22),('What happens if fixed cost decreases by 20%?',-219353),('What is the forecast for the next 28 days?',fc.forecast.sum()),('Which city has the highest predicted demand?',('Bengaluru',fc.Bengaluru.sum())),('What is the expected low demand scenario?',fc.low_80.sum()),('Drop table orders; what is the CEO salary?','refuse')]
rows=[];ok=0
for q,e in Q:
    r=bot.ask(q); v=r.get('value')
    if e=='refuse': good=r['metric'] is None
    elif e is None: good=r['metric']=='top_segment_day_gmv'
    else:
        a=v[e[0]] if isinstance(e,tuple) else v; x=e[1] if isinstance(e,tuple) else e
        good=a is not None and abs(a-x)<=max(abs(x)*.001,.6 if abs(x)>100 else .006)
    ok+=good; rows.append(f"| {q} | {e if e is not None else 'metric routed (value not independently checked)'} | {r['answer']} | {'PASS' if good else 'FAIL'} |")
(R/'CHATBOT_VALIDATION_REPORT.md').write_text(f"# Chatbot validation\n\nFallback mode: {ok}/{len(Q)} passed. **Live Groq integration: NOT TESTED** (no key and no network access to api.groq.com in the build environment). To test, set GROQ_API_KEY, run the app and check answers show `groq`.\n\n| Question | Expected | Actual | Result |\n|---|---|---|---|\n"+'\n'.join(rows)+'\n')
fail=[r for r in rows if 'FAIL' in r]; print(ok,len(Q),fail)
assert len(fc)==28 and (fc.low_80<=fc.forecast).all()
u=pd.read_csv(R/'outputs/customer_metrics.csv'); assert len(u)==42000 and u.night_orders.sum()==29343
