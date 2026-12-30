{{ config(materialized='incremental', unique_key='table_id') }}
{# 題名は、地域のほかの分類の項目名を並べたもの。分類が地域だけの表では、表の題名にする #}

with titles as (
    select
        series_id,
        string_agg(name, ', ' order by position) filter (where position > 1) as title,
        any_value(code) filter (where position = 1) as area_code
    from {{ ref('series_dimensions') }}
    group by series_id
)

select
    s.table_id,
    s.series_id,
    coalesce(titles.title, t.title) as title,
    s.area_name,
    titles.area_code,
    s.dguid,
    s.unit,
    s.unit_multiplier,
    s.decimal_places,
    s.is_terminated,
    t.source_url
from {{ ref('stg_series') }} s
join titles using (series_id)
join {{ ref('stg_tables') }} t using (table_id)
order by s.table_id, s.series_id
