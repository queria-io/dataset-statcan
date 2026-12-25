select
    table_id,
    VECTOR as series_id,
    string_split(COORDINATE, '.') as member_ids,
    dimensions,
    GEO as area_name,
    DGUID as dguid,
    UOM as unit,
    (10 ** SCALAR_ID::integer)::bigint as unit_multiplier,
    DECIMALS::integer as decimal_places,
    TERMINATED is not null as is_terminated
from {{ ref('raw_series') }}
