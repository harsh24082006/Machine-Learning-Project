from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

MAX_CAPACITY = 1000
DEFAULT_DATA_FILE = "Toronto Island Ferry Tickets.csv"
CONGESTION_DEFAULT = 60
IDLE_DEFAULT = 15
SUSTAINED_DEFAULT = 2
GRANULARITY_MAP = {"15-min": "15min", "Hourly": "h", "Daily": "D"}
INTERVAL_MINUTES = {"15-min": 15, "Hourly": 60, "Daily": 1440}
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SEASON_ORDER = ["Spring", "Summer", "Fall", "Winter"]

def get_data_path():
    candidates = [
        Path(__file__).resolve().parent / DEFAULT_DATA_FILE,
        Path.cwd() / DEFAULT_DATA_FILE,
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]

@st.cache_data(show_spinner="Loading the original ferry ticket dataset...")
def load_raw_data(path_string, modified_time):
    raw = pd.read_csv(path_string)
    raw.columns = raw.columns.astype(str).str.strip()
    mapping = {}
    for col in raw.columns:
        low = col.lower().replace("_", " ")
        if "timestamp" in low or "date" in low or low == "time":
            mapping[col] = "Timestamp"
        elif "redemp" in low or "board" in low:
            mapping[col] = "Redemption_Count"
        elif "sales" in low or "ticket" in low:
            mapping[col] = "Sales_Count"
    raw = raw.rename(columns=mapping)
    required = ["Timestamp", "Redemption_Count", "Sales_Count"]
    missing = [c for c in required if c not in raw.columns]
    if missing:
        raise ValueError(
            "Required fields not found: " + ", ".join(missing) +
            ". Expected timestamp, redemption count and sales count."
        )
    raw["Timestamp"] = pd.to_datetime(raw["Timestamp"], errors="coerce")
    raw["Redemption_Count"] = pd.to_numeric(raw["Redemption_Count"], errors="coerce")
    raw["Sales_Count"] = pd.to_numeric(raw["Sales_Count"], errors="coerce")
    return raw

def get_season(month):
    if month in (12, 1, 2): return "Winter"
    if month in (3, 4, 5): return "Spring"
    if month in (6, 7, 8): return "Summer"
    return "Fall"

@st.cache_data
def prepare_data(raw):
    data = raw.copy()
    quality = {
        "total_rows": int(len(data)),
        "invalid_timestamps": int(data["Timestamp"].isna().sum()),
        "missing_redemptions": int(data["Redemption_Count"].isna().sum()),
        "missing_sales": int(data["Sales_Count"].isna().sum()),
        "negative_redemptions": int((data["Redemption_Count"] < 0).sum()),
        "negative_sales": int((data["Sales_Count"] < 0).sum()),
        "exact_duplicate_rows": int(data.duplicated().sum()),
        "duplicate_timestamps": int(data["Timestamp"].notna().sum() - data.loc[data["Timestamp"].notna(), "Timestamp"].nunique()),
        "non_integer_redemptions": int((data["Redemption_Count"].dropna() % 1 != 0).sum()),
        "non_integer_sales": int((data["Sales_Count"].dropna() % 1 != 0).sum()),
    }

    # Exact duplicate rows are removed once; repeated timestamps with different counts are retained.
    data = data.drop_duplicates().copy()
    valid = data.dropna(subset=["Timestamp", "Redemption_Count", "Sales_Count"]).copy()
    valid = valid[(valid["Redemption_Count"] >= 0) & (valid["Sales_Count"] >= 0)].copy()
    valid = valid.sort_values("Timestamp").reset_index(drop=True)
    if valid.empty:
        raise ValueError("No valid records remain after excluding invalid timestamps or invalid counts.")

    valid["Date"] = valid["Timestamp"].dt.date
    valid["Hour"] = valid["Timestamp"].dt.hour
    valid["Day_of_Week"] = valid["Timestamp"].dt.day_name()
    valid["Is_Weekend"] = valid["Timestamp"].dt.dayofweek >= 5
    valid["Season"] = valid["Timestamp"].dt.month.map(get_season)
    valid["Total_Activity_Load"] = valid["Sales_Count"] + valid["Redemption_Count"]
    valid["Redemption_Pressure_Ratio"] = valid["Redemption_Count"] / (valid["Sales_Count"] + 1)
    valid["Throughput_Benchmark_Pct"] = valid["Redemption_Count"] / MAX_CAPACITY * 100

    ts = valid["Timestamp"].drop_duplicates().sort_values()
    deltas = ts.diff().dropna().dt.total_seconds().div(60)
    median_gap = float(deltas.median()) if not deltas.empty else np.nan
    gap_count = int((deltas > median_gap * 1.5).sum()) if pd.notna(median_gap) and median_gap > 0 else 0
    quality["median_timestamp_gap_minutes"] = median_gap
    quality["large_timestamp_gaps"] = gap_count
    quality["valid_rows_after_cleaning"] = int(len(valid))
    quality["removed_exact_duplicates"] = int(quality["exact_duplicate_rows"])
    return valid, quality

