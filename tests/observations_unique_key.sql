-- 1 行が 1 系列の 1 時期
select series_id, period_start from (select * from {{ ref('observations') }} where table_id in ({{ batch_ids() }})) group by all having count(*) > 1
