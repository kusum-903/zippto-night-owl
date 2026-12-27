import pandas as pd, streamlit as st, plotly.express as px
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    d = pd.read_parquet('clean_orders.parquet')
    d['band'] = pd.cut(d.hr, [-1,3,7,11,15,19,23], labels=['00-04','04-08','08-12','12-16','16-20','20-24']).astype(str)
    d['grp'] = d.grp.fillna('unassigned')
    return d
d = load()
st.title('Zippto Night Owl: do nights make money?')
for col, label in [('city','City'), ('band','Hour band (IST)'), ('week','Week (9 = launch)'), ('grp','Experiment group')]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()))
    if pick: d = d[d[col].isin(pick)]
if d.empty:
    st.warning('No orders match these filters.'); st.stop()

n = d.groupby('customer_id').size()
kpis = {'Orders': f'{len(d):,}', 'GMV': f'₹{d.gmv.sum()/1e7:.2f} Cr', 'AOV': f'₹{d.gmv.mean():.0f}',
        'Margin / order': f'₹{d.cm.mean():.1f}', 'Repeat rate': f'{(n>=2).mean():.1%}', 'On-time': f'{d.on_time.mean():.1%}'}
for c,(k,v) in zip(st.columns(6), kpis.items()): c.metric(k, v)

def summary(by):
    return d.groupby(by).agg(orders=('cm','size'), gmv=('gmv','sum'), aov=('gmv','mean'),
                             margin_per_order=('cm','mean'), on_time=('on_time','mean')).reset_index()
st.subheader('Drill down')
dim = st.selectbox('Break down by', ['band','city','week','grp','period'])
s = summary(dim)
metric = st.radio('Metric', ['margin_per_order','orders','gmv','aov','on_time'], horizontal=True)
st.plotly_chart(px.bar(s, x=dim, y=metric), width='stretch')
st.dataframe(s.round(2), width='stretch', hide_index=True)
val = st.selectbox(f'Open one {dim}', s[dim])
sub = d[d[dim]==val]
st.dataframe(sub.groupby(['city','hr']).agg(orders=('cm','size'), margin_per_order=('cm','mean')).round(2).reset_index(), width='stretch', hide_index=True)

st.subheader('Experiment: free minus control, per assigned user since launch')
st.caption('Fixed full-experiment results (sidebar filters do not apply).')
st.dataframe(pd.read_csv('experiment_results.csv').round(4), hide_index=True)
w = pd.read_csv('experiment_weekly.csv')
st.plotly_chart(px.line(w, x='week', y='lift_pct', markers=True, title='Night-order lift by week (%)'), width='stretch')
st.subheader('4-week night demand forecast')
st.line_chart(pd.read_csv('forecast.csv', index_col='date', parse_dates=True))
