-- Raw load. created_at stays text so UTC ('...Z') rows can be detected.
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('orders.csv.gz', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'stores.csv';
CREATE OR REPLACE TABLE exp AS SELECT * FROM 'experiment_assignment.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'cost_rider_by_hour.csv';

-- 1. UTC -> IST (+5:30)
CREATE OR REPLACE TABLE s1 AS SELECT *,
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
  + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
FROM raw;
-- 2. Deduplicate on order_id (refunds have their own id: <order_id>-R). Keep the app copy.
CREATE OR REPLACE TABLE s2 AS SELECT * FROM s1
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system, created_at) = 1;
-- 3. Remove test orders
CREATE OR REPLACE TABLE s3 AS SELECT * FROM s2 WHERE NOT is_test;

-- 4. Delivered orders. City comes from the store master (fixes every spelling).
--    Refunds are attached to their parent, so they inherit its day/night and date.
CREATE OR REPLACE TABLE orders AS
WITH ref AS (SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund FROM s3 WHERE status='REFUNDED' GROUP BY 1)
SELECT o.order_id, o.customer_id, o.store_id, st.city, o.ts, hour(o.ts) AS hr,
  CASE WHEN hour(o.ts) < 4 THEN 'night' ELSE 'day' END AS period,
  o.ts >= TIMESTAMP '2026-09-28' AS since_launch,
  date_diff('day', DATE '2026-08-03', CAST(o.ts AS DATE)) // 7 + 1 AS week,
  o.gmv, o.discount, o.delivery_fee, coalesce(r.refund,0) AS refund,
  o.delivered_minutes <= o.promised_minutes AS on_time,
  e.experiment_group AS grp,
  0.22*(o.gmv-o.discount) + o.delivery_fee AS net_rev,
  rc.rider_cost_per_order AS rider, 7.0 AS packaging
FROM s3 o JOIN stores st USING (store_id)
JOIN rider_cost rc ON rc.hour = hour(o.ts)
LEFT JOIN ref r USING (order_id)
LEFT JOIN exp e USING (customer_id)
WHERE o.status='DELIVERED';

-- 5. Night store cost: every night-enabled store x every night since launch (56), empty nights included,
--    spread over that city's night orders (so city and overall totals are both exact).
CREATE OR REPLACE TABLE store_cost AS
SELECT city, count(*)*56*2300.0 AS cost FROM stores WHERE night_enabled GROUP BY city;
ALTER TABLE orders ADD COLUMN store_cost DOUBLE DEFAULT 0;
UPDATE orders SET store_cost = c.cost / n.cnt
FROM store_cost c, (SELECT city, count(*) cnt FROM orders WHERE period='night' AND since_launch GROUP BY city) n
WHERE orders.city=c.city AND orders.city=n.city AND period='night' AND since_launch;
ALTER TABLE orders ADD COLUMN cm DOUBLE;
UPDATE orders SET cm = net_rev - rider - packaging - store_cost;
