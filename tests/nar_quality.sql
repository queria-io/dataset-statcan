{{ config(enabled=var('nar', false)) }}
select region from {{ ref('address') }}
where addr_guid is null or loc_guid is null or length(archive_sha256) <> 64
   or (bg_latitude is null) <> (bg_longitude is null)
   or bg_latitude not between 40 and 85 or bg_longitude not between -142 and -50
union all
select 'nar' from {{ ref('address') }} having count(distinct region) <> 13
