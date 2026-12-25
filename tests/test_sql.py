"""Run the real SQL on a tiny made-up dataset where every answer can be worked out by hand."""

import duckdb
import pandas as pd
import pytest

from ingest.build import run_sql

AMBSYS = ["A7", "A8", "A24", "A26", "A10", "A30", "A32", "A140", "A141", "A145"]
AMBCO = ["R1r", "R1n", "R6s", "R6n", "R7s", "R7n", "M4b", "M4n", "M3m", "M3n", "K1m", "K1n"]


@pytest.fixture
def con():
    con = duckdb.connect()
    months = [
        ("2025", "10", "AA", [100, 10, 6000, 900, 20, 24000, 2400, 5, 9000, 2]),
        ("2025", "11", "AA", [100, 30, 12600, 1200, 60, 144000, 4800, 5, 18000, 3]),
        (
            "2026",
            "10",
            "AA",
            [100, 10, 60000, 9000, 20, 24000, 2400, 5, 9000, 2],
        ),  # after the period
        ("2025", "10", "Eng", [100, 10, 6000, 900, 20, 24000, 2400, 5, 9000, 2]),
        ("2025", "10", "Y56", [100, 10, 6000, 900, 20, 24000, 2400, 5, 9000, 2]),  # a region
    ]
    clinical = [
        ("2025", "08", "AA", [3, 10, 1, 10, 1, 2, ".", ".", 100, 1, 90, 10]),
        ("2025", "09", "AA", [9, 30, 2, 20, 1, 2, 8, 10, 200, 3, ".", "."]),
        ("2025", "08", "Eng", [3, 10, 1, 10, 1, 2, ".", ".", 100, 1, 90, 10]),
    ]
    keys = ["Year", "Month", "Org Code"]
    iod = "Index of Multiple Deprivation (IMD)"
    tables = {
        "services": pd.DataFrame({"service_code": ["AA"]}),
        "lsoa_service": pd.DataFrame({"lsoa_code": ["L1", "L2"], "service_code": ["AA", "AA"]}),
        "raw_ambsys": pd.DataFrame([[*k, *map(str, v)] for *k, v in months], columns=keys + AMBSYS),
        "raw_ambco": pd.DataFrame([[*k, *map(str, v)] for *k, v in clinical], columns=keys + AMBCO),
        "raw_iod": pd.DataFrame(
            {
                "LSOA code (2021)": ["L1", "L2"],
                "Total population: mid 2022": [100, 300],
                f"{iod} Score": [50.0, 10.0],
                f"{iod} Decile (where 1 is most deprived 10% of LSOAs)": [2, 3],
            }
        ),
        "raw_rural": pd.DataFrame({"lsoa_code": ["L1", "L2"], "is_rural": [False, False]}),
        "raw_ethnicity": pd.DataFrame(
            {
                "lsoa_code": ["L1", "L2", "L1", "L2"],
                "level": ["group"] * 4,
                "ethnic_group": ["White", "White", "Other ethnic group", "Other ethnic group"],
                "people": [60, 90, 40, 10],
            }
        ),
        "raw_ae": pd.DataFrame(
            {
                "month": ["2026-01-01", "2026-02-01"],
                "breakdown": ["Ethnicity"] * 2,
                "area": ["England"] * 2,
                "category": ["Unknown"] * 2,
                "share": [0.1, 0.2],
                "attendances": [100.0, 300.0],
            }
        ),
    }
    for name, frame in tables.items():
        con.register("frame", frame)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM frame")
        con.unregister("frame")
    run_sql(con)
    return con


def row(con, query):
    return con.sql(query).df().iloc[0]


def test_response_means_weight_by_incidents_and_stop_at_the_period(con):
    result = row(con, "SELECT * FROM service_response WHERE service_code = 'AA'")
    assert result["months"] == 2
    assert result["c1_mean_min"] == pytest.approx((6000 + 12600) / 40 / 60)
    assert result["c1_p90_min"] == pytest.approx((900 * 10 + 1200 * 30) / 40 / 60)
    assert result["c2_mean_min"] == pytest.approx((24000 + 144000) / 80 / 60)
    assert result["handover_mean_min"] == pytest.approx(27000 / 10 / 60)
    assert result["share_handovers_over_30"] == pytest.approx(0.5)


def test_regions_are_not_treated_as_services(con):
    codes = con.sql("SELECT DISTINCT service_code FROM clean_response").df()["service_code"]
    assert set(codes) == {"AA", "ENG"}


def test_clinical_rates_use_only_months_with_data(con):
    query = "SELECT * FROM service_clinical WHERE service_code = 'AA' AND measure = '{}'"
    assert row(con, query.format("rosc"))["value"] == pytest.approx(12 / 40)
    bundle = row(con, query.format("stemi_care_bundle"))
    assert (bundle["value"], bundle["months"], bundle["patients"]) == (0.8, 1, 10)
    treatment = row(con, query.format("stemi_call_to_treatment"))
    assert treatment["value"] == pytest.approx((100 * 1 + 200 * 3) / 4)
    assert row(con, query.format("stroke_call_to_hospital"))["patients"] == 10


def test_deprivation_is_weighted_by_people(con):
    area = row(con, "SELECT * FROM service_area WHERE service_code = 'AA'")
    assert area["imd_score"] == pytest.approx((50 * 100 + 10 * 300) / 400)
    assert area["share_most_deprived_fifth"] == pytest.approx(0.25)
    assert area["share_rural"] == 0  # not blank


def test_ethnic_and_ae_shares(con):
    white = "SELECT * FROM service_ethnicity WHERE ethnic_group = 'White' AND service_code = 'AA'"
    assert row(con, white)["share"] == pytest.approx(0.75)
    assert row(con, "SELECT * FROM ae_shares")["share"] == pytest.approx(0.175)
