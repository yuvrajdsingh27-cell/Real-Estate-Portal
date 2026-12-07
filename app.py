"""Real Estate Portal - Streamlit entry point.

Run locally with:  streamlit run app.py
"""
import streamlit as st

from utils.data import init_session
from utils.ui import inject_css

st.set_page_config(
    page_title="Real Estate Portal",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session()
inject_css()

pages = {
    "Explore": [
        st.Page("views/home.py", title="Home", icon="🏠", default=True),
        st.Page("views/browse.py", title="Browse Properties", icon="🔎"),
        st.Page("views/map_view.py", title="Map View", icon="🗺️"),
        st.Page("views/shortlist.py", title="My Shortlist", icon="❤️"),
    ],
    "Sell or Rent Out": [
        st.Page("views/post_property.py", title="Post Property", icon="➕"),
    ],
    "Tools": [
        st.Page("views/emi_calculator.py", title="EMI Calculator", icon="🧮"),
        st.Page("views/market_insights.py", title="Market Insights", icon="📊"),
    ],
}

page = st.navigation(pages)

with st.sidebar:
    st.caption(f"♥ {len(st.session_state.shortlist)} saved properties")

page.run()
