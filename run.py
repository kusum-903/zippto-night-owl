import duckdb, re
con = duckdb.connect()
con.execute(open('01_clean.sql').read())
out = ['# Answer table\n']
for block in re.split(r'(?m)^(?=-- Q)', open('02_questions.sql').read()):
    if not block.strip(): continue
    title, sql = block.split('\n', 1)
    res = con.execute(sql).df().to_string(index=False)
    out.append(f"## {title[3:]}\n\n**Answer**\n```\n{res}\n```\n**Query**\n```sql\n{sql.strip()}\n```\n")
open('answers.md','w').write('\n'.join(out))
for t in ['raw','s2','s3','orders']:
    print(t, con.execute(f'select count(*) from {t}').fetchone()[0])
con.execute("COPY (SELECT order_id,customer_id,city,ts,hr,period,week,gmv,refund,on_time,grp,cm FROM orders) TO 'clean_orders.parquet' (COMPRESSION zstd)")
