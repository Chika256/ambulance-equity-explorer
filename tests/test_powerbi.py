"""The Power BI model must match the published files and use the dashboard's own names."""

import csv
import re
from pathlib import Path

import pytest

from measures import CLINICAL, CONTEXT, DEPRIVATION, FEW_PATIENTS, RESPONSE, service_table

ROOT = Path(__file__).parent.parent
TABLES = sorted((ROOT / "powerbi").glob("*.SemanticModel/definition/tables/*.tmdl"))
FROM_FILES = [path for path in TABLES if "RelativePath" in path.read_text(encoding="utf-8")]


def model(name):
    return next(p for p in TABLES if p.stem == name).read_text(encoding="utf-8")


def test_only_the_two_lists_of_measures_are_typed_in():
    assert {p.stem for p in set(TABLES) - set(FROM_FILES)} == {"Outcome", "Area characteristic"}


@pytest.mark.parametrize("path", FROM_FILES, ids=lambda path: path.stem)
def test_columns_exist_in_the_published_files(path):
    text = path.read_text(encoding="utf-8")
    source = re.search(r'RelativePath="([^"]+)"', text).group(1)
    selected = re.search(r"Table\.SelectColumns\(\w+, \{([^}]*)\}", text).group(1)
    with (ROOT / source).open(encoding="utf-8", newline="") as file:
        header = next(csv.reader(file))
    assert set(re.findall(r'"([^"]+)"', selected)) <= set(header)


def test_measures_have_the_same_names_as_the_dashboard():
    groups = service_table()[2]
    for name, measures in (
        ("Outcome", RESPONSE | CLINICAL),
        ("Area characteristic", DEPRIVATION | CONTEXT | groups),
    ):
        listed = dict(re.findall(r'\{"([^"]+)", "([^"]+)"', model(name)))
        assert listed == {key: measure.label for key, measure in measures.items()}


def test_small_numbers_are_left_out_at_the_same_limit():
    assert f"Patients >= {FEW_PATIENTS}" in model("Response results")
