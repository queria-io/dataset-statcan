# Canadian address and road extracts

These opt-in models share one download with the geocoder. Existing WDS builds leave them disabled. Use a fresh staging folder for each release. With dataset-shared checked out at shared and DuckDB 2.0.1 (spatial), dbt-core 1.12.8 and dbt-duckdb 1.12.0 available, run

```sh
export STATCAN_GEO="$PWD/data/geo"
python pipelines/geo.py "$STATCAN_GEO"
dbt build --profiles-dir ci --vars '{"geo":true}' --select oda nrn geo_quality
python ci/check_geo.py
```

The pipeline retains source ZIPs, partitioned Parquet and checksums. Rerunning verifies each finished partition. For a refresh, compare ZIP hashes in a new directory with pipelines/geo.sha256. Review catalogue terms, coordinate systems, provider notices and schemas before accepting a changed digest. Do not retry access refusals. The current edition is pinned, so a replacement at the same URL requires the original archive for exact reproduction.

ODA is distributed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada) as documented on the [product page](https://www.statcan.gc.ca/en/lode/databases/oda). Keep the original Data_Sources.csv with redistributions and retain provider-specific attribution. Use archive_sha256 and id to trace an address and edition and fid inside the corresponding NRN archive to trace a road. The source files are [NRN English layers](https://open.canada.ca/data/en/dataset/3d282116-e556-400c-9306-ca1a3cada77f). Both tables contain information licensed under the Open Government Licence – Canada. The existing Statistics Canada Open Licence applies to WDS data. Review table-level notices and FDL packaging before enabling publication.
