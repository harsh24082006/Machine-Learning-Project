# ==========================================
#         IMPORTS & CONFIGURATION
# ==========================================
import pandas as pd
import streamlit as st
import plotly.express as px


MAX_CAPACITY = 1000


# ==========================================
#        DATA INGESTION & PROCESSING
# ==========================================
@st.cache_data
def load_data(filepath):
    df = pd.read_csv(filepath)
   
    # 1. Strip hidden spaces from all column names
    df.columns = df.columns.str.strip()
   
    # 2. Dynamic Renaming: Catch the column regardless of typos in the CSV
    col_mapping = {}
    for col in df.columns:
        if 'Time' in col:
            col_mapping[col] = 'Timestamp'
        elif 'Redemp' in col:
            col_mapping[col] = 'Redemption_Count'
        elif 'Sales' in col:
            col_mapping[col] = 'Sales_Count'
           
    df.rename(columns=col_mapping, inplace=True)
   
    # 3. Process Datetime
    df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    df = df.sort_values(by='Timestamp').reset_index(drop=True)
   
    # 4. Extract Features
    df['Date'] = df['Timestamp'].dt.date
    df['Hour'] = df['Timestamp'].dt.hour
   
    # 5. KPI Engineering
    df['Capacity_Utilization_Ratio'] = (df['Redemption_Count'] / MAX_CAPACITY) * 100


    # --- New Derived Analytical Features ---
    # Total Activity Load
    df['Total_Activity_Load'] = df['Sales_Count'] + df['Redemption_Count']
   
    # Redemption Pressure Ratio
    df['Redemption_Pressure_Ratio'] = df['Redemption_Count'] / (df['Sales_Count'] + 1)
   
    # Temporal Segmentation Flags
    df['Day_of_Week'] = df['Timestamp'].dt.day_name()
    df['Is_Weekend'] = df['Timestamp'].dt.dayofweek >= 5
   
    return df




# ==========================================
#           DASHBOARD INITIALIZATION
# ==========================================
st.title("Ferry Capacity & Operational Efficiency Analytics")


# Make sure this matches your exact filename
df = load_data('Toronto Island Ferry Tickets.csv')




# ==========================================
#           SIDEBAR & FILTERS
# ==========================================
st.sidebar.header("⚙️ Dashboard Controls")


# 1. Date Filter
min_date = df['Date'].min()
max_date = df['Date'].max()


