{# コードは [35] のように角括弧で囲まれている #}

select
    table_id,
    position::integer as position,
    member_id,
    nullif(parent_member_id, '') as parent_member_id,
    nullif(trim(code, '[]'), '') as code,
    name
from {{ ref('raw_members') }}
