import streamlit as st
import pandas as pd
import plotly.express as px
from utils import get_context, page_header, SEASON_ORDER

st.set_page_config(page_title="Ferry Analytics | Seasonal & Annual Analysis", layout="wide")
ctx = get_context()
iv = ctx["intervals"]
obs = iv[iv["Has_Recorded_Data"]].copy()
page_header("Seasonal & Annual Analysis", "Compare ticket-recorded activity across seasons and calendar years.")
if obs.empty:
    st.info("No observed intervals for the selected filters.")
    st.stop()
season = obs.groupby("Season")["Throughput_Benchmark_Pct"].agg(["mean","median","count"]).reindex(SEASON_ORDER).reset_index()
fig = px.bar(season, x="Season", y="mean", title="Average throughput benchmark by season",
             labels={"mean":"Average benchmark (%)"})
st.plotly_chart(fig, use_container_width=True)
st.dataframe(season, use_container_width=True, hide_index=True)
annual = obs.copy()
annual["Year"] = pd.to_datetime(annual.index).year
annual_summary = annual.groupby("Year").agg(
    Mean_Throughput_Pct=("Throughput_Benchmark_Pct","mean"),
    Total_Redemptions=("Redemption_Count","sum"),
    Total_Ticket_Sales=("Sales_Count","sum"),
    Observed_Intervals=("Has_Recorded_Data","sum")
).reset_index()
fig2 = px.line(annual_summary, x="Year", y="Mean_Throughput_Pct", markers=True,
               title="Annual average throughput benchmark")
st.plotly_chart(fig2, use_container_width=True)
st.dataframe(annual_summary, use_container_width=True, hide_index=True)
st.caption("Season definitions: Spring (March–May), Summer (June–August), Fall (September–November), Winter (December–February). Seasonal and annual comparisons describe the records available in the selected date range.")
