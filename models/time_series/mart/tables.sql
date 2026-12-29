-- depends_on: {{ ref("series") }}
-- depends_on: {{ ref("observations") }}
-- depends_on: {{ ref("notes") }}
select * from {{ ref('stg_tables') }} order by table_id
