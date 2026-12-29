-- どの系列にも、表の分類がすべてそろっている
select s.series_id
from {{ ref('stg_series') }} s
left join (select series_id, count(*) as n from (select * from {{ ref('series_dimensions') }} where table_id in ({{ batch_ids() }})) group by all) d using (series_id)
where n is distinct from len(s.dimensions) or len(s.member_ids) != len(s.dimensions)
