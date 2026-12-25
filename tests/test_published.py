"""Checks on the figures the dashboard shows."""

import pandas as pd
import pytest

from ingest.build import PUBLISHED

SUMMARY = pd.read_csv(PUBLISHED / "service_summary.csv").set_index("service_code")
ETHNICITY = pd.read_csv(PUBLISHED / "service_ethnicity.csv")
CLINICAL = pd.read_csv(PUBLISHED / "service_clinical.csv")
MONTHLY = pd.read_csv(PUBLISHED / "monthly_response.csv")
AREAS = pd.read_csv(PUBLISHED / "lsoa_service.csv")
AE = pd.read_csv(PUBLISHED / "ae_shares.csv")
ENGLAND_LSOAS = 33_755
ENGLAND_PEOPLE = 57_112_129


def test_every_english_lsoa_has_exactly_one_service():
    assert len(AREAS) == ENGLAND_LSOAS
    assert AREAS["lsoa_code"].is_unique
    assert AREAS["service_code"].notna().all()
    assert AREAS["service_code"].nunique() == 11


def test_populations_add_up_to_england():
    services = SUMMARY.drop("ENG")
    assert AREAS["people_2022"].sum() == ENGLAND_PEOPLE
    assert services["people_2022"].sum() == SUMMARY.loc["ENG", "people_2022"] == ENGLAND_PEOPLE
    assert services["lsoas"].sum() == ENGLAND_LSOAS


def test_ethnic_shares_sum_to_100_percent():
    totals = ETHNICITY.groupby(["service_code", "level"])["share"].sum()
    assert len(totals) == 24
    assert totals.tolist() == pytest.approx([1] * 24)
    assert ETHNICITY.groupby("level")["ethnic_group"].nunique().to_dict() == {
        "group": 5,
        "detail": 19,
    }


def test_no_duplicate_service_months():
    assert not MONTHLY.duplicated(["month", "service_code"]).any()
    assert MONTHLY.groupby("service_code").size().nunique() == 1


def test_comparisons_cover_the_full_period():
    assert (SUMMARY["months"] == 12).all()
    assert SUMMARY.notna().all().all()
    assert SUMMARY.drop("ENG")["incidents"].sum() == SUMMARY.loc["ENG", "incidents"]


def test_england_mean_lies_within_the_services():
    for column in ["c1_mean_min", "c1_p90_min", "c2_mean_min", "c2_p90_min", "handover_mean_min"]:
        services = SUMMARY.drop("ENG")[column]
        assert services.min() < SUMMARY.loc["ENG", column] < services.max()


def test_rates_are_rates_and_patient_counts_are_kept():
    rates = CLINICAL[~CLINICAL["measure"].str.contains("call_to")]
    assert rates["value"].between(0, 1).all()
    assert (CLINICAL["patients"] > 0).all()
    assert (CLINICAL.groupby("measure").size() == 12).all()


def test_ae_shares_sum_to_100_percent_and_breakdowns_stay_separate():
    totals = AE.groupby(["breakdown", "area"])["share"].sum()
    assert totals.tolist() == pytest.approx([1] * 16, abs=0.0005)
    assert set(AE["breakdown"]) == {"Ethnicity", "Chief Complaint"}
    assert (AE["months"] == 12).all()
    assert {"Not Stated", "Unknown"} <= set(AE["category"])


def test_broad_labels_that_merge_ethnic_groups_are_not_used():
    names = " ".join(ETHNICITY["ethnic_group"]) + " ".join(AE["category"])
    assert "BAME" not in names and "non-White" not in names
