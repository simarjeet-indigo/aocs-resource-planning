

## previsiou iteration 

# """
# pages/3_Multi_Flight.py
# Multi Flight Rules — Check-in counter planning.
# Smoothing: Raw / Rolling Average / Rolling Maximum
# Cap: Min / Max counter constraints
# Settings persist across page navigation via session state.
# """

# import streamlit as st
# import pandas as pd
# import numpy as np
# import plotly.graph_objects as go
# import sys, os

# sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# from shared.session_state import (
#     init_session_state,
#     KEY_FILTERED_FLIGHTS, KEY_SELECTED_STATION,
#     KEY_SELECTED_DAY, KEY_EQUIPMENT_CAP,
#     KEY_CHECKIN_VIEW_MODE, KEY_CHECKIN_WINDOW,
#     KEY_CHECKIN_APPLY_CAP, KEY_CHECKIN_MIN_COUNTERS,
#     KEY_CHECKIN_MAX_COUNTERS,
# )
# from shared.flight_classifier import FREQ_DAY_MAP
# from shared.timeline import (
#     aggregate_peaks, get_peak_summary,
#     build_output_grid, MINUTES_IN_DAY,
#     rolling_average, rolling_maximum,
#     apply_cap,bucket_minimum
# )
# from shared.checkin import build_checkin_timeline

# st.set_page_config(
#     page_title="Multi Flight Rules | Manpower Planner",
#     page_icon="✈️",
#     layout="wide",
# )

# init_session_state()

# st.title("👥 Multi Flight Rules — Check-in")
# st.markdown("---")

# # ── Guards ─────────────────────────────────────────────────────────────────────
# flights   = st.session_state[KEY_FILTERED_FLIGHTS]
# station   = st.session_state[KEY_SELECTED_STATION]
# day_num   = st.session_state[KEY_SELECTED_DAY]
# equip_cap = st.session_state[KEY_EQUIPMENT_CAP]

# if flights is None or flights.empty:
#     st.warning("⚠️ No flights loaded. Please go to **Upload Schedule** first.")
#     st.stop()

# day_label = FREQ_DAY_MAP.get(str(day_num), day_num)
# st.markdown(f"**Station:** `{station}` &nbsp;|&nbsp; **Day:** `{day_label}`")
# st.markdown("---")

# # ── Global check-in settings ───────────────────────────────────────────────────
# st.markdown("### ⚙️ Global Check-in Settings")

# col1, col2 = st.columns(2)
# with col1:
#     open_offset  = st.number_input(
#         "Window Open (D - X mins)",
#         min_value=60, max_value=300, value=180, step=5,
#         help="Check-in opens this many minutes before departure"
#     )
#     close_offset = st.number_input(
#         "Window Close (D - X mins)",
#         min_value=0, max_value=120, value=45, step=5,
#         help="Check-in closes this many minutes before departure"
#     )

# with col2:
#     st.markdown("**Phase Traffic % (must sum to 100)**")
#     p1 = st.number_input("Phase 1 %", min_value=0, max_value=100, value=20, step=5)
#     p2 = st.number_input("Phase 2 %", min_value=0, max_value=100, value=50, step=5)
#     p3 = st.number_input("Phase 3 %", min_value=0, max_value=100, value=30, step=5)

#     total_pct = p1 + p2 + p3
#     if total_pct != 100:
#         st.error(f"⚠️ Phase % sum to {total_pct}% — must be 100%")
#     else:
#         st.success("✅ Phases sum to 100%")

# st.markdown("---")

# # ── Per-equipment config ───────────────────────────────────────────────────────
# st.markdown("### ✈️ Per-Equipment Settings")
# st.caption(
#     "Only equipment types in today's flights shown. "
#     "Capacity is read-only from equipment mapping."
# )

# equip_col = next(
#     (c for c in ["Equip", "equip", "Equipment"] if c in flights.columns), None
# )
# if equip_col is None:
#     st.error("Cannot find Equip column in flights data.")
#     st.stop()

# present_equip = sorted([
#     e for e in
#     flights[equip_col].dropna().astype(str).str.strip().str.upper().unique()
#     if e in equip_cap
# ])

# if not present_equip:
#     st.warning("No recognised equipment types found in today's flights.")
#     st.stop()

# equip_df = pd.DataFrame([{
#     "Equipment"            : e,
#     "Capacity"             : equip_cap[e],
#     "Load Factor (%)"      : 85,
#     "Processing Time (sec)": 70,
#     "Max Wait (min)"       : 8,
# } for e in present_equip])

# edited_equip = st.data_editor(
#     equip_df,
#     column_config={
#         "Equipment"            : st.column_config.TextColumn("Equipment", disabled=True),
#         "Capacity"             : st.column_config.NumberColumn("Capacity", disabled=True),
#         "Load Factor (%)"      : st.column_config.NumberColumn(
#             "Load Factor (%)", min_value=1, max_value=100, step=1
#         ),
#         "Processing Time (sec)": st.column_config.NumberColumn(
#             "Processing Time (sec)", min_value=10, max_value=300, step=5
#         ),
#         "Max Wait (min)"       : st.column_config.NumberColumn(
#             "Max Wait (min)", min_value=1, max_value=30, step=1
#         ),
#     },
#     use_container_width=True,
#     hide_index=True,
#     key="equip_config_editor",
# )

