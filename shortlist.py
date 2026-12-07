import pandas as pd
import streamlit as st

from utils.data import area_text, config_text, format_inr, get_listings, indian_number, price_text
from utils.ui import card_grid

st.title("❤️ My Shortlist")

df = get_listings()
ids = [pid for pid in st.session_state.shortlist if pid in set(df["id"])]
saved = df.set_index("id").loc[ids].reset_index() if ids else df.iloc[0:0]

if saved.empty:
    st.info("Your shortlist is empty. Tap **♡ Save** on any property to keep it here.")
    st.page_link("views/browse.py", label="Browse properties", icon="🔎")
    st.stop()

st.caption("Saved properties are kept for this browser session.")
card_grid(saved, key_prefix="shortlist")

# --------------------------------------------------------------------------- comparison
st.subheader("Compare side by side")


def per_sqft(row) -> str:
    if row["listing_type"] == "Sale" and row["area_sqft"] > 0:
        return f"₹{indian_number(row['price'] / row['area_sqft'])}"
    return "—"


compare = pd.DataFrame({
    f"{row['title'][:38]} ({row['id']})": {
        "Price": price_text(row),
        "Listing": "For sale" if row["listing_type"] == "Sale" else "For rent",
        "Configuration": config_text(row),
        "Area": area_text(row["area_sqft"]),
        "Price per sq ft": per_sqft(row),
        "Location": f"{row['locality']}, {row['city']}",
        "Furnishing": row["furnishing"] if row["property_type"] != "Plot" else "—",
        "Status": row["status"],
        "Bathrooms": str(int(row["bathrooms"])) if int(row["bathrooms"]) else "—",
        "Parking": str(int(row["parking"])) if int(row["parking"]) else "None",
        "Floor": row["floor"] or "—",
        "Facing": row["facing"] or "—",
        "Verified": "Yes" if row["verified"] else "No",
        "Amenities": ", ".join(a for a in row["amenities"].split("|") if a) or "—",
    }
    for _, row in saved.iterrows()
})
st.dataframe(compare)

sale = saved[saved["listing_type"] == "Sale"]
if len(sale) >= 2:
    cheapest = sale.loc[sale["price"].idxmin()]
    st.caption(f"Lowest-priced saved home for sale: **{cheapest['title']}** at {format_inr(cheapest['price'])}.")

c1, c2, _ = st.columns([1, 1, 3])
c1.download_button("⬇ Download shortlist", saved.drop(columns=["price_per_sqft"]).to_csv(index=False).encode("utf-8"),
                   file_name="my_shortlist.csv", mime="text/csv")
if c2.button("Clear shortlist"):
    st.session_state.shortlist = []
    st.rerun()
