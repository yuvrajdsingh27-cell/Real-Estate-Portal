from datetime import date

import streamlit as st

from utils.data import (
    AMENITIES,
    CITY_CENTRES,
    FACING,
    FURNISHING,
    POSTED_BY,
    PROPERTY_TYPES,
    RESIDENTIAL_TYPES,
    STATUSES,
    default_coordinates,
    delete_listing,
    format_inr,
    get_listing,
    get_listings,
    load_enquiries,
    new_listing_id,
    save_listing,
    save_upload,
)
from utils.ui import property_card

st.title("➕ Post Your Property")
tab_post, tab_mine = st.tabs(["Post a property", "My listings & enquiries"])

# --------------------------------------------------------------------------- post form
with tab_post:
    st.caption("Fields marked * are required. Your listing goes live as soon as you publish it.")
    c1, c2 = st.columns(2)
    listing_type = c1.radio("Listing for *", ["Sale", "Rent"], horizontal=True)
    type_options = PROPERTY_TYPES if listing_type == "Sale" else [t for t in PROPERTY_TYPES if t != "Plot"]
    ptype = c2.selectbox("Property type *", type_options)
    residential = ptype in RESIDENTIAL_TYPES
    is_plot = ptype == "Plot"

    with st.form("post_form"):
        title = st.text_input("Listing title *", max_chars=80,
                              placeholder="e.g. Spacious 2 BHK near the metro station")
        c1, c2 = st.columns(2)
        city = c1.selectbox("City *", sorted(CITY_CENTRES))
        locality = c2.text_input("Locality / area *", max_chars=60, placeholder="e.g. Andheri West")

        c1, c2, c3 = st.columns(3)
        bhk = c1.selectbox("Bedrooms (BHK) *", [1, 2, 3, 4, 5], index=1) if residential else 0
        baths = 0 if is_plot else c2.number_input("Bathrooms", min_value=0, max_value=10,
                                                  value=2 if residential else 1)
        area = c3.number_input("Area (sq ft) *", min_value=50, max_value=200000, value=1000, step=50)

        if listing_type == "Sale":
            price = st.number_input("Expected price (₹) *", min_value=100000, max_value=10_000_000_000,
                                    value=7_500_000, step=100_000, key="post_price_sale",
                                    help="Enter the full amount, e.g. 7500000 for ₹75 lakh.")
        else:
            price = st.number_input("Monthly rent (₹) *", min_value=1000, max_value=10_000_000,
                                    value=25_000, step=500, key="post_price_rent")

        c1, c2, c3 = st.columns(3)
        furnishing = "Unfurnished" if is_plot else c1.selectbox("Furnishing", FURNISHING, index=1)
        if listing_type == "Sale" and not is_plot:
            status = c2.selectbox("Possession", STATUSES)
        else:
            status = "Ready to Move"
        age = 0 if is_plot else c3.number_input("Age of property (years)", min_value=0, max_value=100, value=0)

        c1, c2, c3 = st.columns(3)
        floor = "" if is_plot else c1.text_input("Floor", placeholder="e.g. 5 of 12")
        facing = c2.selectbox("Facing", FACING)
        parking = 0 if is_plot else c3.number_input("Parking spots", min_value=0, max_value=20, value=1)

        amenities = st.multiselect("Amenities", AMENITIES)
        description = st.text_area("Description", max_chars=1000,
                                   placeholder="Highlight what makes the property special: views, "
                                               "nearby schools and transport, recent renovations…")
        photo = st.file_uploader("Photo (optional)", type=["jpg", "jpeg", "png", "webp"])

        with st.expander("Exact location on the map (optional)"):
            st.caption("Leave blank and the pin is placed near the city centre.")
            l1, l2 = st.columns(2)
            lat = l1.number_input("Latitude", value=None, min_value=-90.0, max_value=90.0, format="%.6f")
            lon = l2.number_input("Longitude", value=None, min_value=-180.0, max_value=180.0, format="%.6f")

        st.markdown("**Your details**")
        c1, c2 = st.columns(2)
        contact_name = c1.text_input("Your name *", max_chars=60)
        posted_by = c2.radio("You are", POSTED_BY, horizontal=True)
        confirm = st.checkbox("I confirm these details are accurate and I'm allowed to list this property *")

        submitted = st.form_submit_button("Publish listing", type="primary")

    if submitted:
        errors = []
        if len(title.strip()) < 5:
            errors.append("Please add a listing title (at least 5 characters).")
        if not locality.strip():
            errors.append("Please enter the locality or area.")
        if not contact_name.strip():
            errors.append("Please enter your name.")
        if not confirm:
            errors.append("Please confirm the listing details.")
        if (lat is None) != (lon is None):
            errors.append("Enter both latitude and longitude, or leave both blank.")

        if errors:
            for e in errors:
                st.error(e)
        else:
            pid = new_listing_id()
            if lat is None:
                lat, lon = default_coordinates(city)
            image = save_upload(photo, pid) if photo is not None else ""
            record = {
                "id": pid,
                "title": title.strip(),
                "listing_type": listing_type,
                "property_type": ptype,
                "city": city,
                "locality": locality.strip(),
                "bhk": int(bhk),
                "bathrooms": int(baths),
                "area_sqft": int(area),
                "price": int(price),
                "furnishing": furnishing,
                "status": status,
                "age_years": int(age),
                "floor": floor.strip(),
                "facing": facing,
                "parking": int(parking),
                "amenities": "|".join(amenities),
                "latitude": round(float(lat), 6),
                "longitude": round(float(lon), 6),
                "posted_on": date.today().isoformat(),
                "posted_by": posted_by,
                "contact_name": contact_name.strip(),
                "verified": False,
                "description": description.strip(),
                "image": image,
            }
            if save_listing(record):
                st.session_state.my_listings.append(pid)
                suffix = "/month" if listing_type == "Rent" else ""
                st.success(f"🎉 Your listing is live at {format_inr(price)}{suffix}! "
                           "It now appears in Browse, the map and market insights.")
                preview = get_listing(pid)
                if preview is not None:
                    col, _ = st.columns([1, 2])
                    with col:
                        property_card(preview, key_prefix="preview")
            else:
                st.error("Sorry, the listing could not be saved. Please try again.")

# --------------------------------------------------------------------------- my listings
with tab_mine:
    df = get_listings()
    mine = df[df["id"].isin(st.session_state.my_listings)]
    if mine.empty:
        st.info("Listings you post in this session will appear here, along with any enquiries they receive.")
    else:
        st.subheader("Your listings")
        for _, row in mine.iterrows():
            with st.container(border=True):
                a, b, c = st.columns([4, 1.5, 1], vertical_alignment="center")
                a.markdown(f"**{row['title']}**  \n{row['locality']}, {row['city']} · ID {row['id']}")
                suffix = "/month" if row["listing_type"] == "Rent" else ""
                b.markdown(f"**{format_inr(row['price'])}{suffix}**")
                if c.button("Delete", key=f"del_{row['id']}"):
                    delete_listing(row["id"])
                    st.session_state.my_listings.remove(row["id"])
                    if row["id"] in st.session_state.shortlist:
                        st.session_state.shortlist.remove(row["id"])
                    st.rerun()

        st.subheader("Enquiries received")
        enquiries = load_enquiries()
        enquiries = enquiries[enquiries["property_id"].isin(st.session_state.my_listings)]
        if enquiries.empty:
            st.caption("No enquiries yet.")
        else:
            st.dataframe(enquiries.sort_values("submitted_at", ascending=False), hide_index=True)
