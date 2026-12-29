"""実データで新規取得、変更なし、1 表だけの改定を検証する。公開処理は呼ばない。"""

from pathlib import Path

import duckdb

from main import build
from pipelines import statcan

ids = Path("ci/tables.txt").read_text().split()
catalog = statcan.catalog()
sample = {pid: catalog[pid] for pid in ids}
assert {c["archived"] for c in sample.values()} == {"1", "2"}
build(sample)
before = statcan.versions()
assert set(before) == set(ids)
assert statcan.pending(sample, before) == []
with duckdb.connect("target/statcan.duckdb") as con:
    count = con.execute("select count(*) from time_series.observations").fetchone()
    con.execute("update time_series.tables set released_at='1900-01-01' where table_id='10100073'")
    con.execute("insert into time_series.notes values ('10100073', -1, 'obsolete')")
assert statcan.pending(sample, statcan.versions()) == ["10100073"]
build(sample)
assert statcan.versions() == before
with duckdb.connect("target/statcan.duckdb") as con:
    assert con.execute("select count(*) from time_series.observations").fetchone() == count
    assert not con.execute("select * from time_series.notes where note_id=-1").fetchall()
