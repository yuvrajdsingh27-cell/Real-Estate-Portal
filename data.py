"""Loading, saving and formatting of property data.

Sample listings live in data/properties.csv. Listings posted through the app are
appended to data/user_listings.csv and enquiries to data/enquiries.csv.
"""
from __future__ import annotations

import random
import uuid
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BASE_FILE = DATA_DIR / "properties.csv"
USER_FILE = DATA_DIR / "user_listings.csv"
ENQUIRY_FILE = DATA_DIR / "enquiries.csv"
UPLOAD_DIR = DATA_DIR / "uploads"

COLUMNS = [
    "id", "title", "listing_type", "property_type", "city", "locality", "bhk",
    "bathrooms", "area_sqft", "price", "furnishing", "status", "age_years", "floor",
    "facing", "parking", "amenities", "latitude", "longitude", "posted_on",
    "posted_by", "contact_name", "verified", "description", "image",
]
ENQUIRY_COLUMNS = ["submitted_at", "property_id", "property_title", "name", "phone", "email", "message"]

PROPERTY_TYPES = ["Apartment", "Independent House", "Villa", "Plot", "Office Space", "Shop"]
RESIDENTIAL_TYPES = {"Apartment", "Independent House", "Villa"}
FURNISHING = ["Furnished", "Semi-Furnished", "Unfurnished"]
STATUSES = ["Ready to Move", "Under Construction"]
FACING = ["East", "North", "North-East", "West", "South", "North-West", "South-East", "South-West"]
POSTED_BY = ["Owner", "Agent", "Builder"]
AMENITIES = sorted({
    "Lift", "Power Backup", "24x7 Security", "Gym", "Swimming Pool", "Clubhouse",
    "Children's Play Area", "Park", "Visitor Parking", "Gas Pipeline", "Rainwater Harvesting",
    "CCTV", "Intercom", "Jogging Track", "Cafeteria", "Fire Safety", "Conference Room",
    "Gated Community", "Water Connection", "Electricity Connection",
})

# City centres used to place new listings on the map when no exact location is given.
# Add a city here to make it available on the "Post Property" page.
CITY_CENTRES = {
    "Ahmedabad": (23.0225, 72.5714),
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Delhi": (28.6139, 77.2090),
    "Gurugram": (28.4595, 77.0266),
    "Hyderabad": (17.3850, 78.4867),
    "Kolkata": (22.5726, 88.3639),
    "Mumbai": (19.0760, 72.8777),
    "Noida": (28.5355, 77.3910),
    "Pune": (18.5204, 73.8567),
}

INT_COLUMNS = ["bhk", "bathrooms", "area_sqft", "price", "age_years", "parking"]
TEXT_COLUMNS = [
    "id", "title", "listing_type", "property_type", "city", "locality", "furnishing", "status",
    "floor", "facing", "amenities", "posted_by", "contact_name", "description", "image",
]


# --------------------------------------------------------------------------- session

def init_session() -> None:
    """Create the per-visitor session values the pages rely on."""
    if "shortlist" not in st.session_state:
        st.session_state.shortlist = []      # property ids, in the order they were saved
    if "my_listings" not in st.session_state:
        st.session_state.my_listings = []    # ids of listings this visitor posted


# --------------------------------------------------------------------------- loading

