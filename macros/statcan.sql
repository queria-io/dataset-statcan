{# 新版に注記が 0 件でも旧版の注記を消すため、全モデルで同じ ID 一覧を使う。 #}
{% macro batch_ids() -%}
select table_id from read_json('data/tables.ndjson', format='newline_delimited', columns={'table_id':'VARCHAR'})
{%- endmacro %}

{% macro get_incremental_statcan_sql(arg_dict) %}
delete from {{ arg_dict['target_relation'] }} where table_id in ({{ batch_ids() }});
insert into {{ arg_dict['target_relation'] }} by name select * from {{ arg_dict['temp_relation'] }};
{% endmacro %}
