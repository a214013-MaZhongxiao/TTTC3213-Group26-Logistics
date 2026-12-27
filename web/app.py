"""Reporting account only. No raw text, vectors or customer IDs go to the browser."""
from contextlib import closing
from datetime import datetime, timezone

import psycopg2
from flask import Flask, render_template, make_response, request

app = Flask(__name__)

QUERIES = {
    'states': """
        select state, delivery_group, count(*), count(order_score),
               coalesce(sum(order_score),0), coalesce(sum(delay_days),0)
        from gold.fact_delivery join gold.dim_destination using(destination_key)
        group by 1,2 order by 1,2""",
    'topics': """
        select state, topic, delivery_group, count(*)
        from gold.fact_review join gold.fact_delivery using(order_key)
        join gold.dim_destination using(destination_key)
        group by 1,2,3 order by 1,2,3""",
    'weather': """
        select state, pilot_city, precipitation_mm >= 1 as wet, count(*),
               count(*) filter(where delay_days>0), round(avg(max_temp_c)::numeric,1)::float
        from gold.fact_delivery join gold.dim_destination using(destination_key)
        where precipitation_mm is not null and delay_days is not null
        group by 1,2,3 order by 1,2,3""",
    'orders': """
        with ranked as (
          select state, left(order_key,10) as parcel, estimated_date::text, delivered_date::text,
                 delay_days, order_score, row_number() over
                 (partition by state order by delay_days desc,order_key) as position
          from gold.fact_delivery join gold.dim_destination using(destination_key)
          where delay_days>0)
        select state,parcel,estimated_date,delivered_date,delay_days,order_score
        from ranked where position<=8 order by delay_days desc,parcel""",
    'sellers': """
        with numbers as (
          select state, seller_key, seller_state, count(*) as deliveries,
                 count(*) filter(where delay_days>0) as late
          from gold.fact_delivery join gold.dim_destination using(destination_key)
          join gold.bridge_order_seller using(order_key)
          join gold.dim_seller using(seller_key)
          where seller_count=1 and delay_days is not null
          group by grouping sets ((state,seller_key,seller_state),(seller_key,seller_state))
          having count(*)>=50)
        select coalesce(state,'ALL'),left(seller_key,10),seller_state,deliveries,late
        from numbers order by late::float/deliveries desc,deliveries desc,seller_key""",
    'labels': """
        select sample_no, manual, predicted, topic from gold.label_check order by sample_no"""
}


def snapshot():
    with closing(psycopg2.connect('', connect_timeout=5)) as db:
        db.set_session(readonly=True, isolation_level='REPEATABLE READ')
        results = {}
        with db.cursor() as cur:
            for key, query in QUERIES.items():
                cur.execute(query)
                results[key] = cur.fetchall()
    return results


@app.get('/')
@app.get('/backup')
def dashboard():
    try:
        results = snapshot()
    except psycopg2.Error as exc:
        app.logger.warning('Dashboard unavailable: %s', type(exc).__name__)
        return ('<meta http-equiv="refresh" content="15"><title>Group 26</title>'
                '<h2>Waiting for Gold tables</h2><p>Check the delivery_performance DAG and the reporting role. '
                'This page will try again in 15 seconds.</p>'), 503
    save = request.path=='/backup'
    response = make_response(render_template('index.html', rows=results, offline=save,
        stamp=datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')))
    response.headers['Cache-Control']='no-store'
    if save:
        response.headers['Content-Disposition']='attachment; filename=Group26_Delivery.html'
    return response
