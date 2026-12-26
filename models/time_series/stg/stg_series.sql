{#
  単位が Persons in thousands でも、SCALAR_ID が 0（倍率なし）で届く統計表がある（14100462）。
  同じ千人単位の値なので、倍率は 1000 にそろえる
#}

select
    table_id,
    VECTOR as series_id,
    string_split(COORDINATE, '.') as member_ids,
    dimensions,
    GEO as area_name,
    DGUID as dguid,
    UOM as unit,
    case when UOM = 'Persons in thousands' then 1000 else (10 ** SCALAR_ID::integer)::bigint end as unit_multiplier,
    DECIMALS::integer as decimal_places,
    TERMINATED is not null as is_terminated
from {{ ref('raw_series') }}
