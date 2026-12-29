{% set measures = {
    1: 'population', 4: 'private_dwellings', 5: 'households',
    9: 'population_under_15', 13: 'population_15_64', 24: 'population_65_over',
    27: 'population_75_79', 28: 'population_80_84', 29: 'population_85_over',
    243: 'median_household_income_cad', 1415: 'owner_households', 1416: 'renter_households'
} %}
with amounts as (
    select
        year, dguid, area_code, area_level, area_name, quality_flag,
        {% for id, name in measures.items() %}
        max(amount) filter (characteristic_id = {{ id }}) as {{ name }},
        {% endfor %}
        json_object(
            {% for id, name in measures.items() %}
            '{{ name }}', max(symbol) filter (characteristic_id = {{ id }}){{ ',' if not loop.last }}
            {% endfor %}
        )::varchar as value_symbols
    from {{ ref('stg_census_profile') }}
    group by year, dguid, area_code, area_level, area_name, quality_flag
    having if(count(*) = {{ measures | length }} and count(distinct characteristic_id) = {{ measures | length }},
              true, error('Missing or duplicated characteristics for ' || dguid))
),
geography as (
    select * from {{ ref('stg_census_geography') }}
),
parents as (
    select * exclude (subdivision_dguid, tract_dguid) from geography
    union all
    select
        subdivision_dguid, census_subdivision_code, census_subdivision_name, null,
        province_name_en, province_name_fr, bool_or(is_incompletely_enumerated)
    from geography
    group by all
    union all
    select
        tract_dguid, null, null, census_tract_code,
        string_agg(distinct province_name_en, ' / ' order by province_name_en),
        string_agg(distinct province_name_fr, ' / ' order by province_name_fr),
        bool_or(is_incompletely_enumerated)
    from geography
    where census_tract_code is not null
    group by tract_dguid, census_tract_code
)
select
    a.*,
    p.province_name_en, p.province_name_fr,
    p.census_subdivision_code, p.census_subdivision_name, p.census_tract_code,
    p.is_incompletely_enumerated,
    b.land_area_km2, b.boundary_type, b.geometry
from amounts as a
left join parents as p using (dguid)
left join {{ ref('stg_census_boundaries') }} as b using (dguid)
order by year, area_level, area_code
