-- 98-10-0002-01. CT does not cover all of Canada.
with areas as (
    select area_level, census_subdivision_code, population, households, private_dwellings
    from {{ ref('census_profile_by_area') }}
    where year = 2021
),
totals as (
    select census_subdivision_code, sum(population) as population,
           sum(households) as households, sum(private_dwellings) as private_dwellings
    from areas
    where area_level = 'Dissemination area'
    group by grouping sets ((census_subdivision_code), ())
),
published as (
    select census_subdivision_code, population, households, private_dwellings
    from areas
    where area_level = 'Census subdivision'
    union all select null, 36991981, 14978941, 16284235
)
select t.*, p.*
from totals t full join published p
    on t.census_subdivision_code is not distinct from p.census_subdivision_code
where t.population is distinct from p.population
   or t.households is distinct from p.households
   or t.private_dwellings is distinct from p.private_dwellings
