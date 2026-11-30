import streamlit as st
import plotly.graph_objects as go
from utils import get_context, metric_summary, page_header

st.set_page_config(page_title="Ferry Analytics | Overview", page_icon="⛴️",
                   layout="wide", initial_sidebar_state="expanded")
ctx = get_context()
iv, filtered = ctx["intervals"], ctx["filtered"]
k = metric_summary(iv, filtered, ctx["congestion_threshold"],
                   ctx["idle_threshold"], ctx["granularity"])
obs = iv[iv["Has_Recorded_Data"]].copy()

page_header("⛴️ Ferry Capacity & Operational Efficiency Analytics",
            "Historical analysis of Toronto Island Ferry ticket sales and passenger redemptions.")
st.info(f"Analysis period: **{ctx['start_date']} to {ctx['end_date']}** · "
        f"Resolution: **{ctx['granularity']}** · Source: **{ctx['path'].name}**")

st.subheader("Dashboard overview")
cols = st.columns(4)
cols[0].metric("Average throughput benchmark", f"{k['average_throughput']:.2f}%" if k["average_throughput"] == k["average_throughput"] else "N/A")
cols[1].metric("Total passengers redeemed", f"{k['total_redemptions']:,}")
cols[2].metric("Total tickets sold", f"{k['total_sales']:,}")
cols[3].metric("Average redemption pressure", f"{k['average_pressure']:.3f}" if k["average_pressure"] == k["average_pressure"] else "N/A")
cols = st.columns(4)
cols[0].metric("Congestion pressure index", f"{k['congestion_share']:.2f}%")
cols[1].metric("Idle interval share", f"{k['idle_share']:.2f}%")
cols[2].metric("Operational Load Index", f"{k['average_oli']:.2f}/100" if k["average_oli"] == k["average_oli"] else "N/A")
cols[3].metric("Operational variability (CV)", f"{k['variability_cv']:.2f}%" if k["variability_cv"] == k["variability_cv"] else "N/A")

st.caption("Congestion Pressure Index is defined here as the share of observed intervals at or above the configured high-pressure threshold. Idle share is the share of observed intervals below the low-activity threshold.")
st.caption("All benchmark indicators are based on ticket redemptions divided by 1,000. They are not verified vessel occupancy or fleet capacity utilization.")

st.subheader("Passenger throughput timeline")
if not obs.empty:
    chart = obs.reset_index()
    xcol = chart.columns[0]
    chart["Rolling_Average"] = chart["Throughput_Benchmark_Pct"].rolling(3, min_periods=1).mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=chart[xcol], y=chart["Throughput_Benchmark_Pct"],
                             mode="lines", name="Observed interval throughput", line={"width": 1.2}))
    if ctx["show_rolling"]:
        fig.add_trace(go.Scatter(x=chart[xcol], y=chart["Rolling_Average"],
                                 mode="lines", name="3-interval rolling average", line={"width": 3}))
    fig.add_hline(y=ctx["congestion_threshold"], line_dash="dash", annotation_text="High-pressure threshold")
    fig.add_hline(y=ctx["idle_threshold"], line_dash="dot", annotation_text="Low-activity threshold")
    fig.update_layout(title=f"Passenger throughput by {ctx['granularity']} interval",
                      xaxis_title="Date/time", yaxis_title="Redemptions relative to 1,000 benchmark (%)",
                      hovermode="x unified", margin={"l": 10, "r": 10, "t": 55, "b": 10})
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No observed intervals in this selection.")

st.subheader("Operational interpretation")
a, b = st.columns(2)
a.metric("Peak strain duration", f"{k['peak_strain_duration_hours']:.2f} hours")
b.metric("Intervals with sustained low activity", f"{k['sustained_idle_count']:,}")
st.warning("The dataset does not include ferry departure IDs, vessel assignments, scheduled departures, or operating expenditure. Therefore, actual vessel occupancy, fleet utilization, and high-cost periods cannot be established from this dataset.")
