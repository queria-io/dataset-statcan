"""カナダ統計局（Statistics Canada）の統計表の CSV を取得する。

https://www150.statcan.gc.ca/n1/tbl/csv/<表 ID>-eng.zip に、表 1 つにつき 2 つの CSV が入っている。

- <表 ID>.csv: 値。分類の列の数と名前は表ごとに違う
- <表 ID>_MetaData.csv: 表の題名、分類の項目、注記。空行で区切られた小さな表が並ぶ

分類は COORDINATE（各分類の項目 ID を「.」でつないだもの）で決まるので、
系列（VECTOR）× 分類の縦長の表にそろえる。
"""

import csv
import io
import json
import logging
import shutil
import time
import zipfile
from datetime import datetime, timezone
from itertools import groupby, zip_longest
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from shared.fetch import download, fetch, write_atomic
from shared.ingest import working_catalog

logger = logging.getLogger("pipelines")

ROOT = "https://www150.statcan.gc.ca"
USER_AGENT = "dataset-statcan"


def sections(text: str) -> dict[str, list[dict]]:
    """空行で区切られた表を、最初の列の名前ごとに返す。行末の余分な「,」は捨てる。"""
    csv.field_size_limit(16 << 20)
    rows = csv.reader(io.StringIO(text))
    blocks = [list(block) for filled, block in groupby(rows, key=any) if filled]
    for header, row, *_ in (b for b in blocks if b[0][0] == "Cube Title"):
        status = header.index("Archive Status")
        for i in range(status, len(row)):
            if row[i].startswith(("CURRENT", "ARCHIVED")):
                row[status:i] = []
                break
    return {block[0][0]: [dict(zip(block[0], row)) for row in block[1:]] for block in blocks
            if block[0][0] != "Dimension ID" or "Member Name" in block[0]}


def metadata(archive: Path, table_id: str) -> dict[str, list[dict]]:
    with zipfile.ZipFile(archive) as z:
        return sections(z.read(f"{table_id}_MetaData.csv").decode("utf-8-sig"))


def table_row(table_id: str, meta: dict[str, list[dict]], cube: dict) -> dict:
    # 古い ZIP は Cube Notes 内のカンマが未引用で、後続の列がずれる。
    # 公表期間は全表一覧から取得し、周期は Archive Status の直後を読む。
    record = meta["Cube Title"][0]
    if record["Product Id"] != table_id:
        raise ValueError(f"wrong table in ZIP: {table_id}")
    return {
        "table_id": table_id,
        "title": cube["cubeTitleEn"],
        "subject": meta["Subject Code"][0]["Subject Name"],
        "frequency": record["Frequency"],
        "start_date": cube["cubeStartDate"][:10],
        "end_date": cube["cubeEndDate"][:10],
        "released_at": cube["releaseTime"],
        "source_url": record["URL"],
    }


def member_rows(table_id: str, meta: dict[str, list[dict]]) -> list[dict]:
    """分類の項目。Member Name があるブロックだけを読む。"""
    return [
        {
            "table_id": table_id,
            "position": row["Dimension ID"],
            "member_id": row["Member ID"],
            "parent_member_id": row["Parent Member ID"],
            "code": row["Classification Code"],
            "name": row["Member Name"],
        }
        for row in meta["Dimension ID"]
    ]


def note_rows(table_id: str, meta: dict[str, list[dict]]) -> list[dict]:
    return [{"table_id": table_id, "note_id": row["Note ID"], "note": row["Note"]} for row in meta.get("Note ID", [])]


