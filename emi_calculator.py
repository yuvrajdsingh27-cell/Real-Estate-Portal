import altair as alt
import pandas as pd
import streamlit as st

from utils.data import amortization_by_year, calc_emi, format_inr, indian_number

PRINCIPAL_COLOR = "#257de0"
INTEREST_COLOR = "#f47230"
# Vega expression that prints axis values as ₹ lakh / crore.
INR_AXIS = ("datum.value >= 1e7 ? '₹' + format(datum.value / 1e7, '.2~f') + ' Cr' : "
            "datum.value >= 1e5 ? '₹' + format(datum.value / 1e5, '.1~f') + ' L' : "
            "'₹' + format(datum.value, ',')")

st.title("🧮 Home Loan EMI Calculator")
st.caption("Estimate your monthly instalment and see how each year's payments split between principal and interest.")

inputs, results = st.columns([1, 1.4], gap="large")

with inputs:
    with st.container(border=True):
        price = st.number_input("Property price (₹)", min_value=100_000, max_value=1_000_000_000,
                                value=7_500_000, step=100_000)
        st.caption(f"= {format_inr(price)}")
        down_pct = st.slider("Down payment (%)", 0, 90, 20)
        rate = st.slider("Interest rate (% per year)", 5.0, 15.0, 8.5, step=0.05)
        years = st.slider("Loan tenure (years)", 1, 30, 20)
        income = st.number_input("Monthly take-home income (₹, optional)", min_value=0,
                                 max_value=100_000_000, value=0, step=5_000)

loan = price * (1 - down_pct / 100)
emi = calc_emi(loan, rate, years)
total_paid = emi * years * 12
interest = total_paid - loan

with results:
    m1, m2 = st.columns(2)
    m1.metric("Monthly EMI", f"₹{indian_number(emi)}")
    m2.metric("Loan amount", format_inr(loan), help=f"After a down payment of {format_inr(price - loan)}")
    m3, m4 = st.columns(2)
    m3.metric("Total interest", format_inr(interest))
    m4.metric("Total of all payments", format_inr(total_paid))

    if loan > 0:
        split = pd.DataFrame({
            "Part": ["Principal", "Interest"],
            "Amount": [loan, interest],
            "Label": [format_inr(loan), format_inr(interest)],
        })
        split["Share"] = split["Amount"] / split["Amount"].sum()
        donut = (
            alt.Chart(split)
            .mark_arc(innerRadius=70, stroke="#ffffff", strokeWidth=2)
            .encode(
                theta=alt.Theta("Amount:Q"),
                color=alt.Color("Part:N",
                                scale=alt.Scale(domain=["Principal", "Interest"],
                                                range=[PRINCIPAL_COLOR, INTEREST_COLOR]),
                                legend=alt.Legend(title=None, orient="right")),
                tooltip=[alt.Tooltip("Part:N"), alt.Tooltip("Label:N", title="Amount"),
                         alt.Tooltip("Share:Q", format=".0%")],
            )
            .properties(height=230)
        )
        st.altair_chart(donut)

    if income > 0:
        ratio = emi / income
        if ratio <= 0.4:
            st.success(f"This EMI is {ratio:.0%} of your take-home income — comfortably within the "
                       "roughly 40–50% range many lenders look for.")
        elif ratio <= 0.5:
            st.warning(f"This EMI is {ratio:.0%} of your take-home income — near the upper end of what "
                       "many lenders allow. A longer tenure or bigger down payment would ease it.")
        else:
            st.error(f"This EMI is {ratio:.0%} of your take-home income, above what most lenders allow. "
                     "Consider a lower budget, a bigger down payment or a longer tenure.")

if loan <= 0:
    st.info("With a 0% loan there is nothing to repay — no EMI needed.")
    st.stop()

st.subheader("Year-by-year breakdown")
schedule = amortization_by_year(loan, rate, years)
long = schedule.melt(id_vars="Year", value_vars=["Principal", "Interest"], var_name="Part", value_name="Amount")
long["Label"] = long["Amount"].map(format_inr)
bars = (
    alt.Chart(long)
    .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, stroke="#ffffff", strokeWidth=1)
    .encode(
        x=alt.X("Year:O", title="Year of loan", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Amount:Q", title="Paid in the year (₹)", stack=True,
                axis=alt.Axis(labelExpr=INR_AXIS, grid=True, gridOpacity=0.4)),
        color=alt.Color("Part:N",
                        scale=alt.Scale(domain=["Principal", "Interest"], range=[PRINCIPAL_COLOR, INTEREST_COLOR]),
                        legend=alt.Legend(title=None, orient="top")),
        order=alt.Order("Part:N", sort="descending"),
        tooltip=[alt.Tooltip("Year:O"), alt.Tooltip("Part:N"), alt.Tooltip("Label:N", title="Amount")],
    )
    .properties(height=300)
)
st.altair_chart(bars)

table = pd.DataFrame({
    "Year": schedule["Year"],
    "Principal paid": schedule["Principal"].map(lambda v: f"₹{indian_number(v)}"),
    "Interest paid": schedule["Interest"].map(lambda v: f"₹{indian_number(v)}"),
    "Balance at year end": schedule["Balance"].map(lambda v: f"₹{indian_number(v)}"),
})
st.dataframe(table, hide_index=True)
st.caption("Indicative only. Your actual EMI depends on the lender's rate, fees and any rate changes over the loan.")
