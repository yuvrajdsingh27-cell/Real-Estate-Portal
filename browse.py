import math

import streamlit as st

from utils.data import FURNISHING, POSTED_BY, PROPERTY_TYPES, STATUSES, get_listings
from utils.ui import card_grid

PAGE_SIZE = 12
FILTER_PREFIX = "f_"

df = get_listings()


def keep_valid(key: str, options: list) -> None:
    """Drop stored selections that are no longer offered (e.g. after switching Buy/Rent)."""
    if key in st.session_state:
        st.session_state[key] = [v for v in st.session_state[key] if v in options]


def clamp_range(key: str, lo: int, hi: int) -> None:
    if key in st.session_state:
        a, b = st.session_state[key]
        if a < lo or b > hi or a > hi or b < lo:
            st.session_state[key] = (max(lo, min(a, hi)), min(hi, max(b, lo)))


def reset_filters() -> None:
    for key in list(st.session_state.keys()):
        if str(key).startswith(FILTER_PREFIX):
            del st.session_state[key]


# --------------------------------------------------------------------------- sidebar filters
with st.sidebar:
    st.header("Filters")
    mode = st.radio("I want to", ["Buy", "Rent"], horizontal=True, key="f_mode")
    ltype = "Sale" if mode == "Buy" else "Rent"
    data = df[df["listing_type"] == ltype]

    cities = sorted(df["city"].unique())
    keep_valid("f_city", cities)
    sel_cities = st.multiselect("City", cities, key="f_city", placeholder="All cities")

    pool = data[data["city"].isin(sel_cities)] if sel_cities else data
    localities = sorted(pool["locality"].unique())
    keep_valid("f_locality", localities)
    sel_localities = st.multiselect("Locality", localities, key="f_locality", placeholder="All localities")

    types = [t for t in PROPERTY_TYPES if t in set(data["property_type"])]
    keep_valid("f_types", types)
    sel_types = st.multiselect("Property type", types, key="f_types", placeholder="All types")

    sel_bhk = st.multiselect("Bedrooms", ["1 BHK", "2 BHK", "3 BHK", "4 BHK", "5+ BHK"],
                             key="f_bhk", placeholder="Any")

    if ltype == "Sale":
        unit, unit_label = 1e5, "₹ lakh"
    else:
        unit, unit_label = 1e3, "₹ thousand per month"
    p_lo = int(math.floor(data["price"].min() / unit)) if len(data) else 0
    p_hi = int(math.ceil(data["price"].max() / unit)) if len(data) else 1
    p_hi = max(p_hi, p_lo + 1)
    price_key = f"f_price_{ltype}"
    clamp_range(price_key, p_lo, p_hi)
    price_range = st.slider(f"Budget ({unit_label})", p_lo, p_hi, (p_lo, p_hi), key=price_key)

    a_lo = int(math.floor(data["area_sqft"].min() / 50) * 50) if len(data) else 0
    a_hi = int(math.ceil(data["area_sqft"].max() / 50) * 50) if len(data) else 50
    a_hi = max(a_hi, a_lo + 50)
    area_key = f"f_area_{ltype}"
    clamp_range(area_key, a_lo, a_hi)
    area_range = st.slider("Area (sq ft)", a_lo, a_hi, (a_lo, a_hi), step=50, key=area_key)

    sel_furnishing = st.multiselect("Furnishing", FURNISHING, key="f_furnishing", placeholder="Any")
    sel_status = (st.multiselect("Possession", STATUSES, key="f_status", placeholder="Any")
                  if ltype == "Sale" else [])
    sel_posted = st.multiselect("Posted by", POSTED_BY, key="f_posted", placeholder="Anyone")
    verified_only = st.checkbox("Verified listings only", key="f_verified")

    st.button("Reset filters", on_click=reset_filters)

# --------------------------------------------------------------------------- search + sort
st.title("🔎 Browse Properties")
c1, c2 = st.columns([3, 1.3])
query = c1.text_input("Search", key="f_query",
                      placeholder="Search by locality, city, amenity or keyword")
sort_options = ["Newest first", "Price: low to high", "Price: high to low", "Area: largest first"]
if ltype == "Sale":
    sort_options.append("Price per sq ft: lowest first")
sort_by = c2.selectbox("Sort by", sort_options)

# --------------------------------------------------------------------------- apply filters
res = data
if sel_cities:
    res = res[res["city"].isin(sel_cities)]
if sel_localities:
    res = res[res["locality"].isin(sel_localities)]
if sel_types:
    res = res[res["property_type"].isin(sel_types)]
if sel_bhk:
    wanted = [int(b[0]) for b in sel_bhk if not b.startswith("5+")]
    mask = res["bhk"].isin(wanted)
    if any(b.startswith("5+") for b in sel_bhk):
        mask = mask | (res["bhk"] >= 5)
    res = res[mask]
res = res[res["price"].between(price_range[0] * unit, price_range[1] * unit)]
res = res[res["area_sqft"].between(area_range[0], area_range[1])]
if sel_furnishing:
    res = res[res["furnishing"].isin(sel_furnishing)]
if sel_status:
    res = res[res["status"].isin(sel_status)]
if sel_posted:
    res = res[res["posted_by"].isin(sel_posted)]
if verified_only:
    res = res[res["verified"]]
if query.strip():
    haystack = (res["title"] + " " + res["locality"] + " " + res["city"] + " "
                + res["property_type"] + " " + res["amenities"] + " " + res["description"]).str.lower()
    for word in query.lower().split():
        res = res[haystack.loc[res.index].str.contains(word, regex=False)]

sorters = {
    "Newest first": ("posted_on", False),
    "Price: low to high": ("price", True),
    "Price: high to low": ("price", False),
    "Area: largest first": ("area_sqft", False),
    "Price per sq ft: lowest first": ("price_per_sqft", True),
}
col, ascending = sorters[sort_by]
res = res.sort_values(col, ascending=ascending, na_position="last")

# --------------------------------------------------------------------------- results
if res.empty:
    st.info("No properties match your filters. Try widening the budget or clearing a few filters.")
    st.stop()

n_pages = math.ceil(len(res) / PAGE_SIZE)
h1, h2, h3 = st.columns([3, 1, 1], vertical_alignment="bottom")
h1.markdown(f"**{len(res)}** propert{'y' if len(res) == 1 else 'ies'} for {mode.lower()}")
export = res.drop(columns=["price_per_sqft"]).to_csv(index=False).encode("utf-8")
h2.download_button("⬇ Download CSV", export, file_name="properties.csv", mime="text/csv")
page_no = h3.number_input("Page", min_value=1, max_value=n_pages, value=1, step=1) if n_pages > 1 else 1

start = (page_no - 1) * PAGE_SIZE
card_grid(res.iloc[start:start + PAGE_SIZE], key_prefix="browse")

if n_pages > 1:
    st.caption(f"Page {page_no} of {n_pages}")
