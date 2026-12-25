from pathlib import Path

import pandas as pd
import pytest

from mapping.build import HERE, RAW, assign, load

AUTHORITIES = pd.read_csv(HERE / "local_authorities.csv")
SERVICES = pd.read_csv(HERE / "services.csv")
SPLITS = pd.read_csv(HERE / "splits.csv")
needs_data = pytest.mark.skipif(
    not (RAW / "lsoa_lookup.csv").exists(), reason="run python -m ingest.areas first"
)


def test_every_authority_has_one_known_service_and_a_source():
    assert len(AUTHORITIES) == 296
    assert AUTHORITIES["lad_code"].is_unique
    assert set(AUTHORITIES["service_code"]) == set(SERVICES["service_code"])
    assert AUTHORITIES["source"].str.startswith("https://").all()


def test_splits_name_real_authorities_and_change_the_service():
    main = AUTHORITIES.set_index("lad_name")["service_code"]
    for rule in SPLITS.itertuples():
        assert main[rule.lad_name] != rule.service_code


def test_split_moves_only_the_named_area():
    lookup = pd.DataFrame({"LSOA21CD": ["a", "b"], "LAD26CD": ["x", "x"], "LAD26NM": ["X", "X"]})
    ccg = pd.DataFrame({"LSOA21CD": ["a", "b"], "CCG20NM": ["Old north", "Old south"]})
    authorities = pd.DataFrame({"lad_code": ["x"], "service_code": ["S1"]})
    splits = pd.DataFrame(
        {"lad_name": ["X"], "ccg_2020_name": ["Old north"], "service_code": ["S2"]}
    )
    assert assign(lookup, ccg, authorities, splits)["service_code"].tolist() == ["S2", "S1"]
    with pytest.raises(ValueError, match="no service"):
        assign(lookup, ccg, authorities.assign(lad_code="y"), splits)


@needs_data
def test_every_english_lsoa_maps_to_exactly_one_service():
    mapped = load()
    iod = pd.read_csv(RAW / "iod2025.csv", encoding="utf-8-sig")
    assert mapped["LSOA21CD"].is_unique
    assert set(mapped["LSOA21CD"]) == set(iod["LSOA code (2021)"])
    assert mapped["service_code"].notna().all()


@needs_data
def test_populations_add_up_to_england():
    iod = pd.read_csv(RAW / "iod2025.csv", encoding="utf-8-sig", thousands=",")
    people = iod.set_index("LSOA code (2021)")["Total population: mid 2022"]
    mapped = load()
    by_service = mapped["LSOA21CD"].map(people).groupby(mapped["service_code"]).sum()
    assert len(by_service) == 11
    assert by_service.sum() == people.sum()


def test_mapping_note_lists_every_split():
    note = Path("docs/area_mapping.md").read_text(encoding="utf-8")
    assert all(name in note for name in SPLITS["lad_name"])