@st.cache_data
def aggregate_intervals(data, frequency):
    indexed = data.set_index("Timestamp").sort_index()
    out = indexed.resample(frequency).agg(
        Redemption_Count=("Redemption_Count", "sum"),
        Sales_Count=("Sales_Count", "sum"),
        Recorded_Rows=("Redemption_Count", "size"),
    )
    out["Recorded_Rows"] = out["Recorded_Rows"].fillna(0).astype(int)
    out["Has_Recorded_Data"] = out["Recorded_Rows"] > 0
    # Keep missing bins as NaN. No recorded row is not proof of zero passengers.
    observed = out["Has_Recorded_Data"]
    out.loc[~observed, ["Redemption_Count", "Sales_Count"]] = np.nan
    out["Total_Activity_Load"] = out["Redemption_Count"] + out["Sales_Count"]
    out["Throughput_Benchmark_Pct"] = out["Redemption_Count"] / MAX_CAPACITY * 100
    out["Capacity_Utilization_Ratio"] = out["Throughput_Benchmark_Pct"]  # legacy alias for existing page compatibility
    out["Redemption_Pressure_Ratio"] = out["Redemption_Count"] / (out["Sales_Count"] + 1)
    r = out["Redemption_Pressure_Ratio"]
    out["Operational_Load_Index"] = 100 * r / (1 + r)

    # Robust outlier flag: modified z-score using median absolute deviation.
    # Values are flagged for review, never removed or winsorized automatically.
    values = out.loc[observed, "Throughput_Benchmark_Pct"].dropna()
    out["Robust_Z_Score"] = np.nan
    out["Is_Throughput_Outlier"] = False
    if len(values) >= 5:
        median_value = values.median()
        mad = (values - median_value).abs().median()
        if mad > 0:
            scores = 0.6745 * (values - median_value) / mad
            out.loc[scores.index, "Robust_Z_Score"] = scores
            out.loc[scores.index, "Is_Throughput_Outlier"] = scores.abs() > 3.5
        else:
            # If MAD is zero, use the IQR rule as a conservative fallback.
            q1, q3 = values.quantile([0.25, 0.75])
            iqr = q3 - q1
            if iqr > 0:
                low, high = q1 - 3.0 * iqr, q3 + 3.0 * iqr
                out.loc[values.index, "Is_Throughput_Outlier"] = (values < low) | (values > high)

    out["Day_of_Week"] = out.index.day_name()
    out["Hour"] = out.index.hour
    out["Date"] = out.index.date
    out["Season"] = out.index.month.map(get_season)
    out["Is_Weekend"] = out.index.dayofweek >= 5
    out["Daypart"] = pd.cut(out["Hour"], bins=[-1, 10, 16, 23],
                            labels=["Morning", "Afternoon", "Evening"])
    return out

def add_operational_flags(intervals, congestion_threshold, idle_threshold, sustained_intervals):
    out = intervals.copy()
    valid = out["Has_Recorded_Data"]
    throughput = out["Throughput_Benchmark_Pct"]
    out["Is_Congestion_Interval"] = valid & (throughput >= congestion_threshold)
    out["Is_Idle_Interval"] = valid & (throughput < idle_threshold)
    # Missing bins break runs; they are never silently classified as idle.
    out["Sustained_Congestion"] = False
    out["Sustained_Idle"] = False
    for flag, target in [("Is_Congestion_Interval", "Sustained_Congestion"),
                         ("Is_Idle_Interval", "Sustained_Idle")]:
        vals = out[flag].fillna(False).astype(bool)
        group = (vals != vals.shift(fill_value=False)).cumsum()
        lengths = vals.groupby(group).transform("sum")
        out[target] = vals & (lengths >= sustained_intervals)
    return out

def longest_consecutive_true(series):
    best = current = 0
    for value in series.fillna(False).astype(bool):
        if value:
            current += 1
            best = max(best, current)
        else:
            current = 0
    return int(best)

