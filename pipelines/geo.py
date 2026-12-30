"""Stage pinned ODA and NRN extracts, one region at a time."""
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import time
import urllib.request
import zipfile

import duckdb


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def url(name):
    if name.startswith("ODA"):
        return "https://www150.statcan.gc.ca/n1/en/pub/46-26-0001/2021001/" + name
    return f"https://geo.statcan.gc.ca/nrn_rrn/{name[:2]}/nrn_rrn_{name[:2]}_GPKG.zip"


def build(root):
    root.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect(config={"threads": 3, "memory_limit": "4GB",
                               "extension_directory": os.getenv("EXT_DIR", str(root / "ext"))})
    db.execute("install spatial from 'https://extensions.duckdb.org';load spatial")
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        sha, name = line.split()
        oda = name.startswith("ODA")
        region = name[4:6] if oda else name[:2].upper()
        folder = root / ("oda" if oda else "nrn")
        folder.mkdir(exist_ok=True)
        out = folder / (region + ".parquet")
        receipt = out.with_suffix(".ok")
        key = sha + " " + digest(Path(__file__))
        if out.exists() and receipt.exists() and receipt.read_text() == key + " " + digest(out):
            continue
        if shutil.disk_usage(root).free < 12_000_000_000:
            raise RuntimeError("Insufficient space for staging and reserve")
        archive = root / name
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            src = Path(tmp) / ("source.csv" if oda else "source.gpkg")
            if not archive.exists():
                time.sleep(1.1)
                with urllib.request.urlopen(url(name), timeout=300) as response, src.open("wb") as f:
                    shutil.copyfileobj(response, f)
                if digest(src) != sha:
                    raise ValueError(f"Review new release of {name}")
                src.replace(archive)
            if digest(archive) != sha:
                raise ValueError(name)
            with zipfile.ZipFile(archive) as z:
                member, = [n for n in z.namelist() if n.endswith(("_v1.csv" if oda else "_en.gpkg"))]
                with z.open(member) as stream, src.open("wb") as f:
                    shutil.copyfileobj(stream, f)
                if oda:
                    (folder / "Data_Sources.csv").write_bytes(z.read("Data_Sources.csv"))
            if oda:
                sql = f"""select '{region}' region, '{sha}' archive_sha256,
                  latitude::double latitude, longitude::double longitude,
                  id,source_id,group_id,street_no,street,str_name,str_type,str_dir,unit,
                  city,postal_code,csduid,csdname,pruid,provider
                  from read_csv('{src}',header=true,all_varchar=true, delim=',',quote='"',escape='"')"""
            else:
                with sqlite3.connect(src) as conn:
                    (layer, srid), = conn.execute("select table_name,srs_id from gpkg_contents where table_name like '%_ROADSEG'")
                    pk, = [r[1] for r in conn.execute(f"pragma table_info({layer})") if r[5]]
                    if not pk.isidentifier():
                        raise ValueError(pk)
                if srid != 4617:
                    raise ValueError(srid)
                sql = f"""select '{region}' region,'{sha}' archive_sha256,'{layer}' edition,
                  "{pk}" as fid,nid,provider,acqtech,accuracy,credate,revdate,
                  l_stname_c,l_placenam,l_hnumf,l_hnuml,l_adddirfg,
                  r_stname_c,r_placenam,r_hnumf,r_hnuml,r_adddirfg,
                  st_aswkb(geom) as wkb
                  from st_read('{src}',layer='{layer}')"""
            staged = Path(tmp) / "rows.parquet"
            count = db.execute(f"copy ({sql}) to '{staged}' (format parquet,compression zstd)").fetchone()[0]
            if not count:
                raise ValueError(name)
            staged.replace(out)
            receipt.write_text(key + " " + digest(out))
            print(name, count, flush=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
