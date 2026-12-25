{# 「Occasional Daily」は四半期の最初の日の人口、「Occasional」は毎年の学歴の表に付いている #}

select
    table_id,
    title,
    subject,
    case frequency
        when 'Monthly' then 'monthly'
        when 'Quarterly' then 'quarterly'
        when 'Occasional Daily' then 'quarterly'
        when 'Annual' then 'annual'
        when 'Occasional' then 'annual'
    end as frequency,
    start_date::date as start_date,
    end_date::date as end_date,
    released_at::timestamptz at time zone 'UTC' as released_at,
    source_url
from {{ ref('raw_tables') }}
