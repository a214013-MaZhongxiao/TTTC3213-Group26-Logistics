select order_key
from {{ ref('fact_delivery') }}
where (delay_days is null) <> (delivery_group in ('not_delivered','missing_delivery_date'))
   or (delay_days is not null and (delivered_date is null or seller_count < 1
      or delay_days <> greatest(0, delivered_date - estimated_date)
      or (delay_days > 0) <> (delivery_group = 'late')))
   or order_score not between 1 and 5
