-- 2021 Census Profile (98-401-X2021006/007) and boundary files
with expected(area_level, areas) as (
    values ('Dissemination area', 57936), ('Census subdivision', 5161), ('Census tract', 6247)
),
actual as (
    select area_level, count(*) as rows_found, count(distinct area_code) as codes,
           count(geometry) as shapes, count(province_name_en) as provinces,
           countif(st_isempty(geometry) or not st_isvalid(geometry)) as invalid_shapes,
           countif(is_incompletely_enumerated and population is not null) as unexpected_counts
    from {{ ref('census_profile_by_area') }}
    where year = 2021
    group by area_level
)
select *
from expected full join actual using (area_level)
where areas is distinct from rows_found or codes != areas or shapes != areas or provinces != areas
   or invalid_shapes > 0 or unexpected_counts > 0
