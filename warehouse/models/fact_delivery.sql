-- One row per order. Unknown delivery outcomes retain a null delay.
select o.order_key, o.purchase_date, o.estimated_date, o.delivered_date,
       o.state || '/' || coalesce(o.pilot_city,'-') as destination_key,
       o.delivery_group, o.delay_days, o.seller_count,
       o.order_score::double precision as order_score,
       w.precipitation_mm::double precision as precipitation_mm,
       w.max_temp_c::double precision as max_temp_c
from {{ source('silver','orders') }} o
left join {{ source('silver','weather') }} w using (state,pilot_city,estimated_date)