# equip_overrides = {
#     str(row["Equipment"]).upper(): {
#         "load_factor"  : float(row["Load Factor (%)"]) / 100.0,
#         "proc_time_sec": float(row["Processing Time (sec)"]),
#         "max_wait_min" : float(row["Max Wait (min)"]),
#     }
#     for _, row in edited_equip.iterrows()
# }

# st.markdown("---")

# if total_pct != 100:
#     st.warning("Fix phase percentages before computing headcount.")
#     st.stop()

# # ── Build checkin config ───────────────────────────────────────────────────────
# checkin_config = {
#     "open_offset"  : open_offset,
#     "close_offset" : close_offset,
#     "traffic"      : [p1 / 100, p2 / 100, p3 / 100],
#     "proc_time_sec": 70,
#     "load_factor"  : 0.85,
# }

# # ── Compute raw timeline ───────────────────────────────────────────────────────
# timelines = build_checkin_timeline(
#     classified_flights = flights,
#     equipment_capacity = equip_cap,
#     checkin_config     = checkin_config,
#     equip_overrides    = equip_overrides,
# )

# if not timelines:
#     st.info("No check-in headcount computed.")
#     st.stop()

# raw_counts = timelines["Check-in"]["counts"].copy()

# # ── Headcount Preview ──────────────────────────────────────────────────────────
# st.markdown("### 📊 Headcount Preview")

# # ── Smoothing controls — read defaults from session state ──────────────────────
# ctrl_col1, ctrl_col2 = st.columns([2, 2])

# view_mode_options = ["Raw", "Rolling Average", "Rolling Maximum","Bucket Minimum"]

# with ctrl_col1:
#     view_mode = st.radio(
#         "View Mode",
#         options=view_mode_options,
#         index=view_mode_options.index(
#             st.session_state.get(KEY_CHECKIN_VIEW_MODE, "Raw")
#         ),
#         help=(
#             "Raw = exact calculation.\n"
#             "Rolling Average = cost-efficient flattened curve.\n"
#             "Rolling Maximum = safety-first, never under-staffs."
#             "Bucket Minimu = cost optimised may under-staff during spikes."
#         )
#     )

# with ctrl_col2:
#     window_min = st.slider(
#         "Smoothing Window (mins)",
#         min_value=5, max_value=120, step=5,
#         value=st.session_state.get(KEY_CHECKIN_WINDOW, 30),
#         disabled=(view_mode == "Raw"),
#         help="Window size for smoothing. Larger = smoother curve."
#     )

# # Save smoothing to session state
# st.session_state[KEY_CHECKIN_VIEW_MODE] = view_mode
# st.session_state[KEY_CHECKIN_WINDOW]    = window_min

# # ── Counter constraints — read defaults from session state ─────────────────────
# st.markdown("#### 🔢 Counter Constraints")
# st.caption(
#     "Applied after smoothing. "
#     "Leave max high if no physical constraint at this station."
# )

# cap_col1, cap_col2, cap_col3 = st.columns(3)

# with cap_col1:
#     min_counters = st.number_input(
#         "Minimum Counters",
#         min_value=1, max_value=50, step=1,
#         value=st.session_state.get(KEY_CHECKIN_MIN_COUNTERS, 1),
#         help="Minimum counters open when check-in is active."
#     )

# with cap_col2:
#     max_counters = st.number_input(
#         "Maximum Counters",
#         min_value=1, max_value=100, step=1,
#         value=st.session_state.get(KEY_CHECKIN_MAX_COUNTERS, 50),
#         help="Physical counter limit at this station."
#     )

# with cap_col3:
#     apply_constraints = st.checkbox(
#         "Apply constraints",
#         value=st.session_state.get(KEY_CHECKIN_APPLY_CAP, False),
#         help="When checked, chart and grid show capped values."
#     )

# # Save cap settings to session state
# st.session_state[KEY_CHECKIN_APPLY_CAP]    = apply_constraints
# st.session_state[KEY_CHECKIN_MIN_COUNTERS] = min_counters
# st.session_state[KEY_CHECKIN_MAX_COUNTERS] = max_counters

# if apply_constraints and min_counters > max_counters:
#     st.error("⚠️ Minimum cannot be greater than Maximum.")
#     st.stop()

# st.markdown("---")

# # ── Compute smoothed + capped counts ──────────────────────────────────────────
# if view_mode == "Raw":
#     smoothed_counts = raw_counts.copy()
# elif view_mode == "Rolling Average":
#     smoothed_counts = rolling_average(raw_counts, window_min, "centered")
# elif view_mode == "Rolling Maximum":
#     smoothed_counts = rolling_maximum(raw_counts, window_min)
# else:
#     smoothed_counts = bucket_minimum(raw_counts,bucket_size= bucket_size)

# if apply_constraints:
#     capped_counts = apply_cap(smoothed_counts, min_counters, max_counters)
# else:
#     capped_counts = None

# # Final display counts
# display_counts = capped_counts if apply_constraints else smoothed_counts

# # ── Interval selector ──────────────────────────────────────────────────────────
# interval_options = {"1 Min": 1, "5 Min": 5, "15 Min": 15, "30 Min": 30, "1 Hour": 60}
# selected_label   = st.select_slider(
#     "View interval",
#     options=list(interval_options.keys()),
#     value="15 Min",
# )
# interval_min = interval_options[selected_label]

