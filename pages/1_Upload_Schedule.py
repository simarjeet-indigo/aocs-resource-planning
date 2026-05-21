"""
pages/1_Upload_Schedule.py
Step 1 — Upload flight schedule, filter by station & day, classify flights.
"""

import streamlit as st
import pandas as pd
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.session_state import (
    init_session_state,
    KEY_RAW_FLIGHTS, KEY_FILTERED_FLIGHTS,
    KEY_SELECTED_STATION, KEY_SELECTED_DAY,
)
from shared.flight_classifier import (
    classify_flights, get_stations, get_available_days, FREQ_DAY_MAP
)

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Upload Schedule | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)

init_session_state()

# ── Header ────────────────────────────────────────────────────────────────────
st.title("✈️ Manpower Planning — AO&CS")
st.subheader("Step 1: Upload Flight Schedule")
st.markdown("---")

# ── File Upload ───────────────────────────────────────────────────────────────
uploaded_file = st.file_uploader(
    "Upload flight schedule (Excel or CSV)",
    type=["xlsx", "xls", "csv","xlsb"],
    help="File must contain columns: Flt Num, Frequency, Equip, Arr Time From Prev Sta, Dept Sta, Dept Time, etc."
)

if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith(".csv"):
            raw_df = pd.read_csv(uploaded_file)
        elif uploaded_file.name.endswith(".xlsb"):
            raw_df = pd.read_excel(uploaded_file, engine="pyxlsb")
        else:
            raw_df = pd.read_excel(uploaded_file)

        raw_df.columns = [str(c).strip() for c in raw_df.columns]
        st.session_state[KEY_RAW_FLIGHTS] = raw_df
        st.success(f"✅ Loaded **{len(raw_df)}** rows from `{uploaded_file.name}`")

    except Exception as e:
        st.error(f"❌ Failed to read file: {e}")
        st.stop()

# ── Require upload before continuing ─────────────────────────────────────────
if st.session_state[KEY_RAW_FLIGHTS] is None:
    st.info("👆 Please upload a flight schedule to continue.")
    st.stop()

raw_df = st.session_state[KEY_RAW_FLIGHTS]

# ── Station + Day selectors ───────────────────────────────────────────────────
st.markdown("### Filter")

col1, col2 = st.columns(2)

with col1:
    stations = get_stations(raw_df)
    if not stations:
        st.error("Could not find 'Dept Sta' column. Check your file format.")
        st.stop()

    selected_station = st.selectbox(
        "📍 Select Station (Dept Sta)",
        options=stations,
        index=stations.index(st.session_state[KEY_SELECTED_STATION])
              if st.session_state[KEY_SELECTED_STATION] in stations else 0,
    )
    st.session_state[KEY_SELECTED_STATION] = selected_station

with col2:
    available_days = get_available_days(raw_df, selected_station)
    day_labels = {d: FREQ_DAY_MAP[d] for d in available_days}
    day_options = list(day_labels.keys())
    day_display = [f"{d} — {day_labels[d]}" for d in day_options]

    current_day = str(st.session_state[KEY_SELECTED_DAY])
    default_idx = day_options.index(current_day) if current_day in day_options else 0

    selected_display = st.selectbox(
        "📅 Select Day of Week",
        options=day_display,
        index=default_idx,
    )
    selected_day = day_options[day_display.index(selected_display)]
    st.session_state[KEY_SELECTED_DAY] = selected_day

# ── Classify flights ──────────────────────────────────────────────────────────
try:
    classified_df = classify_flights(raw_df, selected_station, selected_day)
    st.session_state[KEY_FILTERED_FLIGHTS] = classified_df
except ValueError as e:
    st.error(f"Classification error: {e}")
    st.stop()

# ── Summary metrics ───────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(f"### Results for **{selected_station}** — **{FREQ_DAY_MAP[selected_day]}**")

if classified_df.empty:
    st.warning("No flights found for this station and day combination.")
    st.stop()

total   = len(classified_df)
base    = (classified_df["flight_type"] == "BASE").sum()
turn    = (classified_df["flight_type"] == "TURN").sum()
unknown = (classified_df["flight_type"] == "UNKNOWN").sum()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Flights", total)
m2.metric("BASE Flights", base)
m3.metric("TURN Flights", turn)
if unknown > 0:
    m4.metric("⚠️ Unknown", unknown)

# ── Flight table ──────────────────────────────────────────────────────────────

# Convert raw serial time columns to readable HH:MM for display
def _serial_to_hhmm(val):
    try:
        val = float(val)
        total_minutes = round(val * 24 * 60)
        h = (total_minutes % 1440) // 60
        m = total_minutes % 60
        return f"{h:02d}:{m:02d}"
    except:
        return val
 
for col in ["Dept Time", "Arr Time From Prev Sta"]:
    if col in classified_df.columns:
        classified_df[col] = classified_df[col].apply(
            lambda v: _serial_to_hhmm(v) if isinstance(v, float) else v
        )
 
st.markdown("### Classified Flights")

# Pick display columns — only show what exists
display_candidates = [
    "Flt Num", "Equip", "Arriving From",
    "Arr Time From Prev Sta", "Dept Sta", "Dept Time",
    "Destination Sta", "arr_min", "dept_min", "aog_min", "flight_type"
]
display_cols = [c for c in display_candidates if c in classified_df.columns]

def _style_flight_type(val):
    if val == "BASE":
        return "background-color: #d4edda; color: #155724; font-weight: bold;"
    elif val == "TURN":
        return "background-color: #cce5ff; color: #004085; font-weight: bold;"
    elif val == "UNKNOWN":
        return "background-color: #fff3cd; color: #856404; font-weight: bold;"
    return ""

styled = (
    classified_df[display_cols]
    .style
    .map(_style_flight_type, subset=["flight_type"])
    .format({"arr_min": lambda x: f"{int(x//60):02d}:{int(x%60):02d}" if pd.notna(x) else "—",
             "dept_min": lambda x: f"{int(x//60):02d}:{int(x%60):02d}" if pd.notna(x) else "—",
             "aog_min": lambda x: f"{int(x)} min" if pd.notna(x) else "—"})
)
 

st.dataframe(styled, use_container_width=True, height=400)

# ── Overnight warning ─────────────────────────────────────────────────────────
# Flag flights departing late (possible overnight window spillover)
if "dept_min" in classified_df.columns:
    late_flights = classified_df[classified_df["dept_min"] >= 22 * 60]  # after 22:00
    if not late_flights.empty:
        st.info(
            f"⏱️ **{len(late_flights)} flight(s)** depart after 22:00. "
            "Allocation windows crossing midnight will automatically spill over to the next day."
        )

# ── Navigation hint ───────────────────────────────────────────────────────────
st.markdown("---")
st.success("✅ Schedule loaded and classified. Proceed to **Single Flight Rules** in the sidebar →")
