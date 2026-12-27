with bounds as (
    select min(purchase_date) as first_day,
           max(greatest(estimated_date, delivered_date)) as last_day
    from {{ source('silver', 'orders') }}
)
select day::date as date_key, extract(year from day)::int as calendar_year,
       extract(month from day)::int as calendar_month,
       extract(isodow from day)::int as weekday
from bounds, lateral generate_series(first_day::timestamp, last_day::timestamp, interval '1 day') as day
