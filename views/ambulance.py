"""Compare the 11 ambulance services with the areas they serve."""

import json

import pandas as pd
import streamlit as st

import charts
from measures import (
    CLINICAL,
    CONTEXT,
    DATA,
    DEPRIVATION,
    FEW_PATIENTS,
    RESPONSE,
    read,
    reliable,
    service_names,
    service_table,
    show,
)

CONFIG = {"displayModeBar": False, "scrollZoom": False}
PERIODS = {"response": "October 2025 to September 2026", "clinical": "August 2025 to July 2026"}


@st.cache_data
def shapes() -> dict:
    return json.loads((DATA / "service_areas.geojson").read_text(encoding="utf-8"))


table, patients, groups = service_table()
services = table.drop("ENG")
outcomes = RESPONSE | CLINICAL
everything = outcomes | CONTEXT | DEPRIVATION | groups

st.title("Do ambulance response times differ between areas of England?")
st.markdown(
    "Response times and clinical measures for England's 11 ambulance services, beside the "
    "ethnic mix, deprivation and rurality of the areas they serve."
)
st.warning(
    "**What this cannot show.** These figures describe services and areas, not patients. They "
    "cannot show that any patient was treated differently because of their ethnicity. With only "
    "11 services, this page describes patterns. It does not test for causes.",
    icon="⚠️",
)

st.header("How do the services compare?")
st.markdown(
    "Pick a measure to see it for all 11 services. Darker areas on the map have higher numbers. "
    "For response times, higher means slower."
)
key = st.selectbox("Measure", list(everything), format_func=lambda k: everything[k].label)
measure = everything[key]
shown = reliable(services, patients, key)
left, right = st.columns(2)
left.plotly_chart(charts.service_map(shown, shapes(), key, measure), config=CONFIG, key="map")
right.plotly_chart(
    charts.ranking(pd.concat([shown, table.loc[["ENG"]]]), key, measure),
    config=CONFIG,
    key="ranking",
)
if key in outcomes or key in CONTEXT:
    st.caption(f"Period: {PERIODS['clinical' if key in CLINICAL else 'response']}. {measure.note}")
elif key in groups:
    st.caption("Census 2021, usual residents. Group names are the census's own.")
else:
    st.caption("English Indices of Deprivation 2025, averaged over people (mid-2022).")
if len(shown) < len(services):
    missing = ", ".join(services.loc[~services.index.isin(shown.index), "service"])
    st.caption(
        f"Not shown because the figure rests on fewer than {FEW_PATIENTS} patients: {missing}."
    )
if key in outcomes:
    st.info(
        "Before reading anything into a gap: services also differ in how **rural** they are, how "
        "much **demand** they face and how long crews wait at **hospital handover**. See "
        "**What else could explain the differences?** further down."
    )

st.header("Is a service getting faster or slower?")
st.markdown("Pick a service to see its response times each month, next to the England average.")
names = service_names()
pick, what = st.columns(2)
code = pick.selectbox("Service", list(services.index), format_func=names.get, index=5)
line = what.selectbox("Response time", list(RESPONSE), format_func=lambda k: RESPONSE[k].label)
monthly = read("monthly_response")
st.plotly_chart(charts.trend(monthly, code, names[code], line), config=CONFIG, key="trend")
breaks = read("known_breaks")
relevant = breaks[
    (breaks["service_code"] == code) & (breaks["measures"].isin(["all", line.split("_")[0]]))
]
if len(relevant):
    st.caption("**Known breaks in this line.** " + " ".join(relevant["note"]))

st.header("Do results differ by type of area?")
st.markdown(
    "Each dot is one ambulance service. Further right means more of the area characteristic you "
    "pick, and further up means a higher result. For response times, higher means slower. The "
    "dashed lines mark the figure for England as a whole."
)
area_options = groups | DEPRIVATION | CONTEXT
choose_x, choose_y = st.columns(2)
across = choose_x.selectbox(
    "Area characteristic",
    list(area_options),
    format_func=lambda k: area_options[k].label,
    index=list(area_options).index("share_most_deprived_fifth"),
)
up = choose_y.selectbox("Outcome", list(outcomes), format_func=lambda k: outcomes[k].label)
points = reliable(services, patients, up)
plot, caveat = st.columns([2, 1])
plot.plotly_chart(
    charts.scatter(points, table.loc["ENG"], across, up, area_options[across], outcomes[up]),
    config=CONFIG,
    key="scatter",
)
caveat.markdown(
    f"""
**Read this with the chart**

- Each dot is a whole ambulance service, covering {services["people_2022"].min():,.0f} to
  {services["people_2022"].max():,.0f} people. It says nothing about who was treated, or how.
- The England lines are only for comparison. Which side of a line a service falls on does not
  explain why it is faster or slower.
- Eleven dots cannot separate one explanation from another. No trend line or significance test
  is shown for that reason.
- **Rurality:** longer distances can mean longer drives.
- **Demand:** more incidents per person can leave fewer free crews.
- **Handover delays:** crews waiting at hospital are not free for the next call.
"""
)
if len(points) < len(services):
    plot.caption(f"Services with fewer than {FEW_PATIENTS} patients for this measure are left out.")

st.subheader("What else could explain the differences?")
st.markdown(
    "Three things that can affect response times, for every service: how many people live in "
    "**rural areas**, how many **incidents** there are for every 1,000 people, and how long crews "
    "take to **hand patients over** at hospital."
)
columns = {up: outcomes[up], across: area_options[across]} | CONTEXT
rows = pd.concat([points.sort_values(up), table.loc[["ENG"]]])
display = pd.DataFrame({"Service": rows["service"]})
for column, spec in columns.items():
    display[spec.label] = [show(value, spec.unit) for value in rows[column]]
st.dataframe(display, hide_index=True, width="stretch")

with st.expander("Who lives in each area? All 19 census ethnic groups"):
    chosen = st.selectbox("Area", list(table.index), format_func=names.get, key="ethnic_area")
    detail = read("service_ethnicity").query("level == 'detail' and service_code == @chosen")
    detail = detail.sort_values("ethnic_group")
    st.dataframe(
        pd.DataFrame(
            {
                "Ethnic group (Census 2021)": detail["ethnic_group"],
                "People": [f"{n:,.0f}" for n in detail["people"]],
                "Share": [f"{100 * s:.2f}%" for s in detail["share"]],
            }
        ),
        hide_index=True,
        width="stretch",
    )

st.divider()
st.caption(
    "Sources: NHS England Ambulance Quality Indicators; Office for National Statistics Census 2021 "
    "(TS021), lookups and boundaries; MHCLG English Indices of Deprivation 2025. Open Government "
    "Licence v3.0. Contains OS data © Crown copyright and database right 2026. Service areas are "
    "my own mapping, with every judgement call listed in the "
    "[project repository](https://github.com/Chika256/ambulance-equity-explorer)."
)
