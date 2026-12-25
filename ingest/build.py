"""Load the downloads into DuckDB, run the SQL and write the small files the dashboard uses.

python -m ingest.build
"""

import io
import json
import zipfile
from pathlib import Path

import duckdb
import geopandas as gpd
import pandas as pd
import shapely

from ingest.files import AE_MONTHS
from ingest.store import RAW
from mapping.build import HERE, load

DATABASE = Path("data/ambulance.duckdb")
PUBLISHED = Path("data/published")
SQL = Path("sql")
VIEWS = [
    "service_summary",
    "service_ethnicity",
    "service_clinical",
    "monthly_response",
    "ae_shares",
]


def read_ethnicity(path: Path) -> pd.DataFrame:
    """Census table TS021 as one row per area and group, with the census names."""
    with zipfile.ZipFile(path) as archive:
        wide = pd.read_csv(io.BytesIO(archive.read("census2021-ts021-lsoa.csv")))
    wide = wide[wide["geography code"].str.startswith("E")]
    prefix = "Ethnic group: "
    columns = [c for c in wide if c.startswith(prefix) and "Total" not in c]
    long = wide.melt("geography code", columns, "ethnic_group", "people")
    long["ethnic_group"] = long["ethnic_group"].str.removeprefix(prefix)
    is_detail = long["ethnic_group"].str.contains(": ", regex=False)
    long["level"] = is_detail.map({True: "detail", False: "group"})
    return long.rename(columns={"geography code": "lsoa_code"})


def read_ae(path: Path, month: str, sheet: str) -> pd.DataFrame:
    """Shares of all attendances for England and each region from one monthly file."""
    cells = pd.read_excel(path, sheet_name=sheet, header=None, dtype=str)
    top = cells.index[cells.eq("Total Attendances").any(axis=1)][0]
    names = cells.loc[top + 1]
    end = names[names == "Total"].index[0]  # the first Total closes the "all attendances" block
    first = names[names == "Organisation Code"].index[0] + 1
    areas = cells[cells[1].eq("England") & cells[first - 1].str.match(r"^(Eng|Y\d\d)$", na=False)]
    if len(areas) != 8:
        raise ValueError(f"{path.name} {sheet}: expected England and 7 regions, found {len(areas)}")
    rows = [
        {
            "month": f"{month}-01",
            "breakdown": sheet,
            "area": area[2],
            "category": names[column],
            "share": float(area[column]),
            "attendances": float(area[end]),
        }
        for _, area in areas.iterrows()
        for column in range(first, end)
    ]
    return pd.DataFrame(rows)


def rural_flags(path: Path) -> pd.DataFrame:
    features = json.loads(path.read_bytes())["features"]
    rows = [(f["properties"]["LSOA21CD"], f["properties"]["Urban_rura"]) for f in features]
    frame = pd.DataFrame(rows, columns=["lsoa_code", "kind"])
    if set(frame["kind"]) != {"Rural", "Urban"}:
        raise ValueError(f"unexpected rural or urban labels: {set(frame['kind'])}")
    return frame.assign(is_rural=frame["kind"] == "Rural")


def service_shapes(mapped: pd.DataFrame) -> gpd.GeoDataFrame:
    shapes = gpd.read_file(RAW / "lsoa_boundaries.geojson")[["LSOA21CD", "geometry"]]
    shapes = shapes.merge(mapped, left_on="LSOA21CD", right_on="lsoa_code").to_crs(27700)
    shapes["geometry"] = shapes.buffer(0)
    areas = shapes.dissolve("service_code")[["geometry"]]
    # Closing hides slivers between small areas; simplifying together keeps shared borders aligned.
    areas["geometry"] = areas.buffer(60).buffer(-60).simplify_coverage(400)
    areas = areas.to_crs(4326).reset_index()
    # Plotly's map reads anticlockwise rings as "everything outside this shape".
    areas["geometry"] = shapely.orient_polygons(areas.geometry.values, exterior_cw=True)
    return areas


def run_sql(con: duckdb.DuckDBPyConnection) -> None:
    for script in sorted(SQL.glob("*.sql")):
        con.execute(script.read_text(encoding="utf-8"))


def main() -> None:
    PUBLISHED.mkdir(parents=True, exist_ok=True)
    mapped = load().rename(columns={"LSOA21CD": "lsoa_code"})[["lsoa_code", "service_code"]]
    tables = {
        "services": pd.read_csv(HERE / "services.csv"),
        "lsoa_service": mapped,
        "raw_ambsys": pd.read_csv(RAW / "ambsys.csv", dtype=str),
        "raw_ambco": pd.read_csv(RAW / "ambco.csv", dtype=str),
        "raw_iod": pd.read_csv(RAW / "iod2025.csv", encoding="utf-8-sig", thousands=","),
        "raw_ethnicity": read_ethnicity(RAW / "census_ts021.zip"),
        "raw_rural": rural_flags(RAW / "lsoa_boundaries.geojson"),
        "raw_ae": pd.concat(
            read_ae(RAW / f"ae_{month}.xlsx", month, sheet)
            for month in AE_MONTHS
            for sheet in ("Ethnicity", "Chief Complaint")
        ),
    }
    DATABASE.unlink(missing_ok=True)
    with duckdb.connect(str(DATABASE)) as con:
        for name, frame in tables.items():
            con.register("frame", frame)
            con.execute(f"CREATE TABLE {name} AS SELECT * FROM frame")
            con.unregister("frame")
        run_sql(con)
        for view in VIEWS:
            result = con.sql(f"SELECT * FROM {view} ORDER BY ALL").df()
            result.to_csv(
                PUBLISHED / f"{view}.csv", index=False, float_format="%.10g", lineterminator="\n"
            )
            print(f"{view}: {len(result):,} rows")
        con.sql(
            "SELECT lsoa_code, service_code, people_2022 FROM clean_lsoa ORDER BY 1"
        ).df().to_csv(PUBLISHED / "lsoa_service.csv", index=False, lineterminator="\n")
    service_shapes(mapped).to_file(
        PUBLISHED / "service_areas.geojson", driver="GeoJSON", COORDINATE_PRECISION=4, RFC7946="NO"
    )


if __name__ == "__main__":
    main()
