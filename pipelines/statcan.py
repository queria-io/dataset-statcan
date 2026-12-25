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
import zipfile
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
from pathlib import Path

import duckdb

from shared.fetch import download, fetch, write_atomic

logger = logging.getLogger("pipelines")

ROOT = "https://www150.statcan.gc.ca"
USER_AGENT = "dataset-statcan"

# 収録する表。増やすときは ID を足す
TABLES = """
17100005 17100009 17100014 17100057 17100121 17100148 17100152 17100155
13100394 13100418 13100837
14100064 14100287 14100432 14100462
18100004 18100205 18100245 46100092
36100104 36100222 36100434 36100711
11100134 11100135 11100190 11100239
12100011 16100048 20100056 24100050 25100015
35100026 35100177 37100130
""".split()


def sections(text: str) -> dict[str, list[dict]]:
    """空行で区切られた表を、最初の列の名前ごとに返す。行末の余分な「,」は捨てる。"""
    rows = csv.reader(io.StringIO(text))
    blocks = [list(block) for filled, block in groupby(rows, key=any) if filled]
    return {block[0][0]: [dict(zip(block[0], row)) for row in block[1:]] for block in blocks}


def metadata(archive: Path, table_id: str) -> dict[str, list[dict]]:
    with zipfile.ZipFile(archive) as z:
        return sections(z.read(f"{table_id}_MetaData.csv").decode("utf-8-sig"))


def table_row(table_id: str, meta: dict[str, list[dict]], released: dict[str, str]) -> dict:
    cube, subject = meta["Cube Title"][0], meta["Subject Code"][0]
    return {
        "table_id": table_id,
        "title": cube["Cube Title"],
        "subject": subject["Subject Name"],
        "frequency": cube["Frequency"],
        "start_date": cube["Start Reference Period"],
        "end_date": cube["End Reference Period"],
        "released_at": released[table_id],
        "source_url": cube["URL"],
    }


def member_rows(table_id: str, meta: dict[str, list[dict]]) -> list[dict]:
    """分類の項目。項目の表の見出しも Dimension ID で始まるので、後ろの表が残っている。"""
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
        shutil.copyfileobj(source, target, 1 << 20)
    try:
        with duckdb.connect() as con:
            con.execute(f"""
                create view csv as select * from read_csv('{path}', header=true, all_varchar=true,
                    delim=',', quote='"', escape='"', strict_mode=true)
            """)
            names = [row[0] for row in con.execute("describe csv").fetchall()]
            # GEO と DGUID、UOM の間にあるのが分類の列
            dimensions = names[names.index("DGUID") + 1 : names.index("UOM")]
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


def fetch_table(table_id: str, out: Path) -> dict[str, list[dict]]:
    archive = out / "downloads" / f"{table_id}.zip"
    size = download(f"{ROOT}/n1/tbl/csv/{table_id}-eng.zip", archive, user_agent=USER_AGENT)
    write_values(archive, table_id, out)
    logger.info("%s: %d bytes", table_id, size)
    return metadata(archive, table_id)


def release_times() -> dict[str, str]:
    cubes = json.loads(fetch(f"{ROOT}/t1/wds/rest/getAllCubesListLite", user_agent=USER_AGENT))
    return {str(cube["productId"]): cube["releaseTime"] for cube in cubes}


def write_rows(path: Path, rows: list[dict]) -> None:
    write_atomic(path, "\n".join(json.dumps(row, ensure_ascii=False) for row in rows))


def fetch_all(out: Path) -> None:
    for name in ("downloads", "observations", "series"):
        (out / name).mkdir(parents=True, exist_ok=True)
    released = release_times()
    with ThreadPoolExecutor(max_workers=3) as pool:
        metas = dict(zip(TABLES, pool.map(lambda table_id: fetch_table(table_id, out), TABLES)))
    write_rows(out / "tables.ndjson", [table_row(t, m, released) for t, m in metas.items()])
    write_rows(out / "members.ndjson", [row for t, m in metas.items() for row in member_rows(t, m)])
    write_rows(out / "notes.ndjson", [row for t, m in metas.items() for row in note_rows(t, m)])
