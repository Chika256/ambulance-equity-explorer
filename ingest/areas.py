"""Download the official area files: lookups and boundaries.

    python -m ingest.areas

Files are handled as described in ingest/store.py.
"""

import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

from ingest.store import save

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


def main() -> None:
    jobs = {f"{name}.csv": (lambda name=name: fetch_table(name)) for name in TABLES}
    jobs["lsoa_boundaries.geojson"] = fetch_boundaries
    save(jobs)


if __name__ == "__main__":
    main()
