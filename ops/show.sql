\set ON_ERROR_STOP on
\pset pager off
select current_user, current_database();
select tablename from pg_tables where schemaname='gold' order by 1;
select left(order_key,10) as parcel, estimated_date as due, delivered_date as arrived,
       delay_days, destination_key, order_score
from gold.fact_delivery
where delay_days>0
order by delay_days desc,order_key limit 4;
select state, count(*) as eligible, count(*) filter(where delay_days>0) as late,
       round(100*avg((delay_days>0)::int),2) as late_pct
from gold.fact_delivery join gold.dim_destination using(destination_key)
where delay_days is not null group by 1 order by 2 desc limit 5;
select delivery_group, count(*) as orders, count(order_score) as rated,
       round(avg(order_score)::numeric,2) as mean_score
from gold.fact_delivery where delay_days is not null group by 1 order by 1;
select topic, count(*) as texts,
       count(*) filter(where delay_days>0) as late_texts,
       count(*) filter(where delay_days=0) as on_time_texts
from gold.fact_review join gold.fact_delivery using(order_key)
group by 1 order by 2 desc;
select count(*) filter(where manual=predicted) as matches,count(*) as checked,
       array_agg(sample_no order by sample_no) filter(where manual<>predicted) as different
from gold.label_check;
