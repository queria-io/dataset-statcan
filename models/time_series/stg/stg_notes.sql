select table_id, note_id::integer as note_id, note from {{ ref('raw_notes') }}
