{{ config(materialized='incremental', unique_key='table_id') }}
{# 系列の分類。member_ids の n 番目が、n 番目の分類の項目 ID #}

with positions as (
    select table_id, series_id, unnest(member_ids) as member_id, unnest(dimensions) as dimension,
        generate_subscripts(member_ids, 1)::integer as position
    from {{ ref('stg_series') }}
)

select
    p.table_id,
    p.series_id,
    p.dimension,
    p.position,
    m.member_id,
    m.parent_member_id,
    m.code,
    m.name
from positions p
join {{ ref('stg_members') }} m using (table_id, position, member_id)
order by p.table_id, p.dimension, m.name, p.series_id
