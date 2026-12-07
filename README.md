# 🏠 Real Estate Portal

A property portal built with [Streamlit](https://streamlit.io): browse homes and commercial spaces for sale or rent, see them on a map, shortlist and compare, post your own listing, plan a home loan and explore market trends.

Comes with 160 sample listings across 10 Indian cities (Mumbai, Bengaluru, Delhi, Gurugram, Noida, Pune, Hyderabad, Chennai, Kolkata, Ahmedabad), with prices shown in ₹ lakh / crore.

## Features

| Page | What it does |
|---|---|
| **Home** | Quick search, headline numbers, popular cities, newest listings |
| **Browse Properties** | Filters for buy/rent, city, locality, type, BHK, budget, area, furnishing, possession, verified; keyword search; sorting; pagination; CSV download |
| **Property details** | Pop-up with all facts, amenities, mini map, EMI estimate and an enquiry form |
| **Map View** | Interactive map of listings with hover tooltips (blue = sale, orange = rent) |
| **My Shortlist** | Saved properties with a side-by-side comparison table |
| **Post Property** | Form to publish a sale or rental listing with an optional photo; see your listings and the enquiries they receive |
| **EMI Calculator** | Monthly EMI, total interest, affordability check and a year-by-year repayment chart |
| **Market Insights** | Price per sq ft by city, priciest and most affordable localities, rent heatmap by BHK, supply mix |

## Project structure

```
Real Estate Portal/
├── app.py                  # Entry point: page config, navigation, styles
├── views/                  # One file per page
│   ├── home.py
│   ├── browse.py
│   ├── map_view.py
│   ├── shortlist.py
│   ├── post_property.py
│   ├── emi_calculator.py
│   └── market_insights.py
├── utils/
│   ├── data.py             # Loading/saving data, ₹ formatting, EMI maths
│   └── ui.py               # CSS, property cards, details dialog
├── data/
│   └── properties.csv      # Sample listings
├── .streamlit/
│   └── config.toml         # Theme and upload size
├── requirements.txt
└── .gitignore
```

## Run it on your computer

You need Python 3.10 or newer.

```bash
cd "Real Estate Portal"
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501.

## Put it on GitHub

**Option A – from the command line**

1. Create an empty repository on GitHub (for example `real-estate-portal`). Don't add a README there – this folder already has one.
2. In this folder run:

```bash
git init
git add .
git commit -m "Real Estate Portal: first version"
git branch -M main
git remote add origin https://github.com/<your-username>/real-estate-portal.git
git push -u origin main
```

**Option B – in the browser**

Create the repository on GitHub, click **Add file → Upload files**, and drag in *everything inside* this folder (including the `views`, `utils`, `data` and `.streamlit` folders), then **Commit changes**. Hidden files such as `.gitignore` and `.streamlit/config.toml` may not show in your file browser – enable "show hidden files" so they upload too.

> `app.py` must sit at the top of the repository, not inside a sub-folder.

## Deploy on Streamlit Community Cloud (free)

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub (authorise Streamlit when asked).
2. Click **Create app** (top-right) and choose to deploy from an existing GitHub repository.
3. Choose your repository, branch `main`, and set **Main file path** to `app.py`.
4. Optionally pick a custom URL such as `my-real-estate-portal.streamlit.app`, then click **Deploy**.

Every time you push to GitHub, the live app updates automatically.

## Customising

- **Use your own listings** – replace `data/properties.csv`, keeping the same column names. `amenities` is a `|`-separated list; `listing_type` is `Sale` or `Rent`; for rentals `price` is the monthly rent.
- **Add a city** – add it with its centre coordinates to `CITY_CENTRES` in `utils/data.py` so it appears on the Post Property page.
- **Photos** – put an image URL (or a path inside the repo) in the `image` column; without one, cards show an icon for the property type.
- **Colours** – edit `.streamlit/config.toml` and the CSS block in `utils/ui.py`.

## Good to know

- New listings and enquiries are saved to CSV files in `data/`. On Streamlit Community Cloud this storage is temporary and is wiped whenever the app restarts or redeploys. For a real launch, move storage to a database (e.g. Supabase, Firebase or Google Sheets) and add user sign-in.
- Shortlists and "My listings" are tied to the visitor's browser session.
- The bundled listings are sample data for demonstration, not real properties.
- If a future Streamlit release breaks something, pin the version that worked in `requirements.txt` (e.g. `streamlit==1.xx.x`).
