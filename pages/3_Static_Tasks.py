

"""
pages/3_Static_Tasks.py
Static Tasks — manual form entry + CSV upload + timeline grid.
"""
 
import streamlit as st
import pandas as pd
import numpy as np
import sys, os
 
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.ui import apply_global_styles


 
from shared.session_state import (
    init_session_state,
    KEY_STATIC_TASKS,
    KEY_SELECTED_STATION,
    KEY_SELECTED_DAY,
)
from shared.flight_classifier import FREQ_DAY_MAP
from shared.timeline import aggregate_peaks, get_peak_summary, build_output_grid, MINUTES_IN_DAY
from shared.static_helpers import build_static_timelines, time_to_minutes


 
st.set_page_config(
    page_title="Static Tasks | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)
 
init_session_state()
apply_global_styles()
 
st.title("Static Tasks")
st.markdown("---")
 
station   = st.session_state[KEY_SELECTED_STATION]
day_num   = st.session_state[KEY_SELECTED_DAY]
day_label = FREQ_DAY_MAP.get(str(day_num), day_num)
 
if not station:
    st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
    st.stop()
 
st.markdown(f"**Station:** `{station}` &nbsp;|&nbsp; **Day:** `{day_label}`")
st.markdown("---")
 
# ── CSV template download ─────────────────────────────────────────────────────
st.markdown("### 📥 Upload Static Tasks CSV")
 
template_csv = """Task Name,Description,Start Time,End Time,Headcount
Ticketing,Main ticketing counter,CS, 09:00,17:00,1
AOG Parking,Overnight parking duty,23:00,02:00,2
"""
 
st.download_button(
    label    = "⬇️ Download CSV Template",
    data     = template_csv,
    file_name= f"static_tasks_{station}_template.csv",
    mime     = "text/csv",
)
 
uploaded_csv = st.file_uploader(
    "Upload filled static tasks CSV (replaces current tasks)",
    type=["csv"],
)
 
if uploaded_csv is not None:
    try:
        df_upload = pd.read_csv(uploaded_csv)
        df_upload.columns = [c.strip() for c in df_upload.columns]
        required_cols = {"Task Name", "Start Time", "End Time", "Headcount","Department"}
        if not required_cols.issubset(set(df_upload.columns)):
            st.error(f"❌ CSV missing columns. Required: {required_cols}")
        else:
            if "Description" not in df_upload.columns:
                df_upload["Description"] = ""
            df_upload["Description"] = df_upload["Description"].fillna("")
            df_upload["Department"]  = df_upload["Department"].fillna("CS").astype(str).str.strip()
            df_upload["Task Name"]   = df_upload["Task Name"].astype(str).str.strip()
            df_upload["Start Time"]  = df_upload["Start Time"].astype(str).str.strip()
            df_upload["End Time"]    = df_upload["End Time"].astype(str).str.strip()
            df_upload["Headcount"]   = pd.to_numeric(
                df_upload["Headcount"], errors="coerce"
            ).fillna(1).astype(int)
            st.session_state[KEY_STATIC_TASKS] = df_upload.to_dict("records")
            st.success(f"✅ Loaded **{len(df_upload)}** static tasks from CSV.")
    except Exception as e:
        st.error(f"❌ Failed to read CSV: {e}")
 
st.markdown("---")
 
# ── Manual form ───────────────────────────────────────────────────────────────
st.markdown("### ➕ Add Task Manually")
 
with st.form("add_static_task", clear_on_submit=True):
    col1, col2, col3, col4, col5, col6 = st.columns([2, 2, 1, 1, 1, 1])
    with col1: f_name  = st.text_input("Task Name *", placeholder="e.g. Ticketing")
    with col2: f_desc  = st.text_input("Description", placeholder="optional")
    with col3: f_dept  = st.selectbox("Department *", options=["CS", "Ramp", "Security"])
    with col4: f_start = st.text_input("Start Time *", placeholder="HH:MM")
    with col5: f_end   = st.text_input("End Time *",   placeholder="HH:MM")
    with col6: f_hc    = st.number_input("Headcount *", min_value=1, max_value=50, value=1)
    
    submitted = st.form_submit_button("➕ Add Task")
    if submitted:
        errors = []
        if not f_name.strip():             errors.append("Task Name is required.")
        if time_to_minutes(f_start) is None: errors.append("Start Time must be HH:MM.")
        if time_to_minutes(f_end) is None:   errors.append("End Time must be HH:MM.")
        if errors:
            for e in errors: st.error(e)
        else:
            st.session_state[KEY_STATIC_TASKS].append({
                "Task Name"  : f_name.strip(),
                "Description": f_desc.strip(),
                "Department":f_dept,
                "Start Time" : f_start.strip(),
                "End Time"   : f_end.strip(),
                "Headcount"  : int(f_hc),
            })
            st.success(f"✅ Added **{f_name}**")
 
st.markdown("---")
 
# ── Current tasks table ───────────────────────────────────────────────────────
st.markdown("### 📋 Current Static Tasks")
tasks = st.session_state[KEY_STATIC_TASKS]
 
if not tasks:
    st.info("No static tasks yet. Add one above or upload a CSV.")
    st.stop()
 
cols = ["Task Name", "Description","Department", "Start Time", "End Time", "Headcount"]
tasks_df = pd.DataFrame(tasks)[cols] if tasks else pd.DataFrame(columns=cols)
 
for col in ["Task Name", "Description", "Start Time", "End Time"]:
    tasks_df[col] = tasks_df[col].fillna("").astype(str)

if "Department" not in tasks_df.columns:
    tasks_df["Department"] = "CS"
 
edited_tasks = st.data_editor(
    tasks_df,
    column_config={
        "Task Name"  : st.column_config.TextColumn("Task Name", required=True),
        "Description": st.column_config.TextColumn("Description"),
        "Department": st.column_config.SelectboxColumn(
            "Department",
        options=["CS", "Ramp", "Security"],
        required=True,
        ),
        "Start Time" : st.column_config.TextColumn("Start Time", help="HH:MM"),
        "End Time"   : st.column_config.TextColumn("End Time",   help="HH:MM e.g. 02:00 for next day"),
        "Headcount"  : st.column_config.NumberColumn("Headcount", min_value=1, max_value=50, step=1),
    },
    num_rows="dynamic",
    use_container_width=True,
    key="static_tasks_editor",
)
 
st.session_state[KEY_STATIC_TASKS] = edited_tasks.to_dict("records")
tasks = st.session_state[KEY_STATIC_TASKS]
 
# Overnight flag
overnight = [
    t["Task Name"] for t in tasks
    if time_to_minutes(str(t.get("End Time",""))) is not None
    and time_to_minutes(str(t.get("Start Time",""))) is not None
    and time_to_minutes(str(t["End Time"])) < time_to_minutes(str(t["Start Time"]))
]
if overnight:
    st.info(f"⏱️ **Overnight tasks:** {', '.join(overnight)} — will spill to next day on export.")
 
st.markdown("---")
 
# ── Headcount preview ─────────────────────────────────────────────────────────
st.markdown("### 📊 Headcount Preview")
timelines = build_static_timelines(tasks)
 
if not timelines:
    st.info("No valid tasks to compute. Check start/end time formats (HH:MM).")
    st.stop()
 
interval_options = {"1 Min": 1, "5 Min": 5, "15 Min": 15, "30 Min": 30, "1 Hour": 60}
selected_label   = st.select_slider("📅 View interval", options=list(interval_options.keys()), value="15 Min")
interval_min     = interval_options[selected_label]
 
task_names  = list(timelines.keys())
n_buckets   = MINUTES_IN_DAY // interval_min
time_labels = [f"{(i*interval_min)//60:02d}:{(i*interval_min)%60:02d}" for i in range(n_buckets)]
 
chart_data = pd.DataFrame({"Time": time_labels})
for task in task_names:
    counts = timelines[task]["counts"]
    vals   = counts.tolist() if interval_min == 1 else aggregate_peaks(counts, interval_min).tolist()
    chart_data[task] = vals[:n_buckets]
 
chart_data["TOTAL"] = chart_data[task_names].sum(axis=1)
 
non_zero = chart_data[chart_data["TOTAL"] > 0]
if not non_zero.empty:
    chart_data = chart_data.iloc[max(0, non_zero.index[0]-2) : min(len(chart_data)-1, non_zero.index[-1]+2)+1]
 
st.line_chart(chart_data.set_index("Time")[task_names + ["TOTAL"]], use_container_width=True, height=300)
 
# Peak summary
summary_rows = []
for task in task_names:
    peaks = get_peak_summary(timelines[task]["counts"])
    summary_rows.append({"Task": task, **peaks})
 
total_counts = sum(timelines[t]["counts"] for t in task_names)
summary_rows.append({"Task": "TOTAL", **get_peak_summary(total_counts)})
summary_df = pd.DataFrame(summary_rows).set_index("Task")
 
def _hl(row):
    if row.name == "TOTAL":
        return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
    return [""] * len(row)
 
st.dataframe(summary_df.style.apply(_hl, axis=1), use_container_width=True)
 
with st.expander(f"🔢 Detailed Grid — {selected_label}", expanded=False):
    grid_df = build_output_grid(timelines, interval_min=interval_min)
    if not grid_df.empty:
        def _hl_grid(row):
            if row.name == "SUM":
                return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
            elif row.name == "Task":
                return ["background-color: #34495e; color: white;"] * len(row)
            elif row.name in ["1 Hour", "30 Mins", "15 Mins", "5 Mins"]:
                return ["background-color: #eaf0fb; color: #2c3e50; font-weight: bold;"] * len(row)
            return [""] * len(row)
        st.dataframe(grid_df.style.apply(_hl_grid, axis=1), use_container_width=True, height=400)
 
