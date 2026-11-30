import streamlit as st
import pandas as pd
import plotly.express as px
from utils import get_context, page_header, DAY_ORDER

st.set_page_config(page_title="Ferry Analytics | Temporal Analysis", layout="wide")
ctx = get_context()
iv = ctx["intervals"]
obs = iv[iv["Has_Recorded_Data"]].copy()
page_header("Temporal Analysis", "Compare ticket-recorded passenger activity across days and times.")
if obs.empty:
    st.info("No observed intervals for the selected filters.")
    st.stop()
daily = obs.groupby("Day_of_Week", observed=False)["Throughput_Benchmark_Pct"].mean().reindex(DAY_ORDER).reset_index()
fig = px.bar(daily, x="Day_of_Week", y="Throughput_Benchmark_Pct", title="Average throughput benchmark by weekday")
st.plotly_chart(fig, use_container_width=True)
week = obs.assign(Period=obs["Is_Weekend"].map({True:"Weekend", False:"Weekday"})).groupby("Period")["Throughput_Benchmark_Pct"].agg(["mean","median","count"]).reset_index()
st.subheader("Weekday vs weekend")
st.dataframe(week, use_container_width=True, hide_index=True)
heat = obs.pivot_table(index="Day_of_Week", columns="Hour", values="Throughput_Benchmark_Pct", aggfunc="mean").reindex(DAY_ORDER)
fig2 = px.imshow(heat, aspect="auto", labels={"x":"Hour of day","y":"Day","color":"Mean benchmark (%)"},
                 title="Weekday–hour throughput heatmap", color_continuous_scale="Blues")
st.plotly_chart(fig2, use_container_width=True)
daypart = obs.groupby("Daypart", observed=False)["Throughput_Benchmark_Pct"].mean().reindex(["Morning","Afternoon","Evening"]).reset_index()
fig3 = px.bar(daypart, x="Daypart", y="Throughput_Benchmark_Pct", title="Average throughput by daypart")
st.plotly_chart(fig3, use_container_width=True)
st.caption("Daypart definitions used in this dashboard: Morning 00:00–10:59, Afternoon 11:00–16:59, Evening 17:00–23:59. These are analytical groupings, not published ferry operating periods.")
