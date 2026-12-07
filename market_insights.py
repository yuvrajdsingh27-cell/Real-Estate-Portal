import altair as alt
import pandas as pd
import streamlit as st

from utils.data import RESIDENTIAL_TYPES, format_inr, get_listings, indian_number
from utils.ui import LISTING_COLORS

BAR_COLOR = "#257de0"
GRID = dict(grid=True, gridOpacity=0.35, domain=False, tickSize=0)

st.title("📊 Market Insights")
st.caption("Live figures from the listings currently on the portal.")

df = get_listings()
sel_cities = st.multiselect("Cities", sorted(df["city"].unique()), placeholder="All cities")
if sel_cities:
    df = df[df["city"].isin(sel_cities)]
if df.empty:
    st.info("No listings for this selection.")
    st.stop()

homes_sale = df[(df["listing_type"] == "Sale") & df["property_type"].isin(RESIDENTIAL_TYPES) & (df["area_sqft"] > 0)]
homes_rent = df[(df["listing_type"] == "Rent") & df["property_type"].isin(RESIDENTIAL_TYPES)]

m1, m2, m3, m4 = st.columns(4)
m1.metric("Listings", len(df))
m2.metric("Median home price", format_inr(homes_sale["price"].median()) if len(homes_sale) else "—")
m3.metric("Median price per sq ft",
          f"₹{indian_number(homes_sale['price_per_sqft'].median())}" if len(homes_sale) else "—")
two_bhk = homes_rent[homes_rent["bhk"] == 2]
m4.metric("Median 2 BHK rent", f"{format_inr(two_bhk['price'].median())}/mo" if len(two_bhk) else "—")

tab_city, tab_local, tab_rent, tab_supply = st.tabs(
    ["Price per sq ft by city", "Localities", "Rents", "Supply mix"])

# --------------------------------------------------------------------------- price per sq ft by city
with tab_city:
    if homes_sale.empty:
        st.info("No homes for sale in this selection.")
    else:
        by_city = (homes_sale.groupby("city")
                   .agg(median_psf=("price_per_sqft", "median"), listings=("id", "count"),
                        median_price=("price", "median"))
                   .reset_index())
        by_city["psf_label"] = by_city["median_psf"].map(lambda v: f"₹{indian_number(v)}")
        by_city["price_label"] = by_city["median_price"].map(format_inr)
        base = alt.Chart(by_city).encode(
            y=alt.Y("city:N", sort="-x", title=None, axis=alt.Axis(domain=False, ticks=False)),
            x=alt.X("median_psf:Q", title="Median price per sq ft (₹)", axis=alt.Axis(**GRID)),
        )
        bars = base.mark_bar(color=BAR_COLOR, cornerRadiusEnd=4, height=18).encode(
            tooltip=[alt.Tooltip("city:N", title="City"),
                     alt.Tooltip("psf_label:N", title="Median ₹/sq ft"),
                     alt.Tooltip("price_label:N", title="Median home price"),
                     alt.Tooltip("listings:Q", title="Homes for sale")])
        labels = base.mark_text(align="left", dx=6, color="#334155", fontSize=12).encode(text="psf_label:N")
        st.altair_chart((bars + labels).properties(height=max(160, 34 * len(by_city))))
        st.caption("Homes for sale only (apartments, houses and villas).")

# --------------------------------------------------------------------------- localities
with tab_local:
    if homes_sale.empty:
        st.info("No homes for sale in this selection.")
    else:
        loc = (homes_sale.groupby(["locality", "city"])
               .agg(median_psf=("price_per_sqft", "median"), listings=("id", "count"))
               .reset_index())
        loc["name"] = loc["locality"] + ", " + loc["city"]
        loc["psf_label"] = loc["median_psf"].map(lambda v: f"₹{indian_number(v)}")
        n = min(8, len(loc))

        def locality_chart(data: pd.DataFrame, order: str) -> alt.Chart:
            enc = alt.Chart(data).encode(
                y=alt.Y("name:N", sort=order, title=None, axis=alt.Axis(domain=False, ticks=False)),
                x=alt.X("median_psf:Q", title="Median ₹ per sq ft", axis=alt.Axis(**GRID)),
            )
            bars = enc.mark_bar(color=BAR_COLOR, cornerRadiusEnd=4, height=16).encode(
                tooltip=[alt.Tooltip("name:N", title="Locality"),
                         alt.Tooltip("psf_label:N", title="Median ₹/sq ft"),
                         alt.Tooltip("listings:Q", title="Homes for sale")])
            text = enc.mark_text(align="left", dx=6, color="#334155", fontSize=12).encode(text="psf_label:N")
            return (bars + text).properties(height=34 * len(data))

        left, right = st.columns(2)
        with left:
            st.markdown(f"**Priciest {n} localities**")
            st.altair_chart(locality_chart(loc.nlargest(n, "median_psf"), "-x"))
        with right:
            st.markdown(f"**Most affordable {n} localities**")
            st.altair_chart(locality_chart(loc.nsmallest(n, "median_psf"), "x"))

