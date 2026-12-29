"""2021 Census cartographic boundaries. Read one province and page at a time."""

import csv
import json
import shutil
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = "https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Cartographic_boundary_files/MapServer"
LAYERS = {"DA": 12, "CSD": 9, "CT": 11}


def query(path: Path, layer: int, **params):
    if not path.exists():
        root = ROOT.replace("Cartographic", "Digital") if path.name == "digital.geojson" else ROOT
        url = f"{root}/{layer}/query?" + urllib.parse.urlencode(params)
        time.sleep(1.2)
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=240) as response, tmp.open("wb") as out:
            while chunk := response.read(1024 * 1024):
                if shutil.disk_usage(path.parent).free < 5_500_000_000:
                    raise OSError("Insufficient free disk space")
                out.write(chunk)
        result = json.loads(tmp.read_bytes())
        if "features" not in result:
            raise ValueError(result.get("error", "Missing features"))
        tmp.replace(path)
        return result
    return json.loads(path.read_bytes())


def fetch_all(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    provinces = query(folder / "provinces.json", 0, where="1=1", outFields="*",
                      returnGeometry="false", f="json")
    codes = [p["attributes"]["PRUID"] for p in provinces["features"]]
    if len(set(codes)) != 13:
        raise ValueError("Incomplete province list")
    with (folder / "geography.csv").open(encoding="utf8") as f:
        missing = {row["DADGUID_ADIDUGD"] for row in csv.DictReader(f)}
    for level, layer in LAYERS.items():
        # CT can cross province boundaries.
        for code in (["all"] if level == "CT" else codes):
            offset = 0
            while True:
                path = folder / f"{level}-{code}-{offset}.geojson"
                # Keep the same precision on every run. Large northern and coastal
                # polygons exceed the service response size without generalization.
                options = {}
                if code == "62":
                    options["maxAllowableOffset"] = 0.001
                elif code in ("24", "35", "59") and (
                    level == "CSD" or (code, offset) in (("24", 12000), ("35", 18000), ("59", 6000))
                ):
                    options["maxAllowableOffset"] = 0.00005
                result = query(path, layer, where="1=1" if code == "all" else f"PRUID='{code}'",
                               outFields="*", orderByFields="OBJECTID", resultOffset=offset,
                               resultRecordCount=3000, outSR=4326, geometryPrecision=6, f="geojson",
                               **options)
                count = len(result["features"])
                if level == "DA":
                    missing.difference_update(x["properties"]["DGUID"] for x in result["features"])
                print(path, count, flush=True)
                if not result.get("exceededTransferLimit") and count < 3000:
                    break
                if not count:
                    raise ValueError("Empty page")
                offset += count


    # Only the digital file covers DAs with no mapped land.
    if missing:
        codes = ", ".join(f"'{dguid}'" for dguid in sorted(missing))
        result = query(folder / "digital.geojson", LAYERS["DA"], where=f"DGUID IN ({codes})",
                       outFields="*", orderByFields="OBJECTID", outSR=4326, geometryPrecision=6, f="geojson")
        if {x["properties"]["DGUID"] for x in result["features"]} != missing:
            raise ValueError("Incomplete digital boundary coverage")
