-- 全国の失業率（季節調整済み）が、失業者数 ÷ 労働力人口から計算した値と、丸めの範囲で合う
with labour as (
    select o.period_start, s.title, o.value
    from {{ ref('observations') }} o
    join {{ ref('series') }} s using (table_id, series_id)
    where s.table_id = '14100287' and s.area_name = 'Canada'
        and s.title like '%, Total - Gender, 15 years and over, Estimate, Seasonally adjusted'
)

select r.period_start, r.value, 100 * u.value / l.value as expected
from labour r
left join labour u on u.period_start = r.period_start and u.title like 'Unemployment, %'
left join labour l on l.period_start = r.period_start and l.title like 'Labour force, %'
where r.title like 'Unemployment rate, %'
    and coalesce(abs(r.value - 100 * u.value / l.value) > 0.055, true)
