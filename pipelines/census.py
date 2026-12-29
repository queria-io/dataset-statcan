"""Stream the comprehensive 2021 Census Profile and Geographic Attribute File."""

import csv
import hashlib
import io
import re
import shutil
import time
import urllib.request
import zipfile
from contextlib import ExitStack
from pathlib import Path

from pipelines import boundaries

ARCHIVE = "https://archive.org/download/canadas-2021-census-of-population"
GAF = ("https://data.source.coop/dataforcanada/d4c-datapkg-statistical/archive/"
       "statcan/geographic_attribute_file/2021_92-151_X.zip")
DIGESTS = {6: "c189b9e21b900c2bd7956cb04269a9c65e34b0f1", 7: "b7263fb6684ab908177f041ef880aad30f6e5188"}
# Counts only. Ignore the subsequent sex-specific counts and rates.
IDS = {"1", "4", "5", "9", "13", "24", "27", "28", "29", "243", "1415", "1416"}


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        time.sleep(1.2)
        return super().redirect_request(*args)


def download(url: str, path: Path, digest: str | None = None):
    tmp = path.with_suffix(".zip.part")
    if not path.exists():
        time.sleep(1.2)
        with urllib.request.build_opener(Redirect).open(url, timeout=300) as src, tmp.open("wb") as out:
            while chunk := src.read(1024 * 1024):
                if shutil.disk_usage(path.parent).free < 5_500_000_000:
                    raise OSError("Insufficient free disk space")
                out.write(chunk)
    source = path if path.exists() else tmp
    with source.open("rb") as f:
        if digest and hashlib.file_digest(f, "sha1").hexdigest() != digest:
            raise ValueError(f"Unexpected archive: {source}")
    if not zipfile.is_zipfile(source):
        raise ValueError(f"Incomplete archive: {source}")
    if source == tmp:
        tmp.replace(path)


def selected_lines(stream):
    """Find the ID between the quoted quality flag and the quoted label before decoding."""
    pattern = re.compile(rb'",(?:' + b"|".join(i.encode() for i in sorted(IDS)) + rb'),"')
    yield stream.readline().decode("latin1")
    while chunk := stream.read(4 * 1024 * 1024):
        if not chunk.endswith(b"\n"):
            chunk += stream.readline()
        start = 0
        for match in pattern.finditer(chunk):
            if match.start() < start:
                continue
            left = max(start, chunk.rfind(b"\n", start, match.start()) + 1)
            end = chunk.find(b"\n", match.end())
            start = end + 1 if end >= 0 else len(chunk)
            yield chunk[left:start].decode("latin1")


def extract_profile(folder: Path, number: int):
    """Partition by province. CT codes start with the CMA, not the province."""
    with zipfile.ZipFile(folder / f"{number}.zip") as archive, ExitStack() as stack:
        writers = {}
        for member in archive.namelist():
            if "_CSV_data" not in member or not member.endswith(".csv"):
                continue
            with archive.open(member) as stream:
                rows = csv.reader(selected_lines(stream))
                header = next(rows)[:13]
                if header[8:13] != ["CHARACTERISTIC_ID", "CHARACTERISTIC_NAME", "CHARACTERISTIC_NOTE",
                                    "C1_COUNT_TOTAL", "SYMBOL"]:
                    raise ValueError(header)
                for row in rows:
                    if row[8] not in IDS or not row[1].startswith(("2021S0512", "2021A0005", "2021S0507")):
                        continue
                    part = "CT" if number == 7 else row[2][:2]
                    if part not in writers:
                        path = folder / f"profile-{part}.csv"
                        f = stack.enter_context(path.open("w", newline="", encoding="utf8"))
                        writers[part] = csv.writer(f)
                        writers[part].writerow(header)
                    writers[part].writerow(row[:13])
        if not writers:
            raise ValueError("Missing census data")


def extract_geography(folder: Path):
    with zipfile.ZipFile(folder / "gaf.zip") as archive, archive.open("2021_92-151_X.csv") as src:
        rows = csv.reader(io.TextIOWrapper(src, encoding="latin1", newline=""))
        header = next(rows)
        fields = ["DADGUID_ADIDUGD", "CSDDGUID_SDRIDUGD", "CTDGUID_SRIDUGD",
                  "CSDUID_SDRIDU", "CSDNAME_SDRNOM", "CTUID_SRIDU",
                  "PRENAME_PRANOM", "PRFNAME_PRFNOM", "DBIR2021_IDRI2021"]
        indexes = [header.index(name) for name in fields]
        records = {tuple(row[i] for i in indexes) for row in rows if row}
        with (folder / "geography.csv").open("w", newline="", encoding="utf8") as out:
            writer = csv.writer(out)
            writer.writerow(fields)
            writer.writerows(sorted(records))


def fetch_all(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    download(GAF, folder / "gaf.zip", "4b1041979874f5b646393272b90abfcb48dd5131")
    extract_geography(folder)
    for number, digest in DIGESTS.items():
        download(f"{ARCHIVE}/98-401-X202100{number}_eng_CSV.zip", folder / f"{number}.zip", digest)
        extract_profile(folder, number)
    boundaries.fetch_all(folder)


if __name__ == "__main__":
    fetch_all(Path("data/census"))
