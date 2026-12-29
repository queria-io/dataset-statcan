-- 単位の名前に千や百万が入っている系列は、unit_multiplier も同じ大きさになっている
select table_id, series_id, unit, unit_multiplier
from (select * from {{ ref('series') }} where table_id in ({{ batch_ids() }}))
-- per one thousand people は分母。値そのものの倍率を表さない
where not regexp_matches(lower(unit), 'per (one |a )?(thousand|million)')
  and ((unit ilike '%thousand%' and unit_multiplier != 1000)
    or (unit ilike '%million%' and unit_multiplier != 1000000))
