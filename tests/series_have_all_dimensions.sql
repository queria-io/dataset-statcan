-- どの系列にも、表の分類がすべてそろっている
select s.series_id
from {{ ref('stg_series') }} s
left join (select series_id, count(*) as n from {{ ref('series_dimensions') }} group by all) d using (series_id)
where n is distinct from len(s.dimensions) or len(s.member_ids) != len(s.dimensions)