# # ── Aggregate for chart ────────────────────────────────────────────────────────
# def _agg(counts, interval):
#     if interval == 1:
#         return counts.tolist()
#     return aggregate_peaks(counts, interval).tolist()

# n_buckets   = MINUTES_IN_DAY // interval_min
# time_labels = [
#     f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
#     for i in range(n_buckets)
# ]

# raw_vals      = _agg(raw_counts, interval_min)
# smoothed_vals = _agg(smoothed_counts, interval_min)
# capped_vals   = _agg(capped_counts, interval_min) if apply_constraints else None

# # Trim to active hours only
# active_idx = [i for i, v in enumerate(raw_vals) if v > 0]
# if active_idx:
#     first_i = max(0, active_idx[0] - 2)
#     last_i  = min(n_buckets - 1, active_idx[-1] + 2)
# else:
#     first_i, last_i = 0, n_buckets - 1

# time_trim     = time_labels[first_i: last_i + 1]
# raw_trim      = raw_vals[first_i: last_i + 1]
# smoothed_trim = smoothed_vals[first_i: last_i + 1]
# capped_trim   = capped_vals[first_i: last_i + 1] if apply_constraints else None

# # ── Build chart ────────────────────────────────────────────────────────────────
# fig = go.Figure()

# # Raw line — always visible
# fig.add_trace(go.Scatter(
#     x       = time_trim,
#     y       = raw_trim,
#     mode    = "lines",
#     name    = "Raw",
#     line    = dict(color="#3498DB", width=1.5, dash="dot"),
#     opacity = 0.7,
# ))

# # Raw peak annotation
# if raw_trim:
#     raw_peak_val = max(raw_trim)
#     raw_peak_idx = raw_trim.index(raw_peak_val)
#     fig.add_annotation(
#         x           = time_trim[raw_peak_idx],
#         y           = raw_peak_val,
#         text        = f"<b>Raw Peak: {raw_peak_val}</b>",
#         showarrow   = True,
#         arrowhead   = 2,
#         arrowcolor  = "#3498DB",
#         font        = dict(color="#3498DB", size=11),
#         bgcolor     = "white",
#         bordercolor = "#3498DB",
#         borderwidth = 1,
#         ax          = 0,
#         ay          = -40,
#     )

# # Smoothed line — when not Raw mode
# if view_mode == "Bucket Minimum":
#     bucket_size = st.slider(
#         "Bucket Size(mins)", 
#         min_value=5, max_val = 60, value = 15, step = 5, 
#         help="Size of each bucket. Minimum value within bucket is used."
#     )
# else:
#     bucket_size = 15


# if view_mode != "Raw":
#     smooth_label = (
#         f"Rolling Avg ({window_min} min)"
#         if view_mode == "Rolling Average"
#         else f"Rolling Max ({window_min} min)"
#     )
#     fig.add_trace(go.Scatter(
#         x       = time_trim,
#         y       = smoothed_trim,
#         mode    = "lines",
#         name    = smooth_label,
#         line    = dict(color="#E74C3C", width=2),
#         opacity = 0.85,
#     ))

#     if smoothed_trim:
#         sm_peak_val = max(smoothed_trim)
#         sm_peak_idx = smoothed_trim.index(sm_peak_val)
#         fig.add_annotation(
#             x           = time_trim[sm_peak_idx],
#             y           = sm_peak_val,
#             text        = f"<b>Smoothed Peak: {sm_peak_val}</b>",
#             showarrow   = True,
#             arrowhead   = 2,
#             arrowcolor  = "#E74C3C",
#             font        = dict(color="#E74C3C", size=11),
#             bgcolor     = "white",
#             bordercolor = "#E74C3C",
#             borderwidth = 1,
#             ax          = 0,
#             ay          = -65,
#         )

# # Capped line + ceiling/floor lines
# if apply_constraints and capped_trim:
#     fig.add_trace(go.Scatter(
#         x         = time_trim,
#         y         = capped_trim,
#         mode      = "lines",
#         name      = f"Capped (max={max_counters})",
#         line      = dict(color="#27AE60", width=2.5),
#         fill      = "tozeroy",
#         fillcolor = "rgba(39,174,96,0.08)",
#     ))

#     cap_peak_val = max(capped_trim)
#     cap_peak_idx = capped_trim.index(cap_peak_val)
#     fig.add_annotation(
#         x           = time_trim[cap_peak_idx],
#         y           = cap_peak_val,
#         text        = f"<b>Capped Peak: {cap_peak_val}</b>",
#         showarrow   = True,
#         arrowhead   = 2,
#         arrowcolor  = "#27AE60",
#         font        = dict(color="#27AE60", size=11),
#         bgcolor     = "white",
#         bordercolor = "#27AE60",
#         borderwidth = 1,
#         ax          = 0,
#         ay          = -90,
#     )

#     # Max ceiling line
#     fig.add_hline(
#         y                   = max_counters,
#         line_dash           = "dash",
#         line_color          = "#7F8C8D",
#         line_width          = 1.5,
#         annotation_text     = f"Max: {max_counters}",
#         annotation_position = "top right",
#         annotation_font     = dict(color="#7F8C8D", size=11),
#     )

