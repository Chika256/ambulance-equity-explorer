"""Download the official area files: lookups, populations and boundaries.

    python -m ingest.areas

Each file is written to data/raw once. Delete it to fetch it again. data/raw/sources.csv records
the address, the date and a checksum.
"""

import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd
import requests

RAW = Path("data/raw")
ONS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services"
PAGE = 1000

# name -> (service, fields, sort field, filter)
TABLES = {
    # Current areas for every English LSOA.
    "lsoa_lookup": (
        "LSOA21_SICBL26_ICB26_NHSER26_LAD26",
        "LSOA21CD,LSOA21NM,SICBL26CD,SICBL26NM,ICB26CD,ICB26NM,NHSER26NM,LAD26CD,LAD26NM",
        "LSOA21CD",
        "1=1",
    ),
    # April 2020 clinical commissioning groups. Some ambulance boundaries still follow these.
    "lsoa11_ccg20": (
        "LSOA11_CCG20_LAD20_EN_LU_70eab767c27c42bfb95aab5f67d05cdc",
        "LSOA11CD,CCG20CD,CCG20NM",
        "LSOA11CD",
        "1=1",
    ),
    "lsoa11_lsoa21": (
        "LSOA11_LSOA21_LAD22_EW_LU_v5",
        "LSOA11CD,LSOA21CD,CHGIND",
        "ObjectId",
        "LSOA21CD LIKE 'E%'",
    ),
}
BOUNDARIES = "LSOA_2021_EW_BSC_V4_RUC"
IOD = (
    "https://assets.publishing.service.gov.uk/media/691ded56d140bbbaa59a2a7d/"
    "File_7_IoD2025_All_Ranks_Scores_Deciles_Population_Denominators.csv"
)


def query(service: str, **params) -> dict:
    url = f"{ONS}/{service}/FeatureServer/0/query"
    response = requests.get(url, params=params, timeout=90)
    response.raise_for_status()
    answer = response.json()
    if "error" in answer:  # the service reports errors with a 200 status
        raise RuntimeError(f"{service}: {answer['error']}")
    return answer


def features(service: str, fields: str, order: str, where: str, **extra) -> list[dict]:
    """Every feature, checked against the count the service reports."""
    total = query(service, where=where, returnCountOnly="true", f="json")["count"]

    def page(offset: int) -> list[dict]:
        return query(
            service,
            where=where,
            outFields=fields,
            orderByFields=order,
            resultOffset=offset,
            resultRecordCount=PAGE,
            **extra,
        )["features"]

    with ThreadPoolExecutor(4) as pool:
        rows = [row for part in pool.map(page, range(0, total, PAGE)) for row in part]
    if len(rows) != total:
        raise RuntimeError(f"{service}: expected {total} rows, got {len(rows)}")
    return rows


def fetch_table(name: str) -> tuple[str, bytes]:
    service, fields, order, where = TABLES[name]
    rows = features(service, fields, order, where, returnGeometry="false", f="json")
    frame = pd.DataFrame([row["attributes"] for row in rows])
    return f"{ONS}/{service}/FeatureServer/0", frame.to_csv(index=False).encode()


def fetch_boundaries() -> tuple[str, bytes]:
    rows = features(
        BOUNDARIES,
        "*",
        "LSOA21CD",
        "LSOA21CD LIKE 'E%'",
        outSR=4326,
        geometryPrecision=4,
        f="geojson",
    )
    body = json.dumps({"type": "FeatureCollection", "features": rows}).encode()
    return f"{ONS}/{BOUNDARIES}/FeatureServer/0", body


def fetch_iod() -> tuple[str, bytes]:
    response = requests.get(IOD, timeout=120)
    response.raise_for_status()
    return IOD, response.content


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = {f"{name}.csv": (lambda name=name: fetch_table(name)) for name in TABLES}
    jobs |= {"lsoa_boundaries.geojson": fetch_boundaries, "iod2025.csv": fetch_iod}
    log = RAW / "sources.csv"
    known = {row["file"]: row for row in csv.DictReader(log.open())} if log.exists() else {}
    for name, job in jobs.items():
        if (RAW / name).exists():
            continue
        url, body = job()
        (RAW / name).write_bytes(body)
        known[name] = {
            "file": name,
            "url": url,
            "downloaded": date.today().isoformat(),
            "licence": "Open Government Licence v3.0",
            "sha256": hashlib.sha256(body).hexdigest(),
        }
        print(f"{name}: {len(body):,} bytes")
    with log.open("w", newline="") as file:
        writer = csv.DictWriter(file, ["file", "url", "downloaded", "licence", "sha256"])
        writer.writeheader()
        writer.writerows(known.values())


if __name__ == "__main__":
    main()
