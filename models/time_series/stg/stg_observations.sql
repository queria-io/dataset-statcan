{# 時期の書き方は 2026（年）、2026-07（月と四半期）、2026-07-01（日）、2025/2026（7 月から翌年 6 月まで）など #}

select
    table_id,
    VECTOR as series_id,
    case
        when REF_DATE like '____/____' and try_cast(REF_DATE[6:9] as integer) > REF_DATE[1:4]::integer + 1
            then make_date(REF_DATE[1:4]::integer, 1, 1)
        when REF_DATE like '____/____' then make_date(REF_DATE[1:4]::integer, 7, 1)
        when length(REF_DATE) = 4 then make_date(REF_DATE::integer, 1, 1)
        when length(REF_DATE) = 7 then (REF_DATE || '-01')::date
        else REF_DATE::date
    end as period_start,
    REF_DATE as reference_period,
    VALUE::double as value,
    STATUS as status_code,
    case SYMBOL when 'p' then 'preliminary' when 'r' then 'revised' end as revision_status
from {{ ref('raw_observations') }}
