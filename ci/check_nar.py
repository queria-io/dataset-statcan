"""Validate register table and declared column names after the opt-in dbt build."""
from pathlib import Path

import duckdb
import yaml

doc = yaml.safe_load(Path("models/nar/mart/address.fdl.yml").read_text())
with duckdb.connect("target/statcan.duckdb", read_only=True, config={"memory_limit":"1GB"}) as db:
    if doc["table"] != "nar.address" or db.sql("from nar.address limit 0").columns != [
        col["name"] for col in doc["columns"]
    ]:
        raise ValueError("NAR column mismatch")
    rows = db.sql("select region, count(*), count(bg_latitude) from nar.address group by region order by region").fetchall()
    if len(rows) != 13:
        raise ValueError("Expected thirteen regions")
    print(len(doc["columns"]), sum(row[1] for row in rows), sum(row[2] for row in rows))
