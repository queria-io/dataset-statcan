with areas as (
    select
        feature ->> '$.properties.DGUID' as dguid,
        case when ends_with(filename, 'digital.geojson') then 'digital' else 'cartographic' end as boundary_type,
        (feature ->> '$.properties.LANDAREA')::decimal(16, 4) as land_area_km2,
        st_geomfromgeojson(feature -> '$.geometry') as shape
    from {{ ref('raw_census_boundaries') }}
)
select
    dguid,
    boundary_type,
    land_area_km2,
    case when st_isvalid(shape) then shape else st_collectionextract(st_makevalid(shape), 3) end as geometry
from areas
