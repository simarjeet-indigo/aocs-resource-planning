"""
pages/2_Single_Flight.py
Single Flight Rules — editable rule table + chart + peak summary + grid.
"""
 
import streamlit as st
import pandas as pd
import numpy as np
import sys, os
 
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.ui import apply_global_styles


 
from shared.session_state import (
    init_session_state,
    KEY_FILTERED_FLIGHTS, KEY_RULES,
    KEY_SELECTED_STATION, KEY_SELECTED_DAY,
)
from shared.timeline import build_timelines, get_peak_summary, build_output_grid, aggregate_peaks, MINUTES_IN_DAY
from shared.flight_classifier import FREQ_DAY_MAP
# from shared.ui import apply_global_styles
st.set_page_config(
    page_title="Single Flight Rules | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)
 
init_session_state()
apply_global_styles()

# apply_global_styles()
 
st.title("Single Flight Rules")
st.markdown("---")
 
# ── Guard ─────────────────────────────────────────────────────────────────────
flights = st.session_state[KEY_FILTERED_FLIGHTS]
station = st.session_state[KEY_SELECTED_STATION]
day_num = st.session_state[KEY_SELECTED_DAY]
 
if flights is None or flights.empty:
    st.warning("⚠️ No flights loaded. Please go to **Upload Schedule** first.")
    st.stop()
 
day_label = FREQ_DAY_MAP.get(str(day_num), day_num)
st.markdown(f"**Station:** `{station}` &nbsp;|&nbsp; **Day:** `{day_label}`")
st.markdown("---")
 
# ── Rule table ────────────────────────────────────────────────────────────────
st.markdown("### ⚙️ Allocation Rules")
st.caption(
    "Each row is one rule. A flight can match multiple rows — all matching windows are applied. "
    "ARR/BASE fire for BASE flights. TURN fires for TURN flights."
)
 
rules_df = st.session_state[KEY_RULES].copy()
 
single_rules = rules_df[
    rules_df["Department"].astype(str).str.strip().str.lower() == "single"
].copy()
 
# Fix empty columns read as float
for col in ["Description", "Remarks", "Task Name","Department_Group"]:
    if col in single_rules.columns:
        single_rules[col] = single_rules[col].fillna("").astype(str)
 
# Drop Department column — this page is Single only
display_rules = single_rules.drop(columns=["Department"], errors="ignore")
 
column_config = {
    "Task Name": st.column_config.TextColumn(
        "Task Name", required=True, help="e.g. Ramp, Boarding Gate"
    ),
    "Description": st.column_config.TextColumn("Description"),
    "Orientation": st.column_config.SelectboxColumn(
        "Orientation",
        options=["ARR", "BASE", "TURN"],
        required=True,
        help="ARR = Base arrival, BASE = Base departure, TURN = Turnaround"
    ),
        "Department_Group": st.column_config.SelectboxColumn(
        "Department Group",
        options=["CS", "Ramp", "Security"],
        required=True,
        help="CS = Customer Service, Ramp = Ramp Operations, Security = Security"
),
    "Duration_Ref": st.column_config.SelectboxColumn(
        "Start Ref", options=["A", "D"], required=True,
        help="A = Arrival time, D = Departure time"
    ),
    "End_Ref": st.column_config.SelectboxColumn(
        "End Ref", options=["A", "D"], required=True,
        help="A = Arrival time, D = Departure time"
    ),
    "Duration_Start_Offset_Min": st.column_config.NumberColumn(
        "Start Offset (min)",
        min_value=-300, max_value=300, step=1, required=True,
        help="Negative = before reference. e.g. -15 means 15 min before ref"
    ),
    "Duration_End_Offset_Min": st.column_config.NumberColumn(
        "End Offset (min)",
        min_value=-300, max_value=300, step=1, required=True,
        help="0 = exactly at reference time. 20 = 20 min after ref"
    ),
    "Remarks": st.column_config.TextColumn("Remarks"),

 
}
 
edited = st.data_editor(
    display_rules,
    column_config=column_config,
    num_rows="dynamic",
    use_container_width=True,
    key="single_rules_editor",
)
 
# Add Department column back before saving to session
edited_with_dept = edited.copy()
edited_with_dept["Department"] = "Single"

if "Department_Group" not in edited_with_dept.columns:
    edited_with_dept["Department_Group"] = "CS"
 
other_rules = rules_df[
    rules_df["Department"].astype(str).str.strip().str.lower() != "single"
]
st.session_state[KEY_RULES] = pd.concat(
    [edited_with_dept, other_rules], ignore_index=True
)
 
# ── Compute timelines ─────────────────────────────────────────────────────────
timelines = build_timelines(flights, edited_with_dept, department_filter="Single")
 
if not timelines:
    st.info("No headcount computed. Check that rules match flight types in your schedule.")
    st.stop()
 
# ── Interval selector ─────────────────────────────────────────────────────────
st.markdown("---")
interval_options = {"1 Min": 1, "5 Min": 5, "15 Min": 15, "30 Min": 30, "1 Hour": 60}
selected_label = st.select_slider(
    "📅 View interval — controls how time is bucketed on the chart and grid",
    options=list(interval_options.keys()),
    value="15 Min",
)
interval_min = interval_options[selected_label]
st.caption(
    f"At **{selected_label}** resolution, each column shows the **peak headcount "
    f"within that {selected_label} window**. Wider intervals = higher peaks because "
    f"more flights may overlap within the bucket."
)
 
# ── Chart ─────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 📈 Headcount Over Day")
 
# Build chart data
n_buckets = len(range(0, MINUTES_IN_DAY, interval_min))
time_labels = [
    f"{m // 60:02d}:{m % 60:02d}"
    for m in range(0, MINUTES_IN_DAY, interval_min)
]
 
chart_data = pd.DataFrame({"Time": time_labels})
 
task_names = list(timelines.keys())
for task in task_names:
    counts = timelines[task]["counts"]
    if interval_min == 1:
        vals = counts.tolist()
    else:
        vals = aggregate_peaks(counts, interval_min).tolist()
    chart_data[task] = vals[:n_buckets]
 
# SUM line
chart_data["TOTAL"] = chart_data[task_names].sum(axis=1)
 
# Only show non-zero range on x axis
non_zero = chart_data[chart_data["TOTAL"] > 0]
if not non_zero.empty:
    first_idx = max(0, non_zero.index[0] - 4)
    last_idx  = min(len(chart_data) - 1, non_zero.index[-1] + 4)
    chart_data_display = chart_data.iloc[first_idx : last_idx + 1]
else:
    chart_data_display = chart_data
 
st.line_chart(
    chart_data_display.set_index("Time")[task_names + ["TOTAL"]],
    use_container_width=True,
    height=350,
)
st.caption("Solid lines = individual tasks. **TOTAL** = sum of all tasks at each interval.")
 
# ── Peak summary table ────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 🏆 Peak Headcount Summary")
st.caption("Maximum headcount required at any point in the day, per task.")
 
summary_rows = []
for task in task_names:
    peaks = get_peak_summary(timelines[task]["counts"])
    row = {"Task": task}
    row.update(peaks)
    summary_rows.append(row)
 
# Add total row
total_counts = sum(timelines[t]["counts"] for t in task_names)
total_peaks = get_peak_summary(total_counts)
total_row = {"Task": "TOTAL"}
total_row.update(total_peaks)
summary_rows.append(total_row)
 
summary_df = pd.DataFrame(summary_rows).set_index("Task")
 
def highlight_total(row):
    if row.name == "TOTAL":
        return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
    return [""] * len(row)
 
st.dataframe(
    summary_df.style.apply(highlight_total, axis=1),
    use_container_width=True,
)
 
# ── Grid (collapsible) ────────────────────────────────────────────────────────
st.markdown("---")
with st.expander(f"🔢 Detailed Grid — {selected_label} resolution", expanded=False):
    st.caption(
        "Each cell = peak headcount within that time bucket. "
        "Use this for manual tweaking or copying to Excel."
    )
    grid_df = build_output_grid(timelines, interval_min=interval_min)
 
    if not grid_df.empty:
        def highlight_grid_rows(row):
            if row.name == "SUM":
                return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
            elif row.name == "Task":
                return ["background-color: #34495e; color: white;"] * len(row)
            elif row.name in ["1 Hour", "30 Mins", "15 Mins", "5 Mins"]:
                return ["background-color: #eaf0fb; color: #2c3e50; font-weight: bold;"] * len(row)
            return [""] * len(row)
 
        st.dataframe(
            grid_df.style.apply(highlight_grid_rows, axis=1),
            use_container_width=True,
            height=400,
        )
 
# ── Overnight notice ──────────────────────────────────────────────────────────
overnight_tasks = [t for t, d in timelines.items() if d["spillover"].sum() > 0]
if overnight_tasks:
    st.info(
        f"⏱️ **Overnight spillover** detected for: {', '.join(overnight_tasks)}. "
        "This will be carried over to the next day on export."
    )