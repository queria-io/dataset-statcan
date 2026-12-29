-- どの表にも周期と値がある
select t.table_id
from (select * from {{ ref('tables') }} where table_id in ({{ batch_ids() }})) t
where t.frequency is null or t.table_id not in (select table_id from (select * from {{ ref('observations') }} where table_id in ({{ batch_ids() }})))
