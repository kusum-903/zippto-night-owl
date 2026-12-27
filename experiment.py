import duckdb, numpy as np, pandas as pd
from scipy import stats
con = duckdb.connect(); con.execute(open('01_clean.sql').read())
o = con.execute('select * from orders').df()
e = con.execute('select * from exp').df()
cust = pd.read_csv('customers.csv'); cust = cust.merge(e, on='customer_id')
A, B = 'free_delivery', 'control'

def per_user(d, col=None):
    s = d.groupby('customer_id').size() if col is None else d.groupby('customer_id')[col].sum()
    return cust[['customer_id','experiment_group']].assign(v=cust.customer_id.map(s).fillna(0))

def compare(name, df):
    a = df[df.experiment_group==A].v.dropna(); b = df[df.experiment_group==B].v.dropna()
    diff = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    return dict(metric=name, free=a.mean(), control=b.mean(), diff=diff, ci_low=diff-1.96*se, ci_high=diff+1.96*se,
                lift_pct=100*diff/b.mean(), p=stats.ttest_ind(a,b,equal_var=False).pvalue)

post = o[o.since_launch]; night = post[post.period=='night']; pre = o[~o.since_launch]; day = post[post.period=='day']
print('users', len(e), 'unique', e.customer_id.nunique(), e.experiment_group.value_counts().to_dict(), e.assigned_at.unique())
print('SRM p', stats.chisquare(e.experiment_group.value_counts()).pvalue)
print('city balance p', stats.chi2_contingency(pd.crosstab(cust.city,cust.experiment_group))[1])
rows = [compare('PRE orders/user', per_user(pre)), compare('PRE gmv/user', per_user(pre,'gmv'))]
conv = per_user(night); conv['v'] = (conv.v>0).astype(float)
rows += [compare('night conversion', conv), compare('night orders/user', per_user(night))]
# AOV and margin per order: average per ordering user (user is the randomisation unit)
for c,n in [('gmv','night AOV (per buyer)'),('cm','night CM/order (per buyer)')]:
    m = night.groupby('customer_id')[c].mean()
    rows.append(compare(n, cust.assign(v=cust.customer_id.map(m))))
rows += [compare('night CM/user', per_user(night,'cm')), compare('day orders/user', per_user(day)),
         compare('all orders/user', per_user(post)), compare('all CM/user (net of refunds)', per_user(post.assign(x=post.cm),'x'))]
res = pd.DataFrame(rows); res.to_csv('experiment_results.csv', index=False)
print(res.round(4).to_string(index=False))
# Novelty: weekly lift in night orders per user
w = pd.DataFrame([dict(week=k, **{x:y for x,y in compare('w', per_user(g)).items() if x!='metric'}) for k,g in night.groupby('week')])
w.to_csv('experiment_weekly.csv', index=False); print(w.round(4).to_string(index=False))
sl = stats.linregress(w.week, w.lift_pct); print('lift slope/week', sl.slope, 'p', sl.pvalue)
print('night fee by group'); print(night.groupby(['grp','delivery_fee']).size())
# Margin and extras
print(post.groupby('period')[['net_rev','rider','packaging','store_cost','cm','discount','delivery_fee','gmv']].mean().round(2))
print(night.groupby(['city','grp']).cm.mean().round(2))
h = post.groupby([pd.cut(post.hr,[-1,3,7,11,15,19,23],labels=['00-04','04-08','08-12','12-16','16-20','20-24']),'city']).cm.mean().unstack().round(2); print(h); h.to_csv('cm_hourband_city.csv')
wk = night.groupby('week').agg(n=('cm','size'), cm=('cm','mean')); print(wk)
print('breakeven orders per store-night', 2300/(night.net_rev-night.rider-night.packaging).mean(), len(night)/896)
# 4-week night demand forecast: linear trend x day-of-week factor
d = night.groupby(night.ts.dt.date).size(); d.index = pd.to_datetime(d.index)
def fit(train, idx):
    x = np.arange(len(train)); b,a = np.polyfit(x, train.values, 1); trend = a+b*x
    f = (train/trend).groupby(train.index.dayofweek).mean()
    xf = (idx - train.index[0]).days
    return pd.Series((a+b*xf.values)*f.reindex(idx.dayofweek).values, index=idx)
bt = fit(d[:-14], d[-14:].index); mape = (abs(bt-d[-14:])/d[-14:]).mean()*100
fc = fit(d, pd.date_range('2026-11-23', periods=28)); print('MAPE', mape, fc.resample('7D').sum())
pd.concat([d.rename('actual'), fc.rename('forecast')], axis=1).to_csv('forecast.csv', index_label='date')

# Bonus: do night users also order more by day? (correlation, not cause)
nu = set(night.customer_id); base = cust.assign(night=cust.customer_id.isin(nu))
for n,d_ in [('pre day orders',pre[pre.period=='day']),('post day orders',day)]:
    print(n, base.assign(v=per_user(d_).v.values).groupby('night').v.mean().round(3).to_dict())