def write_values(archive: Path, table_id: str, out: Path) -> None:
    """値の CSV を、系列の一覧と値の Parquet に分ける。"""
    path = archive.with_suffix(".csv")
    with zipfile.ZipFile(archive) as z, z.open(f"{table_id}.csv") as source, path.open("wb") as target:
        # 一部の旧表はヘッダーだけ LF で、本文は CRLF。
        header = source.readline()
        first = source.readline()
        target.write(header.rstrip(b"\r\n") + (b"\r\n" if first.endswith(b"\r\n") else b"\n"))
        target.write(first)
        shutil.copyfileobj(source, target, 1 << 20)
    try:
        with duckdb.connect(config={"threads": 2, "memory_limit": "2GB"}) as con:
            con.execute("set preserve_insertion_order=false")
            con.execute(f"""
                create view csv as select * from read_csv('{path}', header=true, all_varchar=true,
                    delim=',', quote='"', escape='"', strict_mode=true)
            """)
            names = [row[0] for row in con.execute("describe csv").fetchall()]
            # GEO と DGUID、UOM の間にあるのが分類の列
            dimensions = names[names.index("DGUID") + 1 : names.index("UOM")]
            if not con.execute("select 1 from csv limit 1").fetchone():
                raise ValueError(f"empty CSV: {table_id}")
            con.execute(f"""
                copy (select '{table_id}' as table_id, REF_DATE, VECTOR, VALUE, STATUS, SYMBOL from csv)
                to '{out}/observations/{table_id}.parquet' (compression zstd)
            """)
            con.execute(f"""
                copy (
                    select distinct '{table_id}' as table_id, VECTOR, COORDINATE, GEO, DGUID, UOM, SCALAR_FACTOR,
                        SCALAR_ID, DECIMALS, TERMINATED, ? as dimensions
                    from csv
                ) to '{out}/series/{table_id}.parquet'
            """, [["Geography", *dimensions]])
    finally:
        path.unlink()


def catalog() -> dict[str, dict]:
    cubes = json.loads(fetch(f"{ROOT}/t1/wds/rest/getAllCubesListLite", user_agent=USER_AGENT, retries=0))
    result = {str(c["productId"]): c for c in cubes}
    if not result or len(result) != len(cubes):
        raise ValueError("empty WDS inventory or duplicate product ID")
    for pid, cube in result.items():
        if not (pid.isascii() and pid.isdigit() and len(pid) == 8 and cube["releaseTime"]):
            raise ValueError(f"invalid WDS entry: {pid}")
    return result


def versions() -> dict[str, datetime]:
    # Apply は前の版のカタログ、ローカルは ci/profiles.yml と同じ DuckDB を読む。
    with working_catalog("statcan") as con:
        tables = {r[0] for r in con.execute("""
            select table_name from information_schema.tables
            where table_catalog='statcan' and table_schema='time_series'
        """).fetchall()}
        if not tables:
            return {}
        if not {"tables", "series", "series_dimensions", "notes", "observations"} <= tables:
            raise RuntimeError("incomplete time_series catalog")
        return dict(con.execute("select table_id, released_at from statcan.time_series.tables").fetchall())


def pending(cubes: dict[str, dict], previous: dict[str, datetime]) -> list[str]:
    # 新しい表と既存の更新の両方を毎回進める。目録から消えた表は自動削除しない。
    # 初回も公表値のテストで参照する消費者物価指数を含める。
    new = sorted(cubes.keys() - previous.keys(), key=lambda p: (p != "18100004", p))
    changed = []
    for pid in sorted(cubes.keys() & previous.keys(), key=previous.get):
        release = datetime.fromisoformat(cubes[pid]["releaseTime"]).astimezone(timezone.utc).replace(tzinfo=None)
        if release > previous[pid]:
            changed.append(pid)

    return [p for pair in zip_longest(changed, new) for p in pair if p]


def fetch_table(table_id: str, out: Path) -> dict[str, list[dict]]:
    with TemporaryDirectory(dir=out) as tmp:
        archive = Path(tmp) / f"{table_id}.zip"
        size = download(f"{ROOT}/n1/tbl/csv/{table_id}-eng.zip", archive, user_agent=USER_AGENT,
                        retries=0, timeout=180)
        meta = metadata(archive, table_id)
        write_values(archive, table_id, out)
        logger.info("%s: %d bytes", table_id, size)
        return meta


def fetch_batch(out: Path, cubes: dict[str, dict], ids: list[str]) -> list[str]:
    # 前回の入力を混ぜない。中断時はカタログの公表日時が進まないため再取得できる。
    for name in ("observations", "series"):
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        for path in folder.glob("????????.parquet"):
            path.unlink()
    tables = []
    size = 0
    with (out / "members.ndjson").open("w") as members, (out / "notes.ndjson").open("w") as notes:
        for pid in ids:
            time.sleep(2)
            meta = fetch_table(pid, out)
            tables.append(table_row(pid, meta, cubes[pid]))
            for row in member_rows(pid, meta):
                print(json.dumps(row), file=members)
            for row in note_rows(pid, meta):
                print(json.dumps(row), file=notes)
            # 巨大な表が連続しても一度のビルドを小さく保つ。
            size += (out / "observations" / f"{pid}.parquet").stat().st_size
            if size >= 512 << 20:
                break
    write_atomic(out / "tables.ndjson", "\n".join(json.dumps(row) for row in tables))
    return [r["table_id"] for r in tables]
