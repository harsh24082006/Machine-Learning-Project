import streamlit as st
import pandas as pd
import plotly.express as px
from utils import get_context, metric_summary, page_header

st.set_page_config(page_title="Ferry Analytics | Operational Efficiency", layout="wide")
ctx = get_context()
iv = ctx["intervals"]
obs = iv[iv["Has_Recorded_Data"]].copy()
k = metric_summary(iv, ctx["filtered"], ctx["congestion_threshold"], ctx["idle_threshold"], ctx["granularity"])
page_header("Operational Efficiency Indicators", "Threshold-based indicators of recorded passenger throughput and interval pressure.")
a,b,c,d = st.columns(4)
a.metric("Congestion Pressure Index", f"{k['congestion_share']:.2f}%")
b.metric("Idle interval share", f"{k['idle_share']:.2f}%")
c.metric("Peak strain duration", f"{k['peak_strain_duration_hours']:.2f} h")
d.metric("Operational Load Index", f"{k['average_oli']:.2f}/100" if pd.notna(k["average_oli"]) else "N/A")
if obs.empty:
    st.info("No observed intervals.")
    st.stop()
fig = px.histogram(obs, x="Throughput_Benchmark_Pct", nbins=40, title="Distribution of interval throughput benchmark")
fig.add_vline(x=ctx["congestion_threshold"], line_dash="dash", annotation_text="High threshold")
fig.add_vline(x=ctx["idle_threshold"], line_dash="dot", annotation_text="Low threshold")
st.plotly_chart(fig, use_container_width=True)
fig2 = px.scatter(obs.reset_index(), x="Redemption_Pressure_Ratio", y="Operational_Load_Index",
                  color="Is_Congestion_Interval", title="Redemption pressure ratio vs Operational Load Index")
st.plotly_chart(fig2, use_container_width=True)
flags = obs.reset_index()
flags["Status"] = flags["Is_Congestion_Interval"].map({True:"High pressure",False:"Below high threshold"})
st.subheader("Potential throughput outliers")
outliers = obs[obs["Is_Throughput_Outlier"]].reset_index()
st.metric("Intervals flagged for review", f"{len(outliers):,}")
if not outliers.empty:
    st.dataframe(outliers.sort_values("Throughput_Benchmark_Pct", ascending=False).head(50),
                 use_container_width=True, hide_index=True)
else:
    st.caption("No intervals were flagged by the robust outlier rule in this selection.")

st.subheader("Intervals with highest recorded throughput")
st.dataframe(flags.sort_values("Throughput_Benchmark_Pct", ascending=False).head(25),
             use_container_width=True, hide_index=True)
st.info("Congestion Pressure Index = percentage of observed intervals at or above the user-selected high-pressure threshold. Idle interval share = percentage of observed intervals below the low-activity threshold. These are interval classifications, not measurements of physical vessel loading.")
st.warning("The dataset has no operating-cost fields, so high-cost/low-utilization windows cannot be calculated. Low-throughput windows can be identified, but cost optimization requires expenditure and service-operation data.")
