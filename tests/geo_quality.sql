{{ config(enabled=var('geo', false)) }}
select region from {{ ref('addresses') }}
where id is null or latitude is null or longitude is null
   or latitude not between 40 and 85 or longitude not between -142 and -50
union all
select region from {{ ref('roadseg') }} where fid is null or wkb is null
union all
select 'oda' from {{ ref('addresses') }} having count(distinct region) <> 10
union all
select 'nrn' from {{ ref('roadseg') }} having count(distinct region) <> 13
