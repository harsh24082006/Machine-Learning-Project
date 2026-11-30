import streamlit as st
import pandas as pd
import plotly.express as px
from utils import get_context, page_header

st.set_page_config(page_title="Ferry Analytics | Data Quality", layout="wide")
ctx = get_context()
page_header("Data Quality & Validation", "Review source completeness, cleaning decisions and timestamp coverage.")
q = ctx["quality"]
cols = st.columns(4)
for col, label, key in zip(cols, ["Source rows", "Valid rows", "Exact duplicate rows", "Large timestamp gaps"],
                           ["total_rows", "valid_rows_after_cleaning", "exact_duplicate_rows", "large_timestamp_gaps"]):
    col.metric(label, f"{q[key]:,}")
st.subheader("Validation summary")
labels = {
    "invalid_timestamps": "Invalid timestamps", "missing_redemptions": "Missing redemption counts",
    "missing_sales": "Missing sales counts", "negative_redemptions": "Negative redemption counts",
    "negative_sales": "Negative sales counts", "exact_duplicate_rows": "Exact duplicate rows",
    "duplicate_timestamps": "Repeated timestamps (may be legitimate)", "non_integer_redemptions": "Non-integer redemption values",
    "non_integer_sales": "Non-integer sales values", "large_timestamp_gaps": "Large timestamp gaps (relative to median gap)"
}
summary = pd.DataFrame([{"Check": label, "Count": q[key]} for key, label in labels.items()])
st.dataframe(summary, use_container_width=True, hide_index=True)
med = q["median_timestamp_gap_minutes"]
st.write(f"Median gap between distinct timestamps: **{med:.2f} minutes**" if pd.notna(med) else "Median timestamp gap: unavailable.")
st.info("Exact duplicate rows are removed during cleaning. Repeated timestamps with different values are retained because they may represent distinct records. Large gaps are flagged relative to the dataset's median timestamp spacing; they are not automatically treated as confirmed missing ferry services.")
st.subheader("Cleaned data preview")
st.dataframe(ctx["filtered"].head(100), use_container_width=True)
st.download_button("Download filtered cleaned records", ctx["filtered"].to_csv(index=False).encode("utf-8"),
                   "ferry_cleaned_filtered.csv", "text/csv")
