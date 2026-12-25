"""A&E attendances by recorded ethnic group and, separately, by chief complaint."""

import streamlit as st

import charts
from measures import ae_unrecorded, read, unrecorded_sentence

CONFIG = {"displayModeBar": False}
UNRECORDED = {"Not Stated", "Unknown"}

shares = read("ae_shares")
missing = ae_unrecorded(shares)
areas = ["England", *sorted(set(shares["area"]) - {"England"})]

st.title("Which ethnic groups are recorded at A&E?")
st.markdown("Attendances at A&E in England, November 2025 to October 2026.")
st.warning(
    f"**{100 * missing['England']:.1f}% of attendances have no ethnic group recorded.** That is "
    "more than any recorded group except Any White Background, so small differences between groups "
    "may only reflect gaps in recording. These figures count visits, not people, and are not "
    "limited to ambulance arrivals.",
    icon="⚠️",
)

area = st.selectbox("Area", areas)
here = shares[shares["area"] == area]
by_group = here[here["breakdown"] == "Ethnicity"]
recorded = by_group[~by_group["category"].isin(UNRECORDED)].sort_values("category")
unrecorded = by_group[by_group["category"].isin(UNRECORDED)]
left, right = st.columns(2)
left.subheader("What share of visits is each group?")
left.plotly_chart(
    charts.shares(
        [*recorded["category"], *unrecorded["category"]],
        [*recorded["share"], *unrecorded["share"]],
        UNRECORDED,
    ),
    config=CONFIG,
    key="groups",
)
left.caption(f"{by_group['attendances'].iloc[0]:,.0f} attendances. Grey: no ethnic group recorded.")
right.subheader("How often is ethnic group not recorded?")
right.markdown(unrecorded_sentence(missing, area))
right.plotly_chart(
    charts.unrecorded(missing, area),
    config=CONFIG,
    key="missing",
)
right.caption(
    "Counts visits marked Not Stated or Unknown. A higher figure means less complete records, not "
    "worse care. Blue is the area you picked."
)

st.header("Why do people go to A&E?")
st.markdown("The main problem recorded for each visit, as a share of all visits.")
complaints = here[here["breakdown"] == "Chief Complaint"]
known = complaints[complaints["category"] != "Unknown"].sort_values("share", ascending=False)
unknown = complaints[complaints["category"] == "Unknown"]
st.plotly_chart(
    charts.shares(
        [*known["category"], *unknown["category"]],
        [*known["share"], *unknown["share"]],
        {"Unknown"},
    ),
    config=CONFIG,
    key="complaints",
)
st.info(
    "NHS England publishes ethnic group and reason for attending as separate tables. They cannot "
    "be combined, so this page cannot say what brings any ethnic group to A&E."
)
st.divider()
st.caption(
    "Source: NHS England, Emergency Care Data Set supplementary analysis, finalised monthly files. "
    "Official statistics in development. The April 2026 file is published as finalised, but its "
    "sheets are labelled provisional. Ethnic group names are the source's own and are broader than "
    "the census groups, so the two are not compared. Open Government Licence v3.0."
)