# --------------------------------------------------------------------------- rents
with tab_rent:
    if homes_rent.empty:
        st.info("No homes for rent in this selection.")
    else:
        rent = (homes_rent.assign(bhk_label=homes_rent["bhk"].map(lambda b: f"{b} BHK" if b < 5 else "5+ BHK"))
                .groupby(["city", "bhk_label"])
                .agg(median_rent=("price", "median"), listings=("id", "count"))
                .reset_index())
        rent["rent_label"] = rent["median_rent"].map(format_inr)
        threshold = float(rent["median_rent"].quantile(0.6))  # plain float so the Vega expression stays valid
        base = alt.Chart(rent).encode(
            x=alt.X("bhk_label:O", title=None, axis=alt.Axis(orient="top", labelAngle=0, domain=False, ticks=False)),
            y=alt.Y("city:N", title=None, axis=alt.Axis(domain=False, ticks=False)),
        )
        cells = base.mark_rect(stroke="#ffffff", strokeWidth=2, cornerRadius=4).encode(
            color=alt.Color("median_rent:Q", scale=alt.Scale(scheme="blues"),
                            legend=alt.Legend(title="Median rent (₹/month)", format="~s", orient="bottom")),
            tooltip=[alt.Tooltip("city:N", title="City"), alt.Tooltip("bhk_label:O", title="Size"),
                     alt.Tooltip("rent_label:N", title="Median rent / month"),
                     alt.Tooltip("listings:Q", title="Listings")])
        text = base.mark_text(fontSize=12).encode(
            text="rent_label:N",
            color=alt.condition(alt.datum.median_rent > threshold, alt.value("#ffffff"), alt.value("#0F172A")))
        st.altair_chart((cells + text).properties(height=max(140, 40 * rent["city"].nunique())))
        st.caption("Median monthly rent for apartments, houses and villas. Blank cells have no listings yet.")

# --------------------------------------------------------------------------- supply
with tab_supply:
    supply = (df.groupby(["city", "listing_type"]).size().reset_index(name="listings"))
    supply["kind"] = supply["listing_type"].map({"Sale": "For sale", "Rent": "For rent"})
    totals = supply.groupby("city")["listings"].sum().sort_values(ascending=False).index.tolist()
    supply_chart = (
        alt.Chart(supply)
        .mark_bar(height=18, stroke="#ffffff", strokeWidth=2)
        .encode(
            y=alt.Y("city:N", sort=totals, title=None, axis=alt.Axis(domain=False, ticks=False)),
            x=alt.X("listings:Q", title="Listings", stack=True, axis=alt.Axis(**GRID, tickMinStep=1)),
            color=alt.Color("kind:N",
                            scale=alt.Scale(domain=["For sale", "For rent"],
                                            range=[LISTING_COLORS["Sale"], LISTING_COLORS["Rent"]]),
                            legend=alt.Legend(title=None, orient="top")),
            order=alt.Order("kind:N", sort="descending"),
            tooltip=[alt.Tooltip("city:N", title="City"), alt.Tooltip("kind:N", title="Listing"),
                     alt.Tooltip("listings:Q", title="Listings")],
        )
        .properties(height=max(160, 34 * len(totals)))
    )
    left, right = st.columns([1.3, 1])
    with left:
        st.markdown("**Listings by city**")
        st.altair_chart(supply_chart)
    with right:
        st.markdown("**Listings by property type**")
        mix = df["property_type"].value_counts().rename_axis("Property type").reset_index(name="Listings")
        mix_chart = (
            alt.Chart(mix)
            .mark_bar(color=BAR_COLOR, cornerRadiusEnd=4, height=18)
            .encode(
                y=alt.Y("Property type:N", sort="-x", title=None, axis=alt.Axis(domain=False, ticks=False)),
                x=alt.X("Listings:Q", axis=alt.Axis(**GRID, tickMinStep=1)),
                tooltip=["Property type:N", "Listings:Q"],
            )
            .properties(height=max(160, 34 * len(mix)))
        )
        st.altair_chart(mix_chart)

with st.expander("See the numbers as a table"):
    summary = (df.groupby(["city", "listing_type"])
               .agg(listings=("id", "count"), median_price=("price", "median"))
               .reset_index())
    summary["median_price"] = summary.apply(
        lambda r: format_inr(r["median_price"]) + ("/month" if r["listing_type"] == "Rent" else ""), axis=1)
    summary.columns = ["City", "Listing type", "Listings", "Median price"]
    st.dataframe(summary, hide_index=True)