def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.reindex(columns=COLUMNS)
    for col in INT_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("int64")
    for col in ("latitude", "longitude"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in TEXT_COLUMNS:
        df[col] = df[col].fillna("").astype(str)
    df["posted_on"] = pd.to_datetime(df["posted_on"], errors="coerce")
    df["verified"] = df["verified"].astype(str).str.lower().isin(["true", "1", "yes"])
    return df


@st.cache_data(show_spinner=False)
def load_base_listings() -> pd.DataFrame:
    return _prepare(pd.read_csv(BASE_FILE, dtype=str))


@st.cache_data(show_spinner=False)
def load_user_listings() -> pd.DataFrame:
    if not USER_FILE.exists():
        return _prepare(pd.DataFrame(columns=COLUMNS))
    return _prepare(pd.read_csv(USER_FILE, dtype=str))


def get_listings() -> pd.DataFrame:
    """All listings (newly posted first), with a price-per-sq-ft column for sale listings."""
    base = load_base_listings()
    user = load_user_listings()
    df = pd.concat([user, base], ignore_index=True) if not user.empty else base.copy()
    is_sale = (df["listing_type"] == "Sale") & (df["area_sqft"] > 0)
    df["price_per_sqft"] = np.where(is_sale, df["price"] / df["area_sqft"].where(df["area_sqft"] > 0, 1), np.nan)
    return df


def get_listing(pid: str) -> pd.Series | None:
    df = get_listings()
    match = df[df["id"] == pid]
    return None if match.empty else match.iloc[0]


# --------------------------------------------------------------------------- saving

def new_listing_id() -> str:
    return "U" + uuid.uuid4().hex[:8].upper()


def default_coordinates(city: str) -> tuple[float, float]:
    """A point near the city centre (slightly offset so pins don't stack)."""
    lat, lon = CITY_CENTRES.get(city, (20.5937, 78.9629))
    return round(lat + random.uniform(-0.02, 0.02), 6), round(lon + random.uniform(-0.02, 0.02), 6)


def save_upload(uploaded_file, pid: str) -> str:
    """Store an uploaded photo and return its path relative to the project root."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(uploaded_file.name).suffix.lower() or ".jpg"
    path = UPLOAD_DIR / f"{pid}{suffix}"
    path.write_bytes(uploaded_file.getbuffer())
    return path.relative_to(ROOT).as_posix()


def save_listing(record: dict) -> bool:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        row = pd.DataFrame([record]).reindex(columns=COLUMNS)
        row.to_csv(USER_FILE, mode="a", header=not USER_FILE.exists(), index=False)
    except OSError:
        return False
    load_user_listings.clear()
    return True


def delete_listing(pid: str) -> None:
    if not USER_FILE.exists():
        return
    df = pd.read_csv(USER_FILE, dtype=str)
    gone = df[df["id"] == pid]
    for image in gone["image"].dropna():
        path = ROOT / image
        if path.is_file() and UPLOAD_DIR in path.resolve().parents:
            path.unlink()
    df[df["id"] != pid].to_csv(USER_FILE, index=False)
    load_user_listings.clear()


def save_enquiry(record: dict) -> bool:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        row = pd.DataFrame([record]).reindex(columns=ENQUIRY_COLUMNS)
        row.to_csv(ENQUIRY_FILE, mode="a", header=not ENQUIRY_FILE.exists(), index=False)
        return True
    except OSError:
        return False


def load_enquiries() -> pd.DataFrame:
    if not ENQUIRY_FILE.exists():
        return pd.DataFrame(columns=ENQUIRY_COLUMNS)
    return pd.read_csv(ENQUIRY_FILE, dtype=str).fillna("")


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# --------------------------------------------------------------------------- formatting

def indian_number(value: float) -> str:
    """12345678 -> '1,23,45,678' (Indian digit grouping)."""
    n = int(round(value))
    digits = str(abs(n))
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        digits = ",".join(groups) + "," + tail
    return ("-" if n < 0 else "") + digits


def _trim(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def format_inr(amount: float) -> str:
    """Short rupee format: ₹1.25 Cr, ₹85 L, ₹45,000."""
    if amount is None or pd.isna(amount):
        return "—"
    if abs(amount) >= 1e7:
        return f"₹{_trim(amount / 1e7)} Cr"
    if abs(amount) >= 1e5:
        return f"₹{_trim(amount / 1e5)} L"
    return f"₹{indian_number(amount)}"


def price_text(row) -> str:
    text = format_inr(row["price"])
    return f"{text}/month" if row["listing_type"] == "Rent" else text


def area_text(sqft: float) -> str:
    return f"{indian_number(sqft)} sq ft"


def config_text(row) -> str:
    return f"{int(row['bhk'])} BHK {row['property_type']}" if int(row["bhk"]) > 0 else row["property_type"]


def calc_emi(principal: float, annual_rate_pct: float, years: int) -> float:
    months = int(years * 12)
    if principal <= 0 or months <= 0:
        return 0.0
    r = annual_rate_pct / 12 / 100
    if r == 0:
        return principal / months
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def amortization_by_year(principal: float, annual_rate_pct: float, years: int) -> pd.DataFrame:
    emi = calc_emi(principal, annual_rate_pct, years)
    r = annual_rate_pct / 12 / 100
    balance = principal
    rows = []
    for year in range(1, years + 1):
        paid_principal = paid_interest = 0.0
        for _ in range(12):
            interest = balance * r
            principal_part = min(emi - interest, balance)
            balance -= principal_part
            paid_principal += principal_part
            paid_interest += interest
        rows.append({
            "Year": year,
            "Principal": paid_principal,
            "Interest": paid_interest,
            "Balance": max(balance, 0.0),
        })
    return pd.DataFrame(rows)
