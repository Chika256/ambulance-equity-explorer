"""Ambulance equity explorer. Run with: streamlit run app.py"""

import streamlit as st

st.set_page_config(page_title="Ambulance equity explorer", page_icon="🚑", layout="wide")
st.navigation(
    [
        st.Page("views/ambulance.py", title="Ambulance services", default=True),
        st.Page("views/a_and_e.py", title="A&E attendances", url_path="a-and-e"),
    ],
    position="top",
).run()
