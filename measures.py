"""The measures on the dashboard, with plain names, units and the files they come from."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data" / "published"
SERVICES = Path(__file__).parent / "mapping" / "services.csv"
FEW_PATIENTS = 30  # NHS England advises caution below this


@dataclass(frozen=True)
class Measure:
    label: str
    unit: str  # "min", "%" or "" for a plain number
    note: str = ""


RESPONSE = {
    "c2_mean_min": Measure("Category 2 (emergency): average response", "min"),
    "c2_p90_min": Measure("Category 2 (emergency): 9 in 10 reached within", "min"),
    "c1_mean_min": Measure("Category 1 (life-threatening): average response", "min"),
    "c1_p90_min": Measure("Category 1 (life-threatening): 9 in 10 reached within", "min"),
}
CLINICAL = {
    "rosc": Measure(
        "Cardiac arrest: pulse restored by arrival at hospital",
        "%",
        "All patients where resuscitation was attempted.",
    ),
    "survival_30d": Measure(
        "Cardiac arrest: alive after 30 days",
        "%",
        "All patients where resuscitation was attempted. Depends on hospital care as well.",
    ),
    "survival_30d_utstein": Measure(
        "Cardiac arrest, comparable group: alive after 30 days",
        "%",
        "Only arrests that a bystander saw, with a likely heart cause and a shockable rhythm. "
        "This group is fairer to compare, but smaller.",
    ),
    "stemi_care_bundle": Measure(
        "Heart attack (STEMI): full recommended care given",
        "%",
        "Collected in October, January, April and July only.",
    ),
    "stemi_call_to_treatment": Measure(
        "Heart attack (STEMI): average time from 999 call to artery treatment",
        "min",
        "Includes time in hospital. NHS England warns that recent counts may be incomplete.",
    ),
    "stroke_call_to_hospital": Measure(
        "Stroke: average time from 999 call to hospital", "min", "Confirmed stroke patients."
    ),
}
CONTEXT = {
    "share_rural": Measure("People in rural areas", "%"),
    "incidents_per_1000": Measure("Ambulance incidents per 1,000 people", ""),
    "handover_mean_min": Measure("Average hospital handover", "min"),
}
DEPRIVATION = {
    "share_most_deprived_fifth": Measure("People in England's most deprived fifth of areas", "%"),
    "imd_score": Measure("Deprivation score (higher is more deprived)", ""),
}


def show(value: float, unit: str) -> str:
    if pd.isna(value):
        return "–"
    if unit == "%":
        return f"{100 * value:.1f}%"
    return f"{value:.1f} min" if unit == "min" else f"{value:,.1f}"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv")


def service_names() -> pd.Series:
    names = pd.read_csv(SERVICES).set_index("service_code")["short_name"]
    return pd.concat([names, pd.Series({"ENG": "England"})])


def service_table() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Measure]]:
    """One row per service plus England, the patients behind each clinical figure, and the
    ethnic group measures under the census's own names."""
    clinical = read("service_clinical")
    ethnicity = read("service_ethnicity").query("level == 'group'")
    table = read("service_summary").set_index("service_code")
    table = table.join(clinical.pivot(index="service_code", columns="measure", values="value"))
    table = table.join(
        ethnicity.pivot(index="service_code", columns="ethnic_group", values="share")
    )
    patients = clinical.pivot(index="service_code", columns="measure", values="patients")
    groups = {name: Measure(name, "%") for name in sorted(ethnicity["ethnic_group"].unique())}
    table.insert(0, "service", service_names())
    return table, patients, groups


def reliable(table: pd.DataFrame, patients: pd.DataFrame, key: str) -> pd.DataFrame:
    """Leave out services whose figure rests on very few patients."""
    if key not in patients:
        return table
    return table[patients[key].reindex(table.index) >= FEW_PATIENTS]


def unrecorded_sentence(missing: pd.Series, area: str) -> str:
    """Say in words how often ethnic group is not recorded in one area."""

    def one_in(share: float) -> str:
        return f"**{100 * share:.1f}% of A&E visits** (about 1 in {1 / share:.0f})"

    if area == "England":
        return f"Across England, {one_in(missing[area])} have no ethnic group recorded."
    place = area if area == "London" else f"the {area}"
    return (
        f"In {place}, {one_in(missing[area])} have no ethnic group recorded. "
        f"The figure for England is {100 * missing['England']:.1f}%."
    )


def ae_unrecorded(shares: pd.DataFrame) -> pd.Series:
    """Share of A&E attendances with no ethnic group recorded, by area."""
    missing = shares[
        (shares["breakdown"] == "Ethnicity") & shares["category"].isin(["Not Stated", "Unknown"])
    ]
    return missing.groupby("area")["share"].sum()
