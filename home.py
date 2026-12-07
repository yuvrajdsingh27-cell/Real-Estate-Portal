import streamlit as st

from utils.data import PROPERTY_TYPES, get_listings
from utils.ui import card_grid

df = get_listings()
cities = sorted(df["city"].unique())

st.markdown(
    """
    <div class="re-hero">
      <h1>Find a place you'll love to call home</h1>
      <p>Buy, rent or list apartments, villas, plots and commercial spaces across India's top cities.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


def go_to_browse(mode: str, city: str | None, ptype: str | None, query: str) -> None:
    """Pre-fill the Browse page filters, then open it."""
    st.session_state["f_mode"] = mode
    st.session_state["f_city"] = [city] if city else []
    st.session_state["f_types"] = [ptype] if ptype else []
    st.session_state["f_query"] = query
    st.switch_page("views/browse.py")


# ---- quick search
with st.container(border=True):
    st.markdown("##### 🔎 Quick search")
    c1, c2, c3, c4, c5 = st.columns([1.1, 1.4, 1.4, 2.2, 0.9], vertical_alignment="bottom")
    mode = c1.radio("I want to", ["Buy", "Rent"], horizontal=True, key="home_mode")
    city = c2.selectbox("City", ["Any city"] + cities, key="home_city")
    ptype = c3.selectbox("Property type", ["Any type"] + PROPERTY_TYPES, key="home_type")
    query = c4.text_input("Keyword", placeholder="Locality, amenity, e.g. 'Powai' or 'pool'", key="home_query")
    if c5.button("Search", type="primary"):
        go_to_browse(mode, None if city == "Any city" else city, None if ptype == "Any type" else ptype, query)

# ---- headline numbers
m1, m2, m3, m4 = st.columns(4)
m1.metric("Active listings", len(df))
m2.metric("For sale", int((df["listing_type"] == "Sale").sum()))
m3.metric("For rent", int((df["listing_type"] == "Rent").sum()))
m4.metric("Cities", df["city"].nunique())

# ---- popular cities
st.subheader("Popular cities")
counts = df["city"].value_counts()
city_cols = st.columns(5)
for i, (name, n) in enumerate(counts.items()):
    if city_cols[i % 5].button(f"{name} · {n}", key=f"city_{name}"):
        go_to_browse("Buy", name, None, "")

# ---- newest listings
st.subheader("Fresh listings")
newest = df.sort_values("posted_on", ascending=False, na_position="last").head(6)
card_grid(newest, key_prefix="home")

# ---- tools
st.subheader("More ways to use the portal")
t1, t2, t3 = st.columns(3)
with t1.container(border=True):
    st.markdown("**➕ List your property**")
    st.caption("Post a sale or rental listing in under two minutes and receive enquiries.")
    st.page_link("views/post_property.py", label="Post a property", icon="➕")
with t2.container(border=True):
    st.markdown("**🧮 Plan your home loan**")
    st.caption("Work out your EMI, total interest and a year-by-year repayment plan.")
    st.page_link("views/emi_calculator.py", label="Open EMI calculator", icon="🧮")
with t3.container(border=True):
    st.markdown("**📊 Know the market**")
    st.caption("Compare price per sq ft, rents and supply across cities and localities.")
    st.page_link("views/market_insights.py", label="See market insights", icon="📊")

st.divider()
st.caption("Demo portal · listings shown are sample data for illustration.")