#     # Min floor line — only if min > 1
#     if min_counters > 1:
#         fig.add_hline(
#             y                   = min_counters,
#             line_dash           = "dot",
#             line_color          = "#7F8C8D",
#             line_width          = 1,
#             annotation_text     = f"Min: {min_counters}",
#             annotation_position = "bottom right",
#             annotation_font     = dict(color="#7F8C8D", size=11),
#         )

# fig.update_layout(
#     height        = 400,
#     xaxis         = dict(
#         title     = "Time of Day",
#         tickangle = -45,
#         showgrid  = True,
#         gridcolor = "#EEEEEE",
#     ),
#     yaxis         = dict(
#         title     = "Counters Required",
#         dtick     = 1,
#         showgrid  = True,
#         gridcolor = "#EEEEEE",
#     ),
#     legend        = dict(
#         orientation = "h",
#         yanchor     = "bottom",
#         y           = 1.02,
#         xanchor     = "right",
#         x           = 1,
#     ),
#     plot_bgcolor  = "#FAFAFA",
#     paper_bgcolor = "#FFFFFF",
#     margin        = dict(l=60, r=20, t=80, b=80),
#     hovermode     = "x unified",
# )

# st.plotly_chart(fig, use_container_width=True)

# # ── Peak summary table ─────────────────────────────────────────────────────────
# st.markdown("#### 🏆 Peak Summary")

# raw_peaks    = get_peak_summary(raw_counts)
# smooth_peaks = get_peak_summary(smoothed_counts)
# summary_data = {
#     "Interval" : list(raw_peaks.keys()),
#     "Raw Peak" : list(raw_peaks.values()),
# }

# if view_mode != "Raw":
#     summary_data[f"{view_mode} Peak"] = list(smooth_peaks.values())

# if apply_constraints:
#     cap_peaks = get_peak_summary(capped_counts)
#     summary_data[f"Capped Peak (max={max_counters})"] = list(cap_peaks.values())

# summary_df = pd.DataFrame(summary_data).set_index("Interval")

# def _hl_summary(row):
#     if row.name == "1 Min":
#         return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
#     return [""] * len(row)

# st.dataframe(
#     summary_df.style.apply(_hl_summary, axis=1),
#     use_container_width=True,
# )

# # ── Phase breakdown (collapsible) ──────────────────────────────────────────────
# with st.expander("📋 Phase Breakdown by Flight", expanded=False):
#     st.caption(
#         "Internal calculation reference. "
#         "Shows counters per phase per flight."
#     )
#     windows = timelines["Check-in"]["windows"]
#     if windows:
#         wdf          = pd.DataFrame(windows)
#         wdf["Start"] = wdf["start_min"].apply(
#             lambda m: f"{int(m) % 1440 // 60:02d}:{int(m) % 1440 % 60:02d}"
#             if pd.notna(m) else "—"
#         )
#         wdf["End"]   = wdf["end_min"].apply(
#             lambda m: f"{int(m) % 1440 // 60:02d}:{int(m) % 1440 % 60:02d}"
#             if pd.notna(m) else "—"
#         )
#         wdf["Phase %"] = wdf["phase_pct"].apply(lambda x: f"{int(x*100)}%")
#         wdf["Pax"]     = wdf.apply(
#             lambda r: int(
#                 equip_cap.get(r["equip"], 0) * r["load_factor"] * r["phase_pct"]
#             ),
#             axis=1,
#         )
#         st.dataframe(
#             wdf.rename(columns={
#                 "flight"  : "Flight",
#                 "equip"   : "Equip",
#                 "phase"   : "Phase",
#                 "counters": "Counters",
#             })[["Flight", "Equip", "Pax", "Phase", "Phase %",
#                 "Start", "End", "Counters"]],
#             use_container_width=True,
#             hide_index=True,
#         )

# # ── Detailed grid (collapsible) ────────────────────────────────────────────────
# with st.expander(f"🔢 Detailed Grid — {selected_label}", expanded=False):
#     grid_timelines = {
#         "Check-in": {
#             "counts"   : display_counts,
#             "spillover": timelines["Check-in"]["spillover"],
#             "windows"  : [],
#         }
#     }
#     try:
#         grid_df = build_output_grid(grid_timelines, interval_min=interval_min)
#         if not grid_df.empty:
#             grid_df = grid_df.astype(str)

#             def _hl_grid(row):
#                 if row.name == "SUM":
#                     return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
#                 elif row.name == "Task":
#                     return ["background-color: #34495e; color: white;"] * len(row)
#                 elif row.name in ["1 Hour", "30 Mins", "15 Mins", "5 Mins"]:
#                     return ["background-color: #eaf0fb; color: #2c3e50; font-weight: bold;"] * len(row)
#                 return [""] * len(row)

#             st.dataframe(
#                 grid_df.style.apply(_hl_grid, axis=1),
#                 use_container_width=True,
#                 height=400,
#             )
#     except Exception as e:
#         st.warning(f"Grid display error: {e}")

# # ── Overnight notice ───────────────────────────────────────────────────────────
# if timelines["Check-in"]["spillover"].sum() > 0:
#     st.info(
#         "⏱️ **Overnight spillover detected** — "
#         "check-in windows crossing midnight carry over to next day on export."
#     )





