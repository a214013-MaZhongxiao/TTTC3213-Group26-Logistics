\pset pager off
select state, run_id, date_trunc('second',coalesce(end_date,now())-start_date) as duration
from dag_run where dag_id='delivery_performance' order by id desc limit 3;
select task_id, state, round(duration::numeric,1) as seconds
from task_instance where dag_id='delivery_performance'
and run_id=(select run_id from dag_run where dag_id='delivery_performance' order by id desc limit 1)
order by start_date nulls last;
