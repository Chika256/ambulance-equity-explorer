from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from measures import CLINICAL, RESPONSE, reliable, service_table

ROOT = Path(__file__).parent.parent
MAIN_PAGE = "views/ambulance.py"
AE_PAGE = "views/a_and_e.py"


def open_page(path=MAIN_PAGE):
    page = AppTest.from_file(str(ROOT / path), default_timeout=30).run()
    assert not page.exception
    return page


def test_app_opens_on_the_ambulance_page():
    assert "ambulance response times" in open_page("app.py").title[0].value


def test_main_caveat_is_always_on_the_page():
    warning = open_page().warning[0].value
    assert "cannot show that any patient was treated differently" in warning
    assert "11 services" in warning


@pytest.mark.parametrize("key", [*RESPONSE, *CLINICAL])
def test_every_outcome_shows_with_rurality_demand_and_handover(key):
    page = open_page()
    page.selectbox[0].set_value(key).run()
    page.selectbox[4].set_value(key).run()
    assert not page.exception
    context = page.info[0].value
    assert all(word in context for word in ("rural", "demand", "handover"))
    beside = " ".join(m.value for m in page.markdown)
    assert all(word in beside for word in ("Rurality", "Demand", "Handover delays"))


def test_every_area_characteristic_can_be_chosen():
    page = open_page()
    for option in page.selectbox[3].options:
        page.selectbox[3].select(option).run()
        assert not page.exception


def test_figures_from_very_few_patients_are_left_out():
    table, patients, _ = service_table()
    assert "R1F" not in reliable(table, patients, "survival_30d_utstein").index
    assert "R1F" in reliable(table, patients, "rosc").index


def test_known_break_is_named_under_the_trend():
    page = open_page()
    page.selectbox[1].set_value("RRU").run()
    assert any("No London response times" in c.value for c in page.caption)


def test_ae_page_leads_with_missing_ethnicity_and_keeps_tables_apart():
    page = open_page(AE_PAGE)
    assert "no ethnic group recorded" in page.warning[0].value
    assert "cannot be combined" in page.info[0].value
    for option in page.selectbox[0].options:
        page.selectbox[0].select(option).run()
        assert not page.exception
