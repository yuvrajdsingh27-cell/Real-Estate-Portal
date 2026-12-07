"""Reusable UI pieces: styles, property cards and the details dialog."""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from utils.data import (
    ROOT,
    area_text,
    calc_emi,
    config_text,
    format_inr,
    get_listing,
    indian_number,
    now_text,
    price_text,
    save_enquiry,
)

TYPE_ICON = {
    "Apartment": "🏢",
    "Independent House": "🏠",
    "Villa": "🏡",
    "Plot": "🌳",
    "Office Space": "💼",
    "Shop": "🏬",
}
TYPE_BG = {
    "Apartment": "linear-gradient(135deg,#E0F2FE,#BAE6FD)",
    "Independent House": "linear-gradient(135deg,#FEF3C7,#FDE68A)",
    "Villa": "linear-gradient(135deg,#DCFCE7,#BBF7D0)",
    "Plot": "linear-gradient(135deg,#ECFCCB,#D9F99D)",
    "Office Space": "linear-gradient(135deg,#EDE9FE,#DDD6FE)",
    "Shop": "linear-gradient(135deg,#FCE7F3,#FBCFE8)",
}
# Colours shared by the map and the charts: Sale = blue, Rent = orange.
LISTING_COLORS = {"Sale": "#257de0", "Rent": "#f47230"}

