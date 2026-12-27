select sample_no, manual, predicted, topic
from {{ source('silver','validation') }}
