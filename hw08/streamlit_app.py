"""Wildcat Capital Insights: entry point. Page config, load the data once (cached), shared sidebar, navigation."""

import streamlit as st

from wildcat.data import build_monthly, client_snapshots, load_tables

st.set_page_config(page_title="Wildcat Capital Insights", page_icon=":material/insights:", layout="wide")


@st.cache_data(show_spinner="Loading Wildcat Capital data…")
def get_tables():
    """Read the six CSVs once; later reruns and other sessions reuse the cached result."""
    return load_tables()


@st.cache_data(show_spinner=False)
def get_monthly():
    """The month x client tier x advisor table (4,500 rows), built once from the cached tables."""
    return build_monthly(get_tables())


@st.cache_data(show_spinner=False)
def get_client_snapshots():
    """The client x month table for the explorers, built once from the cached tables."""
    return client_snapshots(get_tables())


# Pages read the data from session state; they never re-read the raw CSVs.
monthly = get_monthly()
st.session_state["monthly"] = monthly
st.session_state["clients"] = get_client_snapshots()

pages = st.navigation([
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon=":material/groups:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon=":material/person_search:"),
    st.Page("app_pages/about.py", title="About", icon=":material/info:"),
])

# ---- Shared sidebar filters: rendered on every page, stored in st.session_state by key= ----
# Because these widgets live in the entry point, they exist on every page, so a choice made on one
# page is still set on the next.
years = sorted(monthly["year"].unique().tolist())
tiers = sorted(monthly["client_tier"].unique().tolist())
regions = sorted(monthly["region"].unique().tolist())

with st.sidebar:
    st.header("Filters")
    st.caption("These apply to every page.")
    st.selectbox("Year", years, index=len(years) - 1, key="year",
                 help="One year at a time: balances such as Ending AUM are read on the year's last month.")
    st.multiselect("Client tier", tiers, default=tiers, key="tiers")
    st.multiselect("Region", regions, default=regions, key="regions",
                   help="The region of the advisor on each record.")
    st.caption("Synthetic Wildcat Capital data · MIS3060 HW8")

pages.run()
