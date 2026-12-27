import json, pandas as pd, streamlit as st, plotly.express as px, bot, core
st.set_page_config('ZIPPTO AI',layout='wide')
st.markdown('<style>[data-testid=stMetric]{background:#17213a;border:1px solid #26324f;border-radius:12px;padding:12px}h1,h2{letter-spacing:-.02em}</style>',unsafe_allow_html=True)
O,P=core.O,core.P; S=json.load(open(O/'summary.json'))
page=st.sidebar.radio('ZIPPTO AI',['Executive Overview','Customer Behaviour','Night Demand Forecast','Ask the Data','Methodology and Data Sources'])
st.sidebar.caption('Your business data. One conversation away.\n\nData: 3 Aug-22 Nov 2026')
st.sidebar.write('Groq: key set (untested until a question is asked)' if bot.client() else 'Groq: no key, fallback mode')
fc=pd.read_csv(O/'forecast_28_days.csv'); st.title(page)
def report(name):
    st.download_button('Download report (PDF)',(P/f'{name}.pdf').read_bytes(),f'{name}.pdf')
def forecast_chart():
    a=pd.read_csv(O/'daily_night_demand.csv').rename(columns={'delivered':'actual'}); x=pd.concat([a[['date','actual']],fc[['date','forecast','low_80','high_80']]])
    st.plotly_chart(px.line(x,x='date',y=['actual','forecast','low_80','high_80'],template='plotly_dark'))
if page=='Executive Overview':
    for c,(l,k) in zip(st.columns(4),[('Delivered orders','delivered_orders'),('Night share %','night_share'),('Night after store cost (Rs)','night_after_fixed'),('Next 28 days, night orders','forecast_total')]):
        c.metric(l,f"{bot.M[k][1](None):,.0f}" if k!='night_share' else f"{bot.M[k][1](None):.1f}")
    st.info(S['bonus1']); forecast_chart(); report('BONUS_COMBINED_REPORT')
elif page=='Customer Behaviour':
    st.info(S['bonus1']); t=pd.read_csv(O/'b1_segment.csv'); m=st.selectbox('Metric',t.columns[1:])
    st.plotly_chart(px.bar(t,x='segment',y=m,template='plotly_dark')); st.dataframe(pd.read_csv(O/'b1_tests.csv')); report('BONUS_1_CUSTOMER_BEHAVIOUR_REPORT')
elif page=='Night Demand Forecast':
    st.caption(f"Model: {S['best']} | backtest WAPE {S['wape']:.1%}"); forecast_chart(); st.dataframe(pd.read_csv(O/'model_evaluation.csv')); st.dataframe(pd.read_csv(O/'scenarios.csv')); st.dataframe(fc); report('BONUS_2_NIGHT_DEMAND_FORECAST_REPORT')
elif page=='Ask the Data':
    h=st.session_state.setdefault('history',[])
    pick=None
    for c,s in zip(st.columns(4),['How many night orders were placed?','Do night users order more during the day?','What is night contribution after fixed costs?','What is the forecast for the next 28 days?']):
        if c.button(s): pick=s
    q=st.chat_input('Ask about orders, customers, experiment, finance or forecast') or pick
    if q:
        with st.spinner('Calculating...'):
            try: h.append((q,bot.ask(q)))
            except Exception: st.error('That question could not be processed.')
    for i,(q,r) in enumerate(h):
        st.chat_message('user').write(q)
        with st.chat_message('assistant'):
            st.subheader(r['answer'])
            if r['metric']:
                st.write(r['insight']); st.caption(f"{r['date_range']} | {r['filters']} | {r['definition']} | {r['source']} | {r['mode']}")
                if isinstance(r['value'],dict): st.plotly_chart(px.bar(x=list(r['value']),y=list(r['value'].values()),template='plotly_dark'),key=f'c{i}')
            if r['note']: st.warning(r['note'])
else:
    st.markdown((core.R/'README.md').read_text())
