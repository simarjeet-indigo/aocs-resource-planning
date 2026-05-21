"""
pages/4_Export.py
Export — preview all days + download Excel workbook.
"""

import streamlit as st
import pandas as pd
import numpy as np
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.session_state import (
    init_session_state,
    KEY_FILTERED_FLIGHTS, KEY_RULES,
    KEY_STATIC_TASKS, KEY_SELECTED_STATION, KEY_SELECTED_DAY,
    KEY_RAW_FLIGHTS,
)
from shared.flight_classifier import (
    classify_flights, get_available_days, FREQ_DAY_MAP
)
from shared.timeline import build_timelines, MINUTES_IN_DAY
from shared.exporter import build_excel, DAY_NAMES, _aggregate_hourly, HOUR_LABELS

st.set_page_config(
    page_title="Export | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)

init_session_state()

st.title("📤 Export Manpower Plan")
st.markdown("---")

# ── Guards ────────────────────────────────────────────────────────────────────
raw_df  = st.session_state[KEY_RAW_FLIGHTS]
station = st.session_state[KEY_SELECTED_STATION]
rules   = st.session_state[KEY_RULES]
tasks   = st.session_state[KEY_STATIC_TASKS]

if raw_df is None:
    st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
    st.stop()

if not station:
    st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
    st.stop()

st.markdown(f"**Station:** `{station}`")
st.markdown("---")

# ── Detect month from raw data ────────────────────────────────────────────────
month = "Unknown"
for col in ["Month", "month"]:
    if col in raw_df.columns:
        vals = raw_df[col].dropna().astype(str).unique()
        if len(vals) > 0:
            month = vals[0].strip()
        break

# ── Build timelines for ALL days ──────────────────────────────────────────────
available_days = get_available_days(raw_df, station)

if not available_days:
    st.error("No flights found for this station.")
    st.stop()

st.markdown("### 📅 Days Available")
day_cols = st.columns(7)
for i, d in enumerate(["1","2","3","4","5","6","7"]):
    label = FREQ_DAY_MAP[d][:3]
    if d in available_days:
        day_cols[i].success(f"✅ {label}")
    else:
        day_cols[i].info(f"— {label}")

st.markdown("---")

# ── Build static timelines (day-independent) ──────────────────────────────────
from shared.static_helpers import build_static_timelines
static_timelines = build_static_timelines(tasks) if tasks else {}

# ── Build single flight timelines per day ─────────────────────────────────────
single_rules = rules[
    rules["Department"].astype(str).str.strip().str.lower() == "single"
].copy()

with st.spinner("Computing headcount for all days..."):
    all_day_timelines = {}
    for day in available_days:
        try:
            classified = classify_flights(raw_df, station, day)
            if not classified.empty:
                tl = build_timelines(classified, single_rules, department_filter="Single")
                all_day_timelines[day] = tl
            else:
                all_day_timelines[day] = {}
        except Exception as e:
            st.warning(f"Could not compute Day {day}: {e}")
            all_day_timelines[day] = {}

st.success(f"✅ Computed headcount for **{len(available_days)}** days.")

# ── Summary preview ───────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 👁️ Summary Preview")
st.caption("Hourly peak headcount per task per day. Grand Total = sum of all hours.")

# Collect all task names across sections
all_static_tasks  = list(static_timelines.keys())
all_single_tasks  = sorted({
    task
    for day_tl in all_day_timelines.values()
    for task in day_tl.keys()
})

preview_rows = []

def _make_row(day, section, task_name, hourly):
    row = {
        "Day"       : DAY_NAMES.get(str(day), day),
        "Section"   : section,
        "Allocation": task_name,
    }
    for h, val in zip(HOUR_LABELS, hourly):
        row[h] = val if val > 0 else 0
    row["Grand Total"] = sum(hourly)
    return row

for day in available_days:
    # Static rows
    for task, tdata in static_timelines.items():
        counts = tdata["counts"] + tdata.get("spillover", np.zeros(MINUTES_IN_DAY, dtype=int))
        hourly = _aggregate_hourly(counts)
        preview_rows.append(_make_row(day, "Static", task, hourly))

    # Single rows
    for task, tdata in all_day_timelines.get(day, {}).items():
        hourly = _aggregate_hourly(tdata["counts"])
        preview_rows.append(_make_row(day, "Single Flight", task, hourly))

if preview_rows:
    preview_df = pd.DataFrame(preview_rows)

    # Day filter
    selected_preview_day = st.selectbox(
        "Filter preview by day",
        options=["All Days"] + [DAY_NAMES[d] for d in available_days],
    )

    if selected_preview_day != "All Days":
        preview_df = preview_df[preview_df["Day"] == selected_preview_day]

    # Section filter
    selected_section = st.selectbox(
        "Filter by section",
        options=["All Sections", "Static", "Single Flight"],
    )
    if selected_section != "All Sections":
        preview_df = preview_df[preview_df["Section"] == selected_section]

    # Style
    # def _style_section(row):
    #     if row["Section"] == "Static":
    #         return ["background-color: #D9E1F2;"] * len(row)
    #     elif row["Section"] == "Single Flight":
    #         return ["background-color: #E2EFDA;"] * len(row)
    #     return [""] * len(row)

    # display_df = preview_df.drop(columns=["Section"])

    # st.dataframe(
    #     display_df.style.apply(_style_section, axis=1),
    #     use_container_width=True,
    #     height=400,
    # )
    
    #############################
    
    # Style before dropping Section column
    section_series = preview_df["Section"].reset_index(drop=True)
    display_df = preview_df.drop(columns=["Section"]).reset_index(drop=True)
    
    def _style_section(row):
        section = section_series.iloc[row.name]

        if section == "Static":
            return ["background-color: #D9E1F2;"] * len(row)
        elif section == "Single Flight":
            return ["background-color: #E2EFDA;"] * len(row)

        return [""] * len(row)
    
    
    st.dataframe(
        display_df.style.apply(_style_section, axis=1),
        use_container_width=True,
        height=400,
    )
    
    #############################
    
    
    
    

    # Grand total summary row
    numeric_cols = HOUR_LABELS + ["Grand Total"]
    totals = preview_df[numeric_cols].sum()
    st.markdown(f"**Overall Grand Total (staff-hours): `{int(totals['Grand Total'])}`**")

else:
    st.info("No headcount data to preview. Configure rules on previous pages.")

# ── Export settings ───────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### ⚙️ Export Settings")

col1, col2 = st.columns(2)

with col1:
    interval_options = {
        "1 Hour" : 60,
        "30 Min" : 30,
        "15 Min" : 15,
        "5 Min"  : 5,
        "1 Min"  : 1,
    }
    selected_interval = st.selectbox(
        "Detail sheet column resolution",
        options=list(interval_options.keys()),
        index=0,
        help="Summary sheet is always 1-hour. This controls the per-day detail sheets."
    )
    interval_min = interval_options[selected_interval]

with col2:
    file_name = st.text_input(
        "File name",
        value=f"ManpowerPlan_{station}_{month}.xlsx",
    )

# ── Download button ───────────────────────────────────────────────────────────
st.markdown("---")

if st.button("🔄 Generate Excel", type="primary"):
    with st.spinner("Building Excel workbook..."):
        try:
            excel_bytes = build_excel(
                all_day_timelines = all_day_timelines,
                static_timelines  = static_timelines,
                available_days    = available_days,
                station           = station,
                month             = month,
                interval_min      = interval_min,
            )

            st.download_button(
                label     = "⬇️ Download Excel",
                data      = excel_bytes,
                file_name = file_name,
                mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.success("✅ Excel ready — click Download above.")

        except Exception as e:
            st.error(f"❌ Export failed: {e}")
            st.exception(e)
