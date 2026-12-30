"""Extract the December 2026 National Address Register one province at a time."""
import hashlib
import re
from pathlib import Path
import shutil
import sys
import tempfile
import urllib.request
import zipfile

import duckdb

URL = "https://www150.statcan.gc.ca/n1/pub/46-26-0002/2022001/202612.zip"
REGIONS = dict(zip("10 11 12 13 24 35 46 47 48 59 60 61 62".split(),
                   "NL PE NS NB QC ON MB SK AB BC YT NT NU".split(), strict=True))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(root):
    output = root / "nar"
    output.mkdir(parents=True, exist_ok=True)
    expected = Path(__file__).with_suffix(".sha256").read_text().split()[0]
    archive = root / "202612.zip"
    if not archive.exists():
        if shutil.disk_usage(root).free < 12_000_000_000:
            raise RuntimeError("Insufficient space for archive and staging")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            part = Path(tmp) / "nar.zip"
            with urllib.request.urlopen(URL, timeout=180) as r, part.open("wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if digest(part) != expected:
                raise ValueError("Review changed NAR archive")
            part.replace(archive)
    if digest(archive) != expected:
        raise ValueError("Unexpected NAR digest")
    key = expected + " " + digest(Path(__file__))
    db = duckdb.connect(config={"threads": 3, "memory_limit": "3GB"})
    with zipfile.ZipFile(archive) as z:
        parts = {code: sorted(
            [m for m in z.infolist() if re.fullmatch(
                rf"Addresses/Address_{code}(_part_[0-9]+)?[.]csv", m.filename)]
        , key=lambda m: m.filename) for code in REGIONS}
        for code, region in sorted(REGIONS.items(), key=lambda p: sum(m.file_size for m in parts[p[0]])):
            if not parts[code]:
                raise ValueError("Missing " + region)
            dest = output / (region + ".parquet")
            ok = dest.with_suffix(".ok")
            if dest.exists() and ok.exists() and ok.read_text() == key + " " + digest(dest):
                continue

            if shutil.disk_usage(root).free < 6_000_000_000 + 2 * sum(m.file_size for m in parts[code]):
                raise RuntimeError("Insufficient space for " + region)
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                for i, member in enumerate(parts[code]):
                    with z.open(member) as src, (Path(tmp) / f"{i}.csv").open("wb") as f:
                        shutil.copyfileobj(src, f, 1 << 20)
                stage = Path(tmp) / "rows.parquet"
                db.execute(f"""create or replace view raw as select * from read_csv('{tmp}/*.csv', header=true, all_varchar=true, delim=',', quote='"', escape='"')""")
                sql = f"""select '{region}' as region, '{expected}' as archive_sha256,
                    loc_guid as loc_guid, addr_guid as addr_guid, apt_no_label as apt_no_label,
                    civic_no as civic_no, civic_no_suffix as civic_no_suffix,
                    official_street_name as official_street_name, official_street_type as official_street_type,
                    official_street_dir as official_street_dir, prov_code as prov_code, csd_code as csd_code,
                    csd_eng_name as csd_eng_name, csd_fre_name as csd_fre_name,
                    mail_mun_name as mail_mun_name, mail_postal_code as mail_postal_code,
                    bg_latitude::double as bg_latitude, bg_longitude::double as bg_longitude,
                    bf_reppoint_latitude::double as bf_reppoint_latitude,
                    bf_reppoint_longitude::double as bf_reppoint_longitude, bu_use as bu_use
                    from raw"""
                db.execute(f"copy ({sql}) to '{stage}' (format parquet, compression zstd)")
                n, bad, points = db.execute("""select count(*), count_if(
                    prov_code is distinct from ? or addr_guid is null or loc_guid is null
                    or (bg_latitude is null) <> (bg_longitude is null)
                    or bg_latitude not between 40 and 85 or bg_longitude not between -142 and -50),
                    count(bg_latitude) from read_parquet(?)""", [code, str(stage)]).fetchone()
                print(region, n, bad, points, flush=True)
                if not n or bad:
                    raise ValueError(region)
                stage.replace(dest)
                ok.write_text(key + " " + digest(dest))


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
