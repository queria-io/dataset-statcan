-- 四半期の人口で、州と準州の合計が全国に一致する
with population as (
    select o.period_start, s.area_name, o.value
    from {{ ref('observations') }} o
    join {{ ref('series') }} s using (table_id, series_id)
    where o.table_id = '17100009' and o.period_start >= date '1992-01-01' and not s.is_terminated
)

select
    period_start,
    sum(value) filter (where area_name = 'Canada') as canada,
    sum(value) filter (where area_name != 'Canada') as provinces
from population
group by period_start
having canada is distinct from provinces
