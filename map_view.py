import html

import pandas as pd
import pydeck as pdk
import streamlit as st

from utils.data import PROPERTY_TYPES, area_text, config_text, get_listings, price_text
from utils.ui import LISTING_COLORS, show_details


def hex_to_rgba(hex_color: str, alpha: int = 210) -> list[int]:
    h = hex_color.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [alpha]


df = get_listings().dropna(subset=["latitude", "longitude"])

st.title("🗺️ Map View")
st.caption("Hover over a pin to see the listing; pick one below the map to open its details.")

c1, c2, c3 = st.columns([1.2, 2, 2])
mode = c1.radio("Show", ["All", "Buy", "Rent"], horizontal=True)
sel_cities = c2.multiselect("City", sorted(df["city"].unique()), placeholder="All cities")
sel_types = c3.multiselect("Property type", PROPERTY_TYPES, placeholder="All types")

res = df
if mode != "All":
    res = res[res["listing_type"] == ("Sale" if mode == "Buy" else "Rent")]
if sel_cities:
    res = res[res["city"].isin(sel_cities)]
if sel_types:
    res = res[res["property_type"].isin(sel_types)]

if res.empty:
    st.info("No listings match these filters.")
    st.stop()

points = pd.DataFrame({
    "latitude": res["latitude"],
    "longitude": res["longitude"],
    # Escaped because the tooltip renders HTML and titles can come from visitors.
    "title": res["title"].map(html.escape),
    "place": (res["locality"] + ", " + res["city"]).map(html.escape),
    "price_label": res.apply(price_text, axis=1),
    "details": res.apply(lambda r: f"{config_text(r)} · {area_text(r['area_sqft'])}", axis=1).map(html.escape),
    "color": res["listing_type"].map(lambda t: hex_to_rgba(LISTING_COLORS[t])),
})

single_city = res["city"].nunique() == 1
view = pdk.ViewState(
    latitude=float(points["latitude"].mean()),
    longitude=float(points["longitude"].mean()),
    zoom=10.5 if single_city else 4.2,
    pitch=0,
)
layer = pdk.Layer(
    "ScatterplotLayer",
    data=points,
    get_position="[longitude, latitude]",
    get_fill_color="color",
    get_radius=250,
    radius_min_pixels=6,
    radius_max_pixels=16,
    stroked=True,
    get_line_color=[255, 255, 255],
    line_width_min_pixels=2,
    pickable=True,
)
tooltip = {
    "html": "<b>{title}</b><br/>{price_label}<br/>{details}<br/><span style='opacity:.8'>{place}</span>",
    "style": {"backgroundColor": "#0F172A", "color": "white", "fontSize": "13px", "padding": "8px 10px"},
}
# map_style=None lets Streamlit use its built-in basemap (no Mapbox token needed).
st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view, tooltip=tooltip, map_style=None))

st.markdown(
    f'<span class="re-dot" style="background:{LISTING_COLORS["Sale"]}; margin-left:0"></span>For sale'
    f'<span class="re-dot" style="background:{LISTING_COLORS["Rent"]}"></span>For rent'
    f'&nbsp;&nbsp;·&nbsp;&nbsp;{len(res)} listings shown',
    unsafe_allow_html=True,
)

st.subheader("Listings on the map")
table = pd.DataFrame({
    "ID": res["id"],
    "Title": res["title"],
    "Price": res.apply(price_text, axis=1),
    "Type": res["listing_type"].map({"Sale": "For sale", "Rent": "For rent"}),
    "Locality": res["locality"],
    "City": res["city"],
    "Area (sq ft)": res["area_sqft"],
})
st.dataframe(table, hide_index=True)

labels = dict(zip(res["id"], res["title"] + " · " + table["Price"] + " (" + res["id"] + ")"))
o1, o2 = st.columns([4, 1], vertical_alignment="bottom")
chosen = o1.selectbox("Open a listing", list(labels), format_func=labels.get)
if o2.button("View details", type="primary"):
    show_details(chosen)
