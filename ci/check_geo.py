"""Check published column spellings against both FDL descriptions."""
from pathlib import Path

import duckdb
import yaml


def check():
    with duckdb.connect("target/statcan.duckdb", read_only=True, config={"memory_limit":"1GB"}) as con:
        for table in ("oda.addresses", "nrn.roadseg"):
            schema, name = table.split(".")
            path = Path("models") / schema / "mart" / (name + ".fdl.yml")
            doc = yaml.safe_load(path.read_text())
            columns = con.sql(f"select * from {table} limit 0").columns
            if table != doc["table"] or columns != [col["name"] for col in doc["columns"]]:
                raise ValueError(f"FDL columns do not match {table}")
            print(table, len(columns))


if __name__ == "__main__":
    check()