CSS = """
<style>
.block-container {padding-top: 2.2rem;}
.re-hero {background: linear-gradient(135deg,#0F766E 0%,#134E4A 100%); color:#fff;
          padding: 2rem 2.2rem; border-radius: 16px; margin-bottom: 1.2rem;}
.re-hero h1 {color:#fff; margin:0 0 .35rem 0; font-size:2.2rem; padding:0;}
.re-hero p {color:#CCFBF1; margin:0; font-size:1.05rem;}
.re-thumb {height:140px; border-radius:12px; display:flex; align-items:center;
           justify-content:center; font-size:3.2rem; margin-bottom:.6rem;}
.re-price {font-size:1.3rem; font-weight:700; color:#0F766E; margin:.2rem 0 0 0;}
.re-title {font-weight:600; font-size:.98rem; margin:.1rem 0; line-height:1.3; min-height:2.6em;}
.re-loc {color:#64748B; font-size:.86rem; margin-bottom:.45rem;}
.re-chip {display:inline-block; background:#F1F5F9; color:#334155; border-radius:999px;
          padding:2px 10px; font-size:.78rem; margin:0 4px 4px 0;}
.re-badge {display:inline-block; border-radius:6px; padding:1px 8px; font-size:.72rem;
           font-weight:600; margin-right:4px;}
.re-sale {background:#DBEAFE; color:#1E40AF;}
.re-rent {background:#FFEDD5; color:#9A3412;}
.re-verified {background:#DCFCE7; color:#166534;}
.re-new {background:#FEF9C3; color:#854D0E;}
.re-dot {display:inline-block; width:10px; height:10px; border-radius:50%; margin:0 4px 0 10px;}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(value) -> str:
    return html.escape(str(value))


def image_source(image: str) -> str | None:
    """Return something st.image can show, or None if there is no usable picture."""
    if not image:
        return None
    if image.startswith(("http://", "https://")):
        return image
    path = ROOT / image
    return str(path) if path.is_file() else None


def badges_html(row) -> str:
    kind = "re-sale" if row["listing_type"] == "Sale" else "re-rent"
    label = "For Sale" if row["listing_type"] == "Sale" else "For Rent"
    out = f'<span class="re-badge {kind}">{label}</span>'
    if row["verified"]:
        out += '<span class="re-badge re-verified">✓ Verified</span>'
    if str(row["id"]).startswith("U"):
        out += '<span class="re-badge re-new">New</span>'
    return out


def chips_html(row) -> str:
    chips = []
    if int(row["bhk"]) > 0:
        chips.append(f"{int(row['bhk'])} BHK")
    chips.append(area_text(row["area_sqft"]))
    if row["property_type"] != "Plot":
        chips.append(row["furnishing"])
    if row["listing_type"] == "Sale" and row["status"] == "Under Construction":
        chips.append("Under construction")
    return "".join(f'<span class="re-chip">{esc(c)}</span>' for c in chips)


def thumbnail(row, height: int = 140) -> None:
    src = image_source(row["image"])
    if src:
        st.image(src)
    else:
        bg = TYPE_BG.get(row["property_type"], "#F1F5F9")
        icon = TYPE_ICON.get(row["property_type"], "🏠")
        st.markdown(
            f'<div class="re-thumb" style="background:{bg}; height:{height}px">{icon}</div>',
            unsafe_allow_html=True,
        )


def toggle_shortlist(pid: str) -> None:
    saved = st.session_state.shortlist
    if pid in saved:
        saved.remove(pid)
    else:
        saved.append(pid)


def property_card(row, key_prefix: str) -> None:
    """A listing card with 'View details' and save buttons."""
    pid = row["id"]
    with st.container(border=True):
        thumbnail(row)
        st.markdown(
            f"{badges_html(row)}"
            f'<p class="re-price">{esc(price_text(row))}</p>'
            f'<div class="re-title">{esc(row["title"])}</div>'
            f'<div class="re-loc">📍 {esc(row["locality"])}, {esc(row["city"])}</div>'
            f"{chips_html(row)}",
            unsafe_allow_html=True,
        )
        left, right = st.columns(2)
        if left.button("View details", key=f"{key_prefix}_view_{pid}", type="primary"):
            show_details(pid)
        saved = pid in st.session_state.shortlist
        right.button(
            "♥ Saved" if saved else "♡ Save",
            key=f"{key_prefix}_save_{pid}",
            on_click=toggle_shortlist,
            args=(pid,),
            help="Remove from shortlist" if saved else "Add to shortlist",
        )


def card_grid(df: pd.DataFrame, key_prefix: str, columns: int = 3) -> None:
    rows = list(df.iterrows())
    for start in range(0, len(rows), columns):
        cols = st.columns(columns)
        for col, (_, row) in zip(cols, rows[start:start + columns]):
            with col:
                property_card(row, key_prefix)


def _fact(label: str, value) -> str:
    return f"**{label}:** {value}  \n"


@st.dialog("Property details", width="large")
def show_details(pid: str) -> None:
    row = get_listing(pid)
    if row is None:
        st.warning("This listing is no longer available.")
        return

    thumbnail(row, height=200)
    st.markdown(badges_html(row), unsafe_allow_html=True)
    st.subheader(row["title"])
    st.caption(f"📍 {row['locality']}, {row['city']} · Listed by {row['posted_by'].lower()} "
               f"{row['contact_name']} · ID {row['id']}")

    m1, m2, m3 = st.columns(3)
    m1.metric("Rent per month" if row["listing_type"] == "Rent" else "Price", format_inr(row["price"]))
    m2.metric("Area", area_text(row["area_sqft"]))
    if row["listing_type"] == "Sale" and row["area_sqft"] > 0:
        m3.metric("Price per sq ft", f"₹{indian_number(row['price'] / row['area_sqft'])}")
    else:
        m3.metric("Configuration", config_text(row))

    if row["description"]:
        st.write(row["description"])

    left, right = st.columns(2)
    facts_left = _fact("Property type", row["property_type"])
    if int(row["bhk"]) > 0:
        facts_left += _fact("Bedrooms", f"{int(row['bhk'])} BHK")
    if int(row["bathrooms"]) > 0:
        facts_left += _fact("Bathrooms", int(row["bathrooms"]))
    if row["property_type"] != "Plot":
        facts_left += _fact("Furnishing", row["furnishing"])
    facts_right = _fact("Status", row["status"])
    if row["status"] == "Ready to Move" and row["property_type"] != "Plot":
        age = int(row["age_years"])
        facts_right += _fact("Age", "New" if age == 0 else f"{age} year{'s' if age != 1 else ''}")
    if row["floor"]:
        facts_right += _fact("Floor", row["floor"])
    if row["facing"]:
        facts_right += _fact("Facing", row["facing"])
    facts_right += _fact("Parking", int(row["parking"]) or "None")
    if pd.notna(row["posted_on"]):
        facts_right += _fact("Posted on", row["posted_on"].strftime("%d %b %Y"))
    left.markdown(facts_left)
    right.markdown(facts_right)

    amenities = [a for a in row["amenities"].split("|") if a]
    if amenities:
        st.markdown("**Amenities**")
        st.markdown("".join(f'<span class="re-chip">{esc(a)}</span>' for a in amenities),
                    unsafe_allow_html=True)

    if pd.notna(row["latitude"]) and pd.notna(row["longitude"]):
        st.map(pd.DataFrame({"lat": [row["latitude"]], "lon": [row["longitude"]]}), zoom=12, height=220)

    if row["listing_type"] == "Sale":
        emi = calc_emi(row["price"] * 0.8, 8.5, 20)
        st.info(f"Estimated EMI: **₹{indian_number(emi)}/month** "
                f"(80% loan at 8.5% for 20 years). Try other numbers in the EMI Calculator.")

    st.markdown(f"#### Contact {row['posted_by'].lower()}")
    with st.form(f"enquiry_{pid}", clear_on_submit=True):
        c1, c2 = st.columns(2)
        name = c1.text_input("Your name *")
        phone = c2.text_input("Phone *", placeholder="10-digit mobile number")
        email = st.text_input("Email")
        message = st.text_area("Message", value="I'm interested in this property. Please share more details.")
        sent = st.form_submit_button("Send enquiry", type="primary")
    if sent:
        digits = "".join(ch for ch in phone if ch.isdigit())
        if not name.strip():
            st.error("Please enter your name.")
        elif len(digits) < 10:
            st.error("Please enter a valid 10-digit phone number.")
        elif email and "@" not in email:
            st.error("Please enter a valid email address.")
        else:
            ok = save_enquiry({
                "submitted_at": now_text(),
                "property_id": pid,
                "property_title": row["title"],
                "name": name.strip(),
                "phone": phone.strip(),
                "email": email.strip(),
                "message": message.strip(),
            })
            if ok:
                st.success("Thanks! Your enquiry has been recorded.")
            else:
                st.error("Sorry, the enquiry could not be saved. Please try again.")
