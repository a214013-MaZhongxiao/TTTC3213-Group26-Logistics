-- Keep the original text and its vector in restricted Silver.
select review_key, order_key, review_score, topic
from {{ source('silver','tagged_reviews') }}
