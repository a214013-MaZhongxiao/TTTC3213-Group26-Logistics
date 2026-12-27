select order_key, seller_key
from {{ source('silver','order_sellers') }}
