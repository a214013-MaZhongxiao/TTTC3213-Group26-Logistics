"""Replace the four Silver tables together after a clean export."""
import json
from pathlib import Path
import psycopg2

OUT = Path("data/with_weather")
TABLES = {
    'orders': """order_key text primary key, status text not null, purchase_date date not null,
        estimated_date date not null, delivered_date date, state text not null, pilot_city text,
        delivery_group text not null, delay_days integer check (delay_days>=0),
        seller_count integer not null, order_score numeric check(order_score between 1 and 5)""",
    'order_sellers': """order_key text references silver.orders, seller_key text, seller_state text,
        primary key(order_key,seller_key)""",
    'review_text': """review_key text primary key, order_key text references silver.orders,
        review_score integer check(review_score between 1 and 5), review_text text not null""",
    'weather': """state text, pilot_city text, estimated_date date,
        precipitation_mm numeric not null check(precipitation_mm>=0), max_temp_c numeric not null,
        primary key(state,pilot_city,estimated_date)""",
}

def main():
    summary = json.loads((OUT/'summary.json').read_text())
    with psycopg2.connect('') as db, db.cursor() as c:
        for name, columns in TABLES.items():
            c.execute(f'create table if not exists silver.{name} ({columns})')
        c.execute('truncate silver.orders, silver.order_sellers, silver.review_text, silver.weather')
        for name in TABLES:
            with (OUT/f'{name}.csv').open(encoding='utf-8', newline='') as f:
                c.copy_expert(f'copy silver.{name} from stdin with (format csv,header true)', f)
            c.execute(f'select count(*) from silver.{name}')
            print(name, c.fetchone()[0])
        c.execute('''select count(*), count(delay_days), count(w.estimated_date)
            filter(where o.delay_days is not null) from silver.orders o
            left join silver.weather w using(state,pilot_city,estimated_date)''')
        if c.fetchone() != (summary['unique_orders'],summary['eligible'],summary['weather_pilot_eligible']):
            raise ValueError('Order grain or weather coverage changed. Rolling back.')
        c.execute('''create table if not exists silver.embeddings(
            content_id text primary key, embedding vector(384) not null)''')
        c.execute('''create table if not exists silver.tagged_reviews(
            review_key text primary key, order_key text not null, review_score integer not null,
            review_text text not null, embedding vector(384) not null, topic text not null)''')

if __name__ == '__main__':
    main()
