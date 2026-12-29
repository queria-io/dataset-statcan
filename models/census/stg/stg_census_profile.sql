select
    CENSUS_YEAR::integer as year,
    DGUID as dguid,
    ALT_GEO_CODE as area_code,
    GEO_LEVEL as area_level,
    GEO_NAME as area_name,
    DATA_QUALITY_FLAG as quality_flag,
    CHARACTERISTIC_ID::integer as characteristic_id,
    C1_COUNT_TOTAL::integer as amount,
    SYMBOL as symbol
from {{ ref('raw_census_profile') }}
