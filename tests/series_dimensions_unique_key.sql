-- 1 行が 1 系列の 1 つの分類
select series_id, dimension from (select * from {{ ref('series_dimensions') }} where table_id in ({{ batch_ids() }})) group by all having count(*) > 1
