select
    DADGUID_ADIDUGD as dguid,
    CSDDGUID_SDRIDUGD as subdivision_dguid,
    CTDGUID_SRIDUGD as tract_dguid,
    CSDUID_SDRIDU as census_subdivision_code,
    CSDNAME_SDRNOM as census_subdivision_name,
    case when length(CTUID_SRIDU) = 10 then CTUID_SRIDU end as census_tract_code,
    PRENAME_PRANOM as province_name_en,
    PRFNAME_PRFNOM as province_name_fr,
    DBIR2021_IDRI2021::boolean as is_incompletely_enumerated
from {{ ref('raw_census_geography') }}
