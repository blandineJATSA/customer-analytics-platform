select
    cast(customer_id as int64) as customer_id,
    cast(acquisition_channel as string) as acquisition_channel
from {{ source('raw', 'customer_acquisition') }}