"""
pages/3_Multi_Flight.py
Multi Flight Rules — Check-in counter planning.
Smoothing: Raw / Rolling Average / Rolling Maximum / Bucket Minimum
Cap: Min / Max counter constraints
Settings persist across page navigation via session state.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.ui import apply_global_styles



from shared.session_state import (
    init_session_state,
    KEY_FILTERED_FLIGHTS, KEY_SELECTED_STATION,
    KEY_SELECTED_DAY, KEY_EQUIPMENT_CAP,
    KEY_CHECKIN_VIEW_MODE, KEY_CHECKIN_WINDOW,
    KEY_CHECKIN_APPLY_CAP, KEY_CHECKIN_MIN_COUNTERS,
    KEY_CHECKIN_MAX_COUNTERS, KEY_CHECKIN_BUCKET_SIZE,
)
from shared.flight_classifier import FREQ_DAY_MAP
from shared.timeline import (
    aggregate_peaks, get_peak_summary,
    build_output_grid, MINUTES_IN_DAY,
    rolling_average, rolling_maximum,
    apply_cap, bucket_minimum,
)
from shared.checkin import build_checkin_timeline


st.set_page_config(
    page_title="Multi Flight Rules | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)

init_session_state()
apply_global_styles()

st.title("Multi Flight Rules — Check-in")
st.markdown("---")

# ── Guards ─────────────────────────────────────────────────────────────────────
flights   = st.session_state[KEY_FILTERED_FLIGHTS]
station   = st.session_state[KEY_SELECTED_STATION]
day_num   = st.session_state[KEY_SELECTED_DAY]
equip_cap = st.session_state[KEY_EQUIPMENT_CAP]

if flights is None or flights.empty:
    st.warning("⚠️ No flights loaded. Please go to **Upload Schedule** first.")
    st.stop()

day_label = FREQ_DAY_MAP.get(str(day_num), day_num)
st.markdown(f"**Station:** `{station}` &nbsp;|&nbsp; **Day:** `{day_label}`")
st.markdown("---")

# ── Global check-in settings ───────────────────────────────────────────────────
st.markdown("### ⚙️ Global Check-in Settings")

col1, col2 = st.columns(2)
with col1:
    open_offset  = st.number_input(
        "Window Open (D - X mins)",
        min_value=60, max_value=300, value=180, step=5,
        help="Check-in opens this many minutes before departure"
    )
    close_offset = st.number_input(
        "Window Close (D - X mins)",
        min_value=0, max_value=120, value=45, step=5,
        help="Check-in closes this many minutes before departure"
    )

with col2:
    st.markdown("**Phase Traffic % (must sum to 100)**")
    p1 = st.number_input("Phase 1 %", min_value=0, max_value=100, value=20, step=5)
    p2 = st.number_input("Phase 2 %", min_value=0, max_value=100, value=50, step=5)
    p3 = st.number_input("Phase 3 %", min_value=0, max_value=100, value=30, step=5)

    total_pct = p1 + p2 + p3
    if total_pct != 100:
        st.error(f"⚠️ Phase % sum to {total_pct}% — must be 100%")
    else:
        st.success("✅ Phases sum to 100%")

st.markdown("---")

# ── Per-equipment config ───────────────────────────────────────────────────────
st.markdown("### ✈️ Per-Equipment Settings")
st.caption(
    "Only equipment types in today's flights shown. "
    "Capacity is read-only from equipment mapping."
)

equip_col = next(
    (c for c in ["Equip", "equip", "Equipment"] if c in flights.columns), None
)
if equip_col is None:
    st.error("Cannot find Equip column in flights data.")
    st.stop()

present_equip = sorted([
    e for e in
    flights[equip_col].dropna().astype(str).str.strip().str.upper().unique()
    if e in equip_cap
])

if not present_equip:
    st.warning("No recognised equipment types found in today's flights.")
    st.stop()

equip_df = pd.DataFrame([{
    "Equipment"            : e,
    "Capacity"             : equip_cap[e],
    "Load Factor (%)"      : 85,
    "Processing Time (sec)": 70,
    "Max Wait (min)"       : 8,
} for e in present_equip])

edited_equip = st.data_editor(
    equip_df,
    column_config={
        "Equipment"            : st.column_config.TextColumn("Equipment", disabled=True),
        "Capacity"             : st.column_config.NumberColumn("Capacity", disabled=True),
        "Load Factor (%)"      : st.column_config.NumberColumn(
            "Load Factor (%)", min_value=1, max_value=100, step=1
        ),
        "Processing Time (sec)": st.column_config.NumberColumn(
            "Processing Time (sec)", min_value=10, max_value=300, step=5
        ),
        "Max Wait (min)"       : st.column_config.NumberColumn(
            "Max Wait (min)", min_value=1, max_value=30, step=1
        ),
    },
    use_container_width=True,
    hide_index=True,
    key="equip_config_editor",
)

equip_overrides = {
    str(row["Equipment"]).upper(): {
        "load_factor"  : float(row["Load Factor (%)"]) / 100.0,
        "proc_time_sec": float(row["Processing Time (sec)"]),
        "max_wait_min" : float(row["Max Wait (min)"]),
    }
    for _, row in edited_equip.iterrows()
}

st.markdown("---")

if total_pct != 100:
    st.warning("Fix phase percentages before computing headcount.")
    st.stop()

# ── Build checkin config ───────────────────────────────────────────────────────
checkin_config = {
    "open_offset"  : open_offset,
    "close_offset" : close_offset,
    "traffic"      : [p1 / 100, p2 / 100, p3 / 100],
    "proc_time_sec": 70,
    "load_factor"  : 0.85,
}

# ── Compute raw timeline ───────────────────────────────────────────────────────
timelines = build_checkin_timeline(
    classified_flights = flights,
    equipment_capacity = equip_cap,
    checkin_config     = checkin_config,
    equip_overrides    = equip_overrides,
)

if not timelines:
    st.info("No check-in headcount computed.")
    st.stop()

raw_counts = timelines["Check-in"]["counts"].copy()

# ── Headcount Preview ──────────────────────────────────────────────────────────
st.markdown("### 📊 Headcount Preview")

# ── Smoothing controls ─────────────────────────────────────────────────────────
view_mode_options = [
    "Raw",
    "Rolling Average",
    "Rolling Maximum",
    "Bucket Minimum",
]

ctrl_col1, ctrl_col2 = st.columns([2, 2])

with ctrl_col1:
    view_mode = st.radio(
        "View Mode",
        options=view_mode_options,
        index=view_mode_options.index(
            st.session_state.get(KEY_CHECKIN_VIEW_MODE, "Raw")
        ),
        help=(
            "Raw = exact calculation.\n"
            "Rolling Average = balanced, recommended.\n"
            "Rolling Maximum = safety-first, never under-staffs.\n"
            "Bucket Minimum = cost optimised, may under-staff during spikes."
        )
    )

with ctrl_col2:
    if view_mode in ["Rolling Average", "Rolling Maximum"]:
        window_min = st.slider(
            "Smoothing Window (mins)",
            min_value=5, max_value=120, step=5,
            value=st.session_state.get(KEY_CHECKIN_WINDOW, 30),
            help="Window size for smoothing."
        )
        bucket_size = st.session_state.get(KEY_CHECKIN_BUCKET_SIZE, 15)

    elif view_mode == "Bucket Minimum":
        bucket_size = st.slider(
            "Bucket Size (mins)",
            min_value=5, max_value=60, step=5,
            value=st.session_state.get(KEY_CHECKIN_BUCKET_SIZE, 15),
            help=(
                "Size of each bucket. "
                "Minimum value within bucket is deployed for the full bucket."
            )
        )
        window_min = st.session_state.get(KEY_CHECKIN_WINDOW, 30)

    else:  # Raw
        window_min  = st.session_state.get(KEY_CHECKIN_WINDOW, 30)
        bucket_size = st.session_state.get(KEY_CHECKIN_BUCKET_SIZE, 15)

# Bucket minimum warning
if view_mode == "Bucket Minimum":
    st.warning(
        "⚠️ **Bucket Minimum** takes the lowest counter value in each bucket. "
        "Spikes within the bucket are ignored — this may under-staff during "
        "peak minutes. Use Raw or Rolling Average as a reference."
    )

# Save smoothing settings to session state
st.session_state[KEY_CHECKIN_VIEW_MODE]   = view_mode
st.session_state[KEY_CHECKIN_WINDOW]      = window_min
st.session_state[KEY_CHECKIN_BUCKET_SIZE] = bucket_size

# ── Counter constraints ────────────────────────────────────────────────────────
st.markdown("#### 🔢 Counter Constraints")
st.caption(
    "Applied after smoothing. "
    "Leave max high if no physical constraint at this station."
)

cap_col1, cap_col2, cap_col3 = st.columns(3)

with cap_col1:
    min_counters = st.number_input(
        "Minimum Counters",
        min_value=1, max_value=50, step=1,
        value=st.session_state.get(KEY_CHECKIN_MIN_COUNTERS, 1),
        help="Minimum counters open when check-in is active."
    )

with cap_col2:
    max_counters = st.number_input(
        "Maximum Counters",
        min_value=1, max_value=100, step=1,
        value=st.session_state.get(KEY_CHECKIN_MAX_COUNTERS, 50),
        help="Physical counter limit at this station."
    )

with cap_col3:
    apply_constraints = st.checkbox(
        "Apply constraints",
        value=st.session_state.get(KEY_CHECKIN_APPLY_CAP, False),
        help="When checked, chart and grid show capped values."
    )

# Save cap settings to session state
st.session_state[KEY_CHECKIN_APPLY_CAP]    = apply_constraints
st.session_state[KEY_CHECKIN_MIN_COUNTERS] = min_counters
st.session_state[KEY_CHECKIN_MAX_COUNTERS] = max_counters

if apply_constraints and min_counters > max_counters:
    st.error("⚠️ Minimum cannot be greater than Maximum.")
    st.stop()

st.markdown("---")

# ── Compute smoothed + capped counts ──────────────────────────────────────────
if view_mode == "Raw":
    smoothed_counts = raw_counts.copy()
elif view_mode == "Rolling Average":
    smoothed_counts = rolling_average(raw_counts, window_min, "centered")
elif view_mode == "Rolling Maximum":
    smoothed_counts = rolling_maximum(raw_counts, window_min)
else:  # Bucket Minimum
    smoothed_counts = bucket_minimum(raw_counts, bucket_size)

if apply_constraints:
    capped_counts = apply_cap(smoothed_counts, min_counters, max_counters)
else:
    capped_counts = None

# Final display counts
display_counts = capped_counts if apply_constraints else smoothed_counts

# ── Interval selector ──────────────────────────────────────────────────────────
interval_options = {"1 Min": 1, "5 Min": 5, "15 Min": 15, "30 Min": 30, "1 Hour": 60}
selected_label   = st.select_slider(
    "View interval",
    options=list(interval_options.keys()),
    value="15 Min",
)
interval_min = interval_options[selected_label]

# ── Aggregate for chart ────────────────────────────────────────────────────────
def _agg(counts, interval):
    if interval == 1:
        return counts.tolist()
    return aggregate_peaks(counts, interval).tolist()

n_buckets   = MINUTES_IN_DAY // interval_min
time_labels = [
    f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
    for i in range(n_buckets)
]

raw_vals      = _agg(raw_counts, interval_min)
smoothed_vals = _agg(smoothed_counts, interval_min)
capped_vals   = _agg(capped_counts, interval_min) if apply_constraints else None

# Trim to active hours only
active_idx = [i for i, v in enumerate(raw_vals) if v > 0]
if active_idx:
    first_i = max(0, active_idx[0] - 2)
    last_i  = min(n_buckets - 1, active_idx[-1] + 2)
else:
    first_i, last_i = 0, n_buckets - 1

time_trim     = time_labels[first_i: last_i + 1]
raw_trim      = raw_vals[first_i: last_i + 1]
smoothed_trim = smoothed_vals[first_i: last_i + 1]
capped_trim   = capped_vals[first_i: last_i + 1] if apply_constraints else None

# ── Build chart ────────────────────────────────────────────────────────────────
fig = go.Figure()

# Raw line — always visible
fig.add_trace(go.Scatter(
    x       = time_trim,
    y       = raw_trim,
    mode    = "lines",
    name    = "Raw",
    line    = dict(color="#3498DB", width=1.5, dash="dot"),
    opacity = 0.7,
))

# Raw peak annotation
if raw_trim:
    raw_peak_val = max(raw_trim)
    raw_peak_idx = raw_trim.index(raw_peak_val)
    fig.add_annotation(
        x           = time_trim[raw_peak_idx],
        y           = raw_peak_val,
        text        = f"<b>Raw Peak: {raw_peak_val}</b>",
        showarrow   = True,
        arrowhead   = 2,
        arrowcolor  = "#3498DB",
        font        = dict(color="#3498DB", size=11),
        bgcolor     = "white",
        bordercolor = "#3498DB",
        borderwidth = 1,
        ax          = 0,
        ay          = -40,
    )

# Smoothed line — when not Raw mode
if view_mode != "Raw":
    if view_mode == "Rolling Average":
        smooth_label = f"Rolling Avg ({window_min} min)"
        smooth_color = "#E74C3C"
    elif view_mode == "Rolling Maximum":
        smooth_label = f"Rolling Max ({window_min} min)"
        smooth_color = "#8E44AD"
    else:
        smooth_label = f"Bucket Min ({bucket_size} min)"
        smooth_color = "#F39C12"

    fig.add_trace(go.Scatter(
        x       = time_trim,
        y       = smoothed_trim,
        mode    = "lines",
        name    = smooth_label,
        line    = dict(color=smooth_color, width=2),
        opacity = 0.85,
    ))

    if smoothed_trim:
        sm_peak_val = max(smoothed_trim)
        sm_peak_idx = smoothed_trim.index(sm_peak_val)
        fig.add_annotation(
            x           = time_trim[sm_peak_idx],
            y           = sm_peak_val,
            text        = f"<b>Smoothed Peak: {sm_peak_val}</b>",
            showarrow   = True,
            arrowhead   = 2,
            arrowcolor  = smooth_color,
            font        = dict(color=smooth_color, size=11),
            bgcolor     = "white",
            bordercolor = smooth_color,
            borderwidth = 1,
            ax          = 0,
            ay          = -65,
        )

# Capped line + ceiling/floor lines
if apply_constraints and capped_trim:
    fig.add_trace(go.Scatter(
        x         = time_trim,
        y         = capped_trim,
        mode      = "lines",
        name      = f"Capped (max={max_counters})",
        line      = dict(color="#27AE60", width=2.5),
        fill      = "tozeroy",
        fillcolor = "rgba(39,174,96,0.08)",
    ))

    cap_peak_val = max(capped_trim)
    cap_peak_idx = capped_trim.index(cap_peak_val)
    fig.add_annotation(
        x           = time_trim[cap_peak_idx],
        y           = cap_peak_val,
        text        = f"<b>Capped Peak: {cap_peak_val}</b>",
        showarrow   = True,
        arrowhead   = 2,
        arrowcolor  = "#27AE60",
        font        = dict(color="#27AE60", size=11),
        bgcolor     = "white",
        bordercolor = "#27AE60",
        borderwidth = 1,
        ax          = 0,
        ay          = -90,
    )

    # Max ceiling line
    fig.add_hline(
        y                   = max_counters,
        line_dash           = "dash",
        line_color          = "#7F8C8D",
        line_width          = 1.5,
        annotation_text     = f"Max: {max_counters}",
        annotation_position = "top right",
        annotation_font     = dict(color="#7F8C8D", size=11),
    )

    # Min floor line — only if min > 1
    if min_counters > 1:
        fig.add_hline(
            y                   = min_counters,
            line_dash           = "dot",
            line_color          = "#7F8C8D",
            line_width          = 1,
            annotation_text     = f"Min: {min_counters}",
            annotation_position = "bottom right",
            annotation_font     = dict(color="#7F8C8D", size=11),
        )

fig.update_layout(
    height        = 400,
    xaxis         = dict(
        title     = "Time of Day",
        tickangle = -45,
        showgrid  = True,
        gridcolor = "#EEEEEE",
    ),
    yaxis         = dict(
        title     = "Counters Required",
        dtick     = 1,
        showgrid  = True,
        gridcolor = "#EEEEEE",
    ),
    legend        = dict(
        orientation = "h",
        yanchor     = "bottom",
        y           = 1.02,
        xanchor     = "right",
        x           = 1,
    ),
    plot_bgcolor  = "#FAFAFA",
    paper_bgcolor = "#FFFFFF",
    margin        = dict(l=60, r=20, t=80, b=80),
    hovermode     = "x unified",
)

st.plotly_chart(fig, use_container_width=True)

# ── Peak summary table ─────────────────────────────────────────────────────────
st.markdown("#### 🏆 Peak Summary")

raw_peaks    = get_peak_summary(raw_counts)
smooth_peaks = get_peak_summary(smoothed_counts)
summary_data = {
    "Interval" : list(raw_peaks.keys()),
    "Raw Peak" : list(raw_peaks.values()),
}

if view_mode != "Raw":
    if view_mode == "Rolling Average":
        label = f"Rolling Avg Peak ({window_min} min)"
    elif view_mode == "Rolling Maximum":
        label = f"Rolling Max Peak ({window_min} min)"
    else:
        label = f"Bucket Min Peak ({bucket_size} min)"
    summary_data[label] = list(smooth_peaks.values())

if apply_constraints:
    cap_peaks = get_peak_summary(capped_counts)
    summary_data[f"Capped Peak (max={max_counters})"] = list(cap_peaks.values())

summary_df = pd.DataFrame(summary_data).set_index("Interval")

def _hl_summary(row):
    if row.name == "1 Min":
        return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
    return [""] * len(row)

st.dataframe(
    summary_df.style.apply(_hl_summary, axis=1),
    use_container_width=True,
)

# ── Phase breakdown (collapsible) ──────────────────────────────────────────────
with st.expander("📋 Phase Breakdown by Flight", expanded=False):
    st.caption(
        "Internal calculation reference. "
        "Shows counters per phase per flight."
    )
    windows = timelines["Check-in"]["windows"]
    if windows:
        wdf          = pd.DataFrame(windows)
        wdf["Start"] = wdf["start_min"].apply(
            lambda m: f"{int(m) % 1440 // 60:02d}:{int(m) % 1440 % 60:02d}"
            if pd.notna(m) else "—"
        )
        wdf["End"]   = wdf["end_min"].apply(
            lambda m: f"{int(m) % 1440 // 60:02d}:{int(m) % 1440 % 60:02d}"
            if pd.notna(m) else "—"
        )
        wdf["Phase %"] = wdf["phase_pct"].apply(lambda x: f"{int(x*100)}%")
        wdf["Pax"]     = wdf.apply(
            lambda r: int(
                equip_cap.get(r["equip"], 0) * r["load_factor"] * r["phase_pct"]
            ),
            axis=1,
        )
        st.dataframe(
            wdf.rename(columns={
                "flight"  : "Flight",
                "equip"   : "Equip",
                "phase"   : "Phase",
                "counters": "Counters",
            })[["Flight", "Equip", "Pax", "Phase", "Phase %",
                "Start", "End", "Counters"]],
            use_container_width=True,
            hide_index=True,
        )

# ── Detailed grid (collapsible) ────────────────────────────────────────────────
with st.expander(f"🔢 Detailed Grid — {selected_label}", expanded=False):
    grid_timelines = {
        "Check-in": {
            "counts"   : display_counts,
            "spillover": timelines["Check-in"]["spillover"],
            "windows"  : [],
        }
    }
    try:
        grid_df = build_output_grid(grid_timelines, interval_min=interval_min)
        if not grid_df.empty:
            grid_df = grid_df.astype(str)

            def _hl_grid(row):
                if row.name == "SUM":
                    return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
                elif row.name == "Task":
                    return ["background-color: #34495e; color: white;"] * len(row)
                elif row.name in ["1 Hour", "30 Mins", "15 Mins", "5 Mins"]:
                    return ["background-color: #eaf0fb; color: #2c3e50; font-weight: bold;"] * len(row)
                return [""] * len(row)

            st.dataframe(
                grid_df.style.apply(_hl_grid, axis=1),
                use_container_width=True,
                height=400,
            )
    except Exception as e:
        st.warning(f"Grid display error: {e}")

# ── Overnight notice ───────────────────────────────────────────────────────────
if timelines["Check-in"]["spillover"].sum() > 0:
    st.info(
        "⏱️ **Overnight spillover detected** — "
        "check-in windows crossing midnight carry over to next day on export."
    )