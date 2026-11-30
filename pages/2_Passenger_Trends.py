import streamlit as st
import plotly.express as px
from utils import get_context, page_header

st.set_page_config(page_title="Ferry Analytics | Passenger Trends", layout="wide")
ctx = get_context()
iv = ctx["intervals"]
obs = iv[iv["Has_Recorded_Data"]].copy()
page_header("Passenger Trends", "Explore recorded redemptions, ticket sales and combined ticket activity.")
if obs.empty:
    st.info("No observed intervals for the selected filters.")
    st.stop()
chart = obs.reset_index()
x = chart.columns[0]
fig = px.line(chart, x=x, y="Redemption_Count", title=f"Passenger redemptions by {ctx['granularity']} interval")
st.plotly_chart(fig, use_container_width=True)
fig2 = px.line(chart, x=x, y="Sales_Count", title=f"Ticket sales by {ctx['granularity']} interval")
st.plotly_chart(fig2, use_container_width=True)
fig3 = px.line(chart, x=x, y="Total_Activity_Load", title="Total activity load (sales + redemptions)")
st.plotly_chart(fig3, use_container_width=True)
st.caption("Total Activity Load is a combined ticket-activity measure. Sales and redemptions may represent different stages of the passenger journey and should not be interpreted as unique passenger counts when added together.")