selected_dates = st.sidebar.date_input(
    "🗓️ Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)


# 2. Granularity Toggle
granularity = st.sidebar.radio(
    "⏱️ Time Granularity",
    options=["15-min", "Hourly", "Daily"],
    index=1  # Sets "Hourly" as the default selection
)


# Apply the user's date selection to filter the dataframe
if len(selected_dates) == 2:
    start_date, end_date = selected_dates
    mask = (df['Date'] >= start_date) & (df['Date'] <= end_date)
    filtered_df = df.loc[mask]
else:
    filtered_df = df # Fallback while the user is clicking the calendar




# ==========================================
#      KPI CARDS & OPERATIONAL ALERTS
# ==========================================
st.markdown("### 📊 Key Performance Indicators")


# Calculate summary metrics based on the filtered data
avg_utilization = filtered_df['Capacity_Utilization_Ratio'].mean()
total_boardings = filtered_df['Redemption_Count'].sum()
total_sales = filtered_df['Sales_Count'].sum()
avg_pressure = filtered_df['Redemption_Pressure_Ratio'].mean()


# Create 4 columns for a clean dashboard layout
col1, col2, col3, col4 = st.columns(4)


with col1:
    st.metric(label="Avg Capacity Utilization", value=f"{avg_utilization:.2f}%")
with col2:
    st.metric(label="Total Passengers Boarded", value=f"{total_boardings:,}")
with col3:
    st.metric(label="Total Tickets Sold", value=f"{total_sales:,}")
with col4:
    st.metric(label="Avg Redemption Pressure", value=f"{avg_pressure:.2f}")


st.divider() # Adds a clean horizontal line


st.markdown("### 🚦 Operational Alerts")


# Define our thresholds
CONGESTION_THRESHOLD = 60.0
IDLE_THRESHOLD = 15.0


if avg_utilization > CONGESTION_THRESHOLD:
    st.error(f"⚠️ **High Congestion Alert!** The selected period shows severe over-utilization ({avg_utilization:.1f}% average). Immediate schedule review recommended.")
elif avg_utilization < IDLE_THRESHOLD:
    st.info(f"💤 **Idle Capacity Alert.** The selected period shows significant under-utilization ({avg_utilization:.1f}% average). Consider reducing off-peak frequency to optimize costs.")
else:
    st.success(f"✅ **Optimal Operation.** The selected period maintains a healthy load balance ({avg_utilization:.1f}% average).")


st.divider()




# ==========================================
#              DATA PREVIEW
# ==========================================
st.markdown("### 📋 Raw Data Preview")
st.dataframe(filtered_df.head(10), use_container_width=True)




# ==========================================
#          PLOTLY VISUALIZATIONS
# ==========================================
st.divider()
st.markdown("### 📈 Capacity Utilization Timeline")


# 1. Apply Granularity Logic
if granularity == "15-min":
    filtered_df['Time_Group'] = filtered_df['Timestamp'].dt.floor('15min')
elif granularity == "Hourly":
    filtered_df['Time_Group'] = filtered_df['Timestamp'].dt.floor('h')
else:
    filtered_df['Time_Group'] = pd.to_datetime(filtered_df['Date'])


# 2. Aggregate the data for the chart
timeline_data = filtered_df.groupby('Time_Group')['Capacity_Utilization_Ratio'].mean().reset_index()


# 3. Create and render the Plotly chart
fig_timeline = px.line(
    timeline_data,
    x='Time_Group',
    y='Capacity_Utilization_Ratio',
    title=f"Average Capacity Utilization over Time ({granularity} View)",
    labels={
        'Time_Group': 'Time / Date',
        'Capacity_Utilization_Ratio': 'Utilization (%)'
    },
    color_discrete_sequence=["#1f77b4"] # Professional blue
)


fig_timeline.update_layout(xaxis_title=None, margin=dict(l=0, r=0, t=40, b=0))
st.plotly_chart(fig_timeline, use_container_width=True)




# --- Congestion & Idle Period Heatmap ---
st.divider()
st.markdown("### 🗺️ Congestion & Idle Period Heatmap")


heatmap_data = filtered_df.groupby(['Day_of_Week', 'Hour'])['Capacity_Utilization_Ratio'].mean().reset_index()
day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


fig_heatmap = px.density_heatmap(
    heatmap_data,
    x="Day_of_Week",
    y="Hour",
    z="Capacity_Utilization_Ratio",
    histfunc="avg",
    category_orders={"Day_of_Week": day_order},
    color_continuous_scale="RdYlGn_r",
    title="Average Utilization by Day and Hour"
)


fig_heatmap.update_layout(
    yaxis_title="Hour of Day (0-23)",
    xaxis_title=None,
    yaxis=dict(tickmode='linear', dtick=2)
)
st.plotly_chart(fig_heatmap, use_container_width=True)




# --- Seasonal Efficiency Comparison ---
st.divider()
st.markdown("### 🍂 Seasonal Efficiency Comparison")


def get_season(month):
    if month in [12, 1, 2]: return 'Winter'
    elif month in [3, 4, 5]: return 'Spring'
    elif month in [6, 7, 8]: return 'Summer'
    else: return 'Fall'


filtered_df['Season'] = filtered_df['Timestamp'].dt.month.map(get_season)
seasonal_data = filtered_df.groupby('Season')['Capacity_Utilization_Ratio'].mean().reset_index()


fig_seasonal = px.bar(
    seasonal_data,
    x='Season',
    y='Capacity_Utilization_Ratio',
    title="Average Capacity Utilization by Season",
    color='Season',
    category_orders={"Season": ["Spring", "Summer", "Fall", "Winter"]},
    color_discrete_map={
        "Spring": "#2ca02c",
        "Summer": "#d62728",
        "Fall": "#ff7f0e",
        "Winter": "#1f77b4"
    }
)


fig_seasonal.update_layout(xaxis_title=None, yaxis_title="Utilization (%)")
st.plotly_chart(fig_seasonal, use_container_width=True)

