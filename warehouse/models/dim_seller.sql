select distinct seller_key, seller_state
from {{ source('silver','order_sellers') }}
