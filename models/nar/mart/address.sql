{{ config(enabled=var('nar', false)) }}
select *
from read_parquet('{{ env_var("STATCAN_GEO", "data/geo") }}/nar/*.parquet')
