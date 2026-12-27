-- Q1 Delivered orders after cleaning
SELECT count(*) AS delivered_orders FROM orders;
-- Q2 Net GMV by city since launch
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3 Night share of orders since launch
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4 AOV (GMV)
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY period ORDER BY period;
-- Q5 On-time %
SELECT period, round(100*avg(on_time::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period ORDER BY period;
-- Q6 Contribution margin per order
SELECT period, round(avg(cm),2) AS cm_per_order, round(avg(cm-refund*0.22),2) AS cm_if_refunded_margin_also_removed FROM orders WHERE since_launch GROUP BY period ORDER BY period;
-- Q7 Night margin per order by city (most negative first)
SELECT city, round(avg(cm),2) AS night_cm_per_order FROM orders WHERE since_launch AND period='night' GROUP BY city ORDER BY 2;
-- Q8 Night repeat rate
SELECT round(100.0*avg((n>=2)::INT),2) AS repeat_pct, count(*) AS night_customers FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);
-- Q9 Refund rate
SELECT period, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY period ORDER BY period;
-- Q10 Duplicate rows removed
SELECT (SELECT count(*) FROM s1)-(SELECT count(*) FROM s2) AS duplicate_rows;
-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12 Night orders per assigned user
WITH u AS (SELECT e.customer_id, e.experiment_group g, count(o.order_id) n FROM exp e
  LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.since_launch AND o.period='night' GROUP BY 1,2),
a AS (SELECT g, avg(n) m, count(*) users FROM u GROUP BY g)
SELECT f.m AS free_delivery, c.m AS control, round(100*(f.m/c.m-1),2) AS lift_pct, f.users AS free_users, c.users AS control_users
FROM a f, a c WHERE f.g='free_delivery' AND c.g='control';
