"""Recalculate the claims in FINDINGS.md, so the text cannot drift from the data."""

import re
from pathlib import Path

from measures import ae_unrecorded, read, reliable, service_table

TEXT = re.sub(r"\s+", " ", Path("FINDINGS.md").read_text(encoding="utf-8"))
TABLE, PATIENTS, GROUPS = service_table()
NAMED = TABLE.set_index("service")
SERVICES = NAMED.drop("England")


def quoted(*figures: str) -> bool:
    return all(figure in TEXT for figure in figures)


def test_response_range_and_rurality():
    c2 = SERVICES["c2_mean_min"].sort_values()
    assert (c2.index[0], c2.index[-1]) == ("North East", "East Midlands")
    assert quoted(
        f"{c2.iloc[0]:.1f} minutes in the North East", f"{c2.iloc[-1]:.1f} minutes in the"
    )
    assert quoted(f"England average was {NAMED.loc['England', 'c2_mean_min']:.1f}")
    slowest = set(c2.index[-3:])
    assert slowest == {"East Midlands", "South Western", "East of England"}
    assert slowest < set(SERVICES["share_rural"].nlargest(4).index)
    handover = SERVICES["handover_mean_min"]
    assert (handover[list(slowest)] > NAMED.loc["England", "handover_mean_min"]).all()
    assert handover.idxmax() == c2.index[1] == "West Midlands"
    assert quoted(f"({handover.max():.1f} minutes)")


def test_most_deprived_areas_were_not_slowest():
    deprived = SERVICES["share_most_deprived_fifth"].nlargest(4)
    assert set(deprived.index) == set(SERVICES["c2_mean_min"].nsmallest(4).index)
    assert quoted(*(f"{name} ({100 * share:.1f}%)" for name, share in deprived.items()))


def test_london():
    for group in GROUPS:
        if group != "White":
            assert SERVICES[group].idxmax() == "London"
    london, england = NAMED.loc["London"], NAMED.loc["England"]
    assert quoted(f"({london['c1_mean_min']:.1f} minutes against {england['c1_mean_min']:.1f})")
    assert quoted(f"({london['c2_mean_min']:.1f} against {england['c2_mean_min']:.1f})")
    assert SERVICES.index[SERVICES["share_rural"] == 0].tolist() == ["London"]


def test_survival_in_the_comparable_group():
    key = "survival_30d_utstein"
    shown = reliable(TABLE.drop("ENG"), PATIENTS, key).set_index("service")[key]
    assert (shown.idxmin(), shown.idxmax()) == ("East Midlands", "North East")
    england = NAMED.loc["England", key]
    assert quoted(*(f"{100 * v:.1f}%" for v in (shown.min(), shown.max(), england)))
    assert quoted(f"({PATIENTS.loc['RX6', key]} patients", f"only {PATIENTS.loc['R1F', key]} such")


def test_missing_ethnic_group():
    missing = ae_unrecorded(read("ae_shares"))
    regions = missing.drop("England")
    assert (regions.idxmin(), regions.idxmax()) == ("North West", "Midlands")
    assert quoted(*(f"{100 * v:.1f}%" for v in (missing["England"], regions.min(), regions.max())))
    england = read("ae_shares").query("area == 'England' and breakdown == 'Ethnicity'")
    recorded = england[~england["category"].isin(["Not Stated", "Unknown"])]
    larger = recorded[recorded["share"] > missing["England"]]
    assert larger["category"].tolist() == ["Any White Background"]
    assert quoted(f"{100 * larger['share'].iloc[0]:.1f}%")
