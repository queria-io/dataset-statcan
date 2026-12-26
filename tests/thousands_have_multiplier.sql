-- 単位の名前に千や百万が入っている系列は、unit_multiplier も同じ大きさになっている
select table_id, series_id, unit, unit_multiplier
from {{ ref('series') }}
where (unit ilike '%thousand%' and unit_multiplier != 1000)
    or (unit ilike '%million%' and unit_multiplier != 1000000)
