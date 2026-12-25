from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import charts
from measures import (
    CLINICAL,
    CONTEXT,
    DEPRIVATION,
    RESPONSE,
    ae_unrecorded,
    read,
    reliable,
    service_table,
    show,
)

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


def test_england_lines_sit_at_the_england_figures_for_every_pair():
    table, patients, groups = service_table()
    england = table.loc["ENG"]
    for up, outcome in (RESPONSE | CLINICAL).items():
        points = reliable(table.drop("ENG"), patients, up)
        for across, area in (groups | DEPRIVATION | CONTEXT).items():
            fig = charts.scatter(points, england, across, up, area, outcome)
            down, over = fig.layout.shapes
            assert down.x0 == down.x1 == england[across] * (100 if area.unit == "%" else 1)
            assert over.y0 == over.y1 == england[up] * (100 if outcome.unit == "%" else 1)
            assert fig.layout.xaxis.range[0] < down.x0 < fig.layout.xaxis.range[1]
            assert fig.layout.yaxis.range[0] < over.y0 < fig.layout.yaxis.range[1]
            names = " ".join(a.text for a in fig.layout.annotations)
            assert show(england[across], area.unit) in names
            assert show(england[up], outcome.unit) in names


def test_figures_from_very_few_patients_are_left_out():
    table, patients, _ = service_table()
    assert "R1F" not in reliable(table, patients, "survival_30d_utstein").index
    assert "R1F" in reliable(table, patients, "rosc").index


def test_known_break_is_named_under_the_trend():
    page = open_page()
    page.selectbox[1].set_value("RRU").run()
    assert any("No London response times" in c.value for c in page.caption)


def test_unrecorded_chart_says_in_words_what_the_chosen_bar_means():
    missing = ae_unrecorded(read("ae_shares"))
    page = open_page(AE_PAGE)
    for area in missing.index:
        page.selectbox[0].set_value(area).run()
        text = " ".join(m.value for m in page.markdown)
        assert f"{100 * missing[area]:.1f}% of A&E visits" in text
        bar = charts.unrecorded(missing, area).data[0]
        colours = dict(zip(bar.y, bar.marker.color, strict=True))
        assert colours[charts.ENGLAND if area == "England" else area] == charts.BLUE
        assert list(colours.values()).count(charts.BLUE) == 1
        assert area == "England" or colours[charts.ENGLAND] == charts.DARK


def test_ae_page_leads_with_missing_ethnicity_and_keeps_tables_apart():
    page = open_page(AE_PAGE)
    assert "no ethnic group recorded" in page.warning[0].value
    assert "cannot be combined" in page.info[0].value
    for option in page.selectbox[0].options:
        page.selectbox[0].select(option).run()
        assert not page.exception
