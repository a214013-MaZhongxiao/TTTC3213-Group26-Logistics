select distinct state || '/' || coalesce(pilot_city,'-') as destination_key,
       state, pilot_city
from {{ source('silver','orders') }}