def metric_summary(intervals, filtered, congestion_threshold, idle_threshold, granularity):
    observed = intervals[intervals["Has_Recorded_Data"]].copy()
    throughput = observed["Throughput_Benchmark_Pct"].dropna()
    mean = throughput.mean()
    std = throughput.std()
    cv = (std / mean * 100) if pd.notna(mean) and mean != 0 and pd.notna(std) else np.nan
    congestion = observed["Is_Congestion_Interval"].fillna(False)
    idle = observed["Is_Idle_Interval"].fillna(False)
    peak_run = longest_consecutive_true(congestion)
    minutes = INTERVAL_MINUTES[granularity]
    r = observed["Redemption_Pressure_Ratio"]
    return {
        "average_throughput": float(mean) if pd.notna(mean) else np.nan,
        "total_redemptions": int(filtered["Redemption_Count"].sum()),
        "total_sales": int(filtered["Sales_Count"].sum()),
        "average_pressure": float(r.mean()) if r.notna().any() else np.nan,
        "average_oli": float(observed["Operational_Load_Index"].mean()) if observed["Operational_Load_Index"].notna().any() else np.nan,
        "congestion_share": float(congestion.mean() * 100) if len(congestion) else np.nan,
        "idle_share": float(idle.mean() * 100) if len(idle) else np.nan,
        "variability_cv": float(cv) if pd.notna(cv) else np.nan,
        "peak_strain_duration_minutes": peak_run * minutes,
        "peak_strain_duration_hours": peak_run * minutes / 60,
        "sustained_idle_count": int(observed["Sustained_Idle"].sum()),
        "observed_intervals": int(len(observed)),
        "missing_intervals": int((~intervals["Has_Recorded_Data"]).sum()),
    }

def render_sidebar(df):
    st.sidebar.header("Dashboard Controls")
    min_date, max_date = df["Date"].min(), df["Date"].max()
    if "date_range" not in st.session_state:
        st.session_state.date_range = (min_date, max_date)
    else:
        cur = st.session_state.date_range
        if not isinstance(cur, (tuple, list)) or len(cur) != 2:
            st.session_state.date_range = (min_date, max_date)
        else:
            start = max(min_date, cur[0])
            end = min(max_date, cur[1])
            st.session_state.date_range = (start, end if end >= start else max_date)
    st.sidebar.date_input("Select date range", min_value=min_date, max_value=max_date, key="date_range")
    st.sidebar.radio("Time granularity", ["15-min", "Hourly", "Daily"], index=1, key="granularity")
    st.sidebar.divider()
    st.sidebar.subheader("Operational thresholds")
    st.sidebar.slider("High-pressure threshold (%)", 10, 100, CONGESTION_DEFAULT, 5, key="congestion_threshold")
    st.sidebar.slider("Low-activity threshold (%)", 0, 50, IDLE_DEFAULT, 5, key="idle_threshold")
    st.sidebar.number_input("Intervals for sustained condition", 2, 24, SUSTAINED_DEFAULT, 1, key="sustained_intervals")
    st.sidebar.checkbox("Show rolling-average trend", value=True, key="show_rolling")
    st.sidebar.caption("Filters are shared across all dashboard pages.")
    st.sidebar.caption("Benchmark: 1,000 redemptions per selected interval; not verified vessel capacity.")

def get_context():
    path = get_data_path()
    if not path.exists():
        st.error(f"Dataset not found: {DEFAULT_DATA_FILE}. Place the original CSV beside fairy.py and utils.py.")
        st.stop()
    try:
        raw = load_raw_data(str(path), path.stat().st_mtime_ns)
        df, quality = prepare_data(raw)
    except Exception as exc:
        st.error(f"Could not load the dataset: {exc}")
        st.stop()
    render_sidebar(df)
    start_date, end_date = st.session_state.date_range
    filtered = df[(df["Date"] >= start_date) & (df["Date"] <= end_date)].copy()
    if filtered.empty:
        st.warning("No valid records are available for the selected date range.")
        st.stop()
    granularity = st.session_state.granularity
    intervals = aggregate_intervals(filtered, GRANULARITY_MAP[granularity])
    intervals = add_operational_flags(intervals, st.session_state.congestion_threshold,
                                      st.session_state.idle_threshold, st.session_state.sustained_intervals)
    return {
        "path": path, "raw": raw, "df": df, "quality": quality, "filtered": filtered,
        "intervals": intervals, "granularity": granularity, "start_date": start_date,
        "end_date": end_date, "congestion_threshold": st.session_state.congestion_threshold,
        "idle_threshold": st.session_state.idle_threshold,
        "sustained_intervals": st.session_state.sustained_intervals,
        "show_rolling": st.session_state.show_rolling,
    }

def page_header(title, subtitle):
    st.title(title)
    st.caption(subtitle)

def fmt(value, digits=2, suffix=""):
    return "N/A" if value is None or pd.isna(value) else f"{value:,.{digits}f}{suffix}"
