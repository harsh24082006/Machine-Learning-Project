FERRY CAPACITY & OPERATIONAL EFFICIENCY ANALYTICS
Final consolidated multipage Streamlit project

FILES
- fairy.py: main Overview page
- utils.py: shared data loading, validation, aggregation and KPI calculations
- pages/: five additional analytical pages (six pages total including Overview)
- requirements.txt: Python dependencies

DATASET SETUP
Place the original file named exactly:
Toronto Island Ferry Tickets.csv
in the same folder as fairy.py and utils.py.

Do not upload the CSV through the dashboard. The app reads the fixed local file.

INSTALL AND RUN (Windows)
1. Open Command Prompt in this project folder.
2. Run: python -m pip install -r requirements.txt
3. Run: streamlit run fairy.py

IMPORTANT INTERPRETATION
The 1,000 value is a user-defined benchmark in the analysis, not verified vessel capacity.
The source data does not contain ferry departure IDs, vessel assignments, departures per interval, or operating expenditure.
Therefore:
- Throughput benchmark is not actual vessel occupancy or fleet capacity utilization.
- Congestion Pressure Index is the percentage of observed intervals above the configured throughput threshold.
- Idle interval share is the percentage of observed intervals below the configured threshold.
- Peak strain duration is the longest consecutive run of observed high-pressure intervals multiplied by interval duration.
- Operational variability is reported as coefficient of variation (CV%), not as a validated operational efficiency score.
- Cost-based analysis cannot be performed without expenditure data.

DATA QUALITY HANDLING
Exact duplicate rows are removed. Repeated timestamps with differing values are retained.
Invalid timestamps, missing counts and negative counts are excluded from analytical records and reported in Data Quality.
Resampled bins without source records remain missing (NaN), rather than being assumed to have zero passengers.
Extreme values are flagged using a robust modified z-score (with an IQR fallback when MAD is zero); flagged values are retained and never automatically changed.
