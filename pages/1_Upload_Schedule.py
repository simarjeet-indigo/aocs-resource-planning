# """
# pages/1_Upload_Schedule.py
# Step 1 — Upload flight schedule, filter by station & day, classify flights.
# Includes Plotly Gantt chart with AOG view and Check-in window view.
# """

# import streamlit as st
# import pandas as pd
# import numpy as np
# import plotly.graph_objects as go
# import sys, os

# sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# from shared.session_state import (
#     init_session_state,
#     KEY_RAW_FLIGHTS, KEY_FILTERED_FLIGHTS,
#     KEY_SELECTED_STATION, KEY_SELECTED_DAY,
# )
# from shared.flight_classifier import (
#     classify_flights, get_stations, get_available_days, FREQ_DAY_MAP
# )

# st.set_page_config(
#     page_title="Upload Schedule | Manpower Planner",
#     page_icon="✈️",
#     layout="wide",
# )

# init_session_state()

# st.title("✈️ Manpower Planning — AO&CS")
# st.subheader("Step 1: Upload Flight Schedule")
# st.markdown("---")

# # ── File Upload ────────────────────────────────────────────────────────────────
# uploaded_file = st.file_uploader(
#     "Upload flight schedule (Excel or CSV)",
#     type=["xlsx", "xls", "xlsb", "csv"],
#     help="Supports .xlsx, .xlsb, .xls and .csv formats"
# )

# if uploaded_file is not None:
#     try:
#         if uploaded_file.name.endswith(".csv"):
#             raw_df = pd.read_csv(uploaded_file)
#         elif uploaded_file.name.endswith(".xlsb"):
#             raw_df = pd.read_excel(uploaded_file, engine="pyxlsb")
#         else:
#             raw_df = pd.read_excel(uploaded_file)

#         raw_df.columns = [str(c).strip() for c in raw_df.columns]
#         st.session_state[KEY_RAW_FLIGHTS] = raw_df
#         st.success(f"✅ Loaded **{len(raw_df)}** rows from `{uploaded_file.name}`")

#     except Exception as e:
#         st.error(f"❌ Failed to read file: {e}")
#         st.stop()

# if st.session_state[KEY_RAW_FLIGHTS] is None:
#     st.info("👆 Please upload a flight schedule to continue.")
#     st.stop()

# raw_df = st.session_state[KEY_RAW_FLIGHTS]

# # ── Serial time fix for xlsb ───────────────────────────────────────────────────
# def _serial_to_hhmm(val):
#     try:
#         val = float(val)
#         total_minutes = round(val * 24 * 60)
#         h = (total_minutes % 1440) // 60
#         m = total_minutes % 60
#         return f"{h:02d}:{m:02d}"
#     except Exception:
#         return val

# # ── Station + Day selectors ────────────────────────────────────────────────────
# st.markdown("### Filter")
# col1, col2 = st.columns(2)

# with col1:
#     stations = get_stations(raw_df)
#     if not stations:
#         st.error("Could not find 'Dept Sta' column. Check your file format.")
#         st.stop()

#     selected_station = st.selectbox(
#         "📍 Select Station (Dept Sta)",
#         options=stations,
#         index=stations.index(st.session_state[KEY_SELECTED_STATION])
#               if st.session_state[KEY_SELECTED_STATION] in stations else 0,
#     )
#     st.session_state[KEY_SELECTED_STATION] = selected_station

# with col2:
#     available_days = get_available_days(raw_df, selected_station)
#     day_labels  = {d: FREQ_DAY_MAP[d] for d in available_days}
#     day_options = list(day_labels.keys())
#     day_display = [f"{d} — {day_labels[d]}" for d in day_options]

#     current_day = str(st.session_state[KEY_SELECTED_DAY])
#     default_idx = day_options.index(current_day) if current_day in day_options else 0

#     selected_display = st.selectbox(
#         "📅 Select Day of Week",
#         options=day_display,
#         index=default_idx,
#     )
#     selected_day = day_options[day_display.index(selected_display)]
#     st.session_state[KEY_SELECTED_DAY] = selected_day

# # ── Classify flights ───────────────────────────────────────────────────────────
# try:
#     classified_df = classify_flights(raw_df, selected_station, selected_day)
#     st.session_state[KEY_FILTERED_FLIGHTS] = classified_df
# except ValueError as e:
#     st.error(f"Classification error: {e}")
#     st.stop()

# st.markdown("---")
# st.markdown(f"### Results for **{selected_station}** — **{FREQ_DAY_MAP[selected_day]}**")

# if classified_df.empty:
#     st.warning("No flights found for this station and day combination.")
#     st.stop()

# # Fix serial times for display
# for col in ["Dept Time", "Arr Time From Prev Sta"]:
#     if col in classified_df.columns:
#         classified_df[col] = classified_df[col].apply(
#             lambda v: _serial_to_hhmm(v) if isinstance(v, float) else v
#         )

# # ── Summary metrics ────────────────────────────────────────────────────────────
# total   = len(classified_df)
# base    = (classified_df["flight_type"] == "BASE").sum()
# turn    = (classified_df["flight_type"] == "TURN").sum()
# unknown = (classified_df["flight_type"] == "UNKNOWN").sum()

# m1, m2, m3, m4 = st.columns(4)
# m1.metric("Total Flights", total)
# m2.metric("BASE Flights",  base)
# m3.metric("TURN Flights",  turn)
# if unknown > 0:
#     m4.metric("⚠️ Unknown", unknown)

# # ── Gantt shared setup ─────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### 🗓️ Flight Overlap — Gantt View")

# REF_DATE      = "2000-01-01"
# COLOR_BASE    = "#2ECC71"
# COLOR_TURN    = "#3498DB"
# COLOR_UNKNOWN = "#F39C12"
# BAR_THICKNESS = 0.3

# def _mins_to_dt(mins) -> str | None:
#     if mins is None or (isinstance(mins, float) and np.isnan(mins)):
#         return None
#     mins = int(mins) % 1440
#     return f"{REF_DATE} {mins//60:02d}:{mins%60:02d}:00"

# # Sort flights by dept_min
# plot_df = classified_df.copy()
# plot_df = plot_df.sort_values("dept_min", na_position="last").reset_index(drop=True)
# plot_df["_plot_start"] = plot_df.apply(
#     lambda r: r["arr_min"] if pd.notna(r.get("arr_min")) else r["dept_min"] - 60,
#     axis=1
# )
# plot_df["_plot_end"] = plot_df["dept_min"]

# # Numeric y positions for thick bars
# y_positions = {str(row["Flt Num"]): i for i, (_, row) in enumerate(plot_df.iterrows())}
# y_tickvals  = list(range(len(plot_df)))
# y_ticktext  = [
#     f"FL{row['Flt Num']} ({row['Equip']})"
#     for _, row in plot_df.iterrows()
# ]

# def _make_bar_y(y_pos, thickness=BAR_THICKNESS):
#     return [
#         y_pos - thickness,
#         y_pos - thickness,
#         y_pos + thickness,
#         y_pos + thickness,
#         y_pos - thickness,
#     ]

# # ── Auto zoom range ────────────────────────────────────────────────────────────
# _raw_start_min = int(plot_df["_plot_start"].dropna().min())
# _raw_end_max   = int(plot_df["_plot_end"].dropna().max())
# _x_min_aog     = _mins_to_dt(max(0,    _raw_start_min - 60))
# _x_max_aog     = _mins_to_dt(min(1439, _raw_end_max   + 60))

# def _common_layout(n_flights, x_min, x_max):
#     return dict(
#         height        = max(400, n_flights * 55 + 100),
#         xaxis         = dict(
#             type       = "date",
#             tickformat = "%H:%M",
#             dtick      = 1800000,   # 30 min ticks
#             title      = "Time of Day",
#             showgrid   = True,
#             gridcolor  = "#EEEEEE",
#             range      = [x_min, x_max],
#         ),
#         yaxis         = dict(
#             tickmode  = "array",
#             tickvals  = y_tickvals,
#             ticktext  = y_ticktext,
#             autorange = "reversed",
#             showgrid  = True,
#             gridcolor = "#EEEEEE",
#         ),
#         legend        = dict(
#             title       = "Flight Type",
#             orientation = "h",
#             yanchor     = "bottom",
#             y           = 1.02,
#             xanchor     = "right",
#             x           = 1,
#         ),
#         plot_bgcolor  = "#FAFAFA",
#         paper_bgcolor = "#FFFFFF",
#         margin        = dict(l=180, r=20, t=60, b=60),
#         hovermode     = "closest",
#     )

# # ── Tabs ───────────────────────────────────────────────────────────────────────
# tab1, tab2 = st.tabs([
#     "✈️ AOG Window (Aircraft on Ground)",
#     "🎫 Check-in Window (Staffing)"
# ])

# # ══════════════════════════════════════════════════════════════════════════════
# # TAB 1 — AOG Window
# # ══════════════════════════════════════════════════════════════════════════════
# with tab1:
#     st.caption(
#         "Each bar shows the aircraft's AOG window (Arrival → Departure). "
#         "Green = BASE, Blue = TURN. Overlapping bars = simultaneous ground ops. "
#         "X-axis auto-zooms to active flight period."
#     )

#     fig1 = go.Figure()
#     traces_added1 = {"BASE": False, "TURN": False, "UNKNOWN": False}

#     for _, row in plot_df.iterrows():
#         flt_num   = str(row.get("Flt Num", "?"))
#         equip     = str(row.get("Equip", ""))
#         f_type    = str(row.get("flight_type", "UNKNOWN"))
#         dest      = str(row.get("Destination Sta", ""))
#         aog       = row.get("aog_min")
#         start_min = row.get("_plot_start")
#         end_min   = row.get("_plot_end")

#         if pd.isna(start_min) or pd.isna(end_min):
#             continue

#         start_dt = _mins_to_dt(int(start_min))
#         end_dt   = _mins_to_dt(int(end_min))

#         if start_dt is None or end_dt is None:
#             continue

#         y_pos     = y_positions[flt_num]
#         color     = COLOR_BASE if f_type == "BASE" else (
#                     COLOR_TURN if f_type == "TURN" else COLOR_UNKNOWN)
#         aog_label = f"{int(aog)} min" if pd.notna(aog) else "BASE (no arr)"

#         hover_text = (
#             f"<b>Flight {flt_num}</b><br>"
#             f"Equip: {equip} | Type: {f_type}<br>"
#             f"Destination: {dest}<br>"
#             f"AOG Duration: {aog_label}<br>"
#             f"Window: {start_dt[11:16]} → {end_dt[11:16]}"
#         )

#         fig1.add_trace(go.Scatter(
#             x             = [start_dt, end_dt, end_dt, start_dt, start_dt],
#             y             = _make_bar_y(y_pos),
#             mode          = "lines",
#             fill          = "toself",
#             fillcolor     = color,
#             line          = dict(color=color, width=0),
#             opacity       = 0.85,
#             name          = f_type,
#             showlegend    = not traces_added1[f_type],
#             hovertemplate = hover_text + "<extra></extra>",
#             legendgroup   = f_type,
#         ))
#         traces_added1[f_type] = True

#     fig1.update_layout(**_common_layout(len(plot_df), _x_min_aog, _x_max_aog))
#     st.plotly_chart(fig1, use_container_width=True)

#     # AOG overlap bar chart
#     st.markdown("#### ⏱️ Flight Overlap Count (15-min intervals)")
#     st.caption("How many flights are simultaneously on ground at each 15-minute interval.")

#     overlap_counts = []
#     for bucket in range(0, 1440, 15):
#         count = sum(
#             1 for _, row in plot_df.iterrows()
#             if pd.notna(row.get("_plot_start")) and pd.notna(row.get("_plot_end"))
#             and int(row["_plot_start"]) <= bucket <= int(row["_plot_end"])
#         )
#         overlap_counts.append(count)

#     overlap_df = pd.DataFrame({
#         "Time"             : [f"{(i*15)//60:02d}:{(i*15)%60:02d}" for i in range(96)],
#         "Flights on Ground": overlap_counts,
#     })
#     active = overlap_df[overlap_df["Flights on Ground"] > 0]
#     if not active.empty:
#         overlap_df = overlap_df.iloc[
#             max(0, active.index[0] - 2):
#             min(95, active.index[-1] + 2) + 1
#         ]

#     peak_aog = int(overlap_df["Flights on Ground"].max()) if not overlap_df.empty else 0

#     # aog_fig = go.Figure(go.Bar(
#     #     x             = overlap_df["Time"],
#     #     y             = overlap_df["Flights on Ground"],
#     #     marker_color  = [
#     #         "#E74C3C" if v == peak_aog else "#3498DB"
#     #         for v in overlap_df["Flights on Ground"]
#     #     ],
#     #     hovertemplate = "Time: %{x}<br>Flights on ground: %{y}<extra></extra>",
#     # ))
    
#     aog_fig = go.Figure(go.Bar(
#         x             = overlap_df["Time"],
#         y             = overlap_df["Flights on Ground"],
#         text          = [v if v > 0 else "" for v in overlap_df["Flights on Ground"]],
#         textposition  = "auto",
#         textfont      = dict(color="white"), # Optional: ensures text is readable if placed inside
#         marker_color  = [
#             "#E74C3C" if v == peak_aog else "#3498DB"
#             for v in overlap_df["Flights on Ground"]
#         ],
#         hovertemplate = "Time: %{x}<br>Flights on ground: %{y}<extra></extra>",
#     ))
#     aog_fig.update_layout(
#         height        = 250,
#         xaxis         = dict(title="Time", tickangle=-45),
#         yaxis         = dict(title="Flights on Ground", dtick=1),
#         plot_bgcolor  = "#FAFAFA",
#         paper_bgcolor = "#FFFFFF",
#         margin        = dict(l=60, r=20, t=20, b=60),
#     )
#     st.plotly_chart(aog_fig, use_container_width=True)

#     if peak_aog > 0:
#         st.info(
#             f"🔴 **Peak overlap: {peak_aog} flights on ground simultaneously** "
#             "— busiest period highlighted in red."
#         )

# # ══════════════════════════════════════════════════════════════════════════════
# # TAB 2 — Check-in Window
# # ══════════════════════════════════════════════════════════════════════════════
# with tab2:
#     st.caption(
#         "Each bar shows the check-in window (D-180 to D-45). "
#         "Overlapping bars show when counters are needed simultaneously — "
#         "this drives the headcount peaks you see in Multi Flight rules."
#     )

#     ci_col1, ci_col2 = st.columns(2)
#     with ci_col1:
#         ci_open = st.number_input(
#             "Check-in opens (D - X min)",
#             min_value=60, max_value=300, value=180, step=5,
#             key="gantt_ci_open"
#         )
#     with ci_col2:
#         ci_close = st.number_input(
#             "Check-in closes (D - X min)",
#             min_value=0, max_value=120, value=45, step=5,
#             key="gantt_ci_close"
#         )

#     # Check-in zoom range — wider since windows open D-180
#     _ci_start_min = _raw_start_min - ci_open
#     _ci_end_max   = _raw_end_max   - ci_close
#     _x_min_ci     = _mins_to_dt(max(0,    _ci_start_min - 30))
#     _x_max_ci     = _mins_to_dt(min(1439, _ci_end_max   + 30))

#     phase_dur = (ci_open - ci_close) / 3
#     fig2 = go.Figure()
#     traces_added2 = {"BASE": False, "TURN": False, "UNKNOWN": False}

#     for _, row in plot_df.iterrows():
#         flt_num  = str(row.get("Flt Num", "?"))
#         equip    = str(row.get("Equip", ""))
#         f_type   = str(row.get("flight_type", "UNKNOWN"))
#         dest     = str(row.get("Destination Sta", ""))
#         dept_min = row.get("dept_min")

#         if pd.isna(dept_min):
#             continue

#         dept_min  = int(dept_min)
#         ci_start  = dept_min - ci_open
#         ci_end    = dept_min - ci_close
#         p1_end    = int(ci_start + phase_dur)
#         p2_end    = int(ci_start + 2 * phase_dur)

#         start_dt  = _mins_to_dt(ci_start)
#         end_dt    = _mins_to_dt(ci_end)
#         p1_end_dt = _mins_to_dt(p1_end)
#         p2_end_dt = _mins_to_dt(p2_end)

#         if start_dt is None or end_dt is None:
#             continue

#         y_pos = y_positions[flt_num]
#         color = COLOR_BASE if f_type == "BASE" else (
#                 COLOR_TURN if f_type == "TURN" else COLOR_UNKNOWN)

#         hover_text = (
#             f"<b>Flight {flt_num}</b><br>"
#             f"Equip: {equip} | Type: {f_type}<br>"
#             f"Destination: {dest}<br>"
#             f"Dept: {_mins_to_dt(dept_min)[11:16]}<br>"
#             f"Check-in: {start_dt[11:16]} → {end_dt[11:16]}<br>"
#             f"Phase 1 (20%): {start_dt[11:16]} → {p1_end_dt[11:16]}<br>"
#             f"Phase 2 (50%): {p1_end_dt[11:16]} → {p2_end_dt[11:16]}<br>"
#             f"Phase 3 (30%): {p2_end_dt[11:16]} → {end_dt[11:16]}"
#         )

#         # Main bar
#         fig2.add_trace(go.Scatter(
#             x             = [start_dt, end_dt, end_dt, start_dt, start_dt],
#             y             = _make_bar_y(y_pos),
#             mode          = "lines",
#             fill          = "toself",
#             fillcolor     = color,
#             line          = dict(color=color, width=0),
#             opacity       = 0.65,
#             name          = f_type,
#             showlegend    = not traces_added2[f_type],
#             hovertemplate = hover_text + "<extra></extra>",
#             legendgroup   = f_type,
#         ))
#         traces_added2[f_type] = True

#         # Phase divider lines inside bar
#         for p_dt in [p1_end_dt, p2_end_dt]:
#             if p_dt:
#                 fig2.add_trace(go.Scatter(
#                     x          = [p_dt, p_dt],
#                     y          = [y_pos - BAR_THICKNESS, y_pos + BAR_THICKNESS],
#                     mode       = "lines",
#                     line       = dict(color="white", width=2, dash="dash"),
#                     showlegend = False,
#                     hoverinfo  = "skip",
#                 ))

#     fig2.update_layout(**_common_layout(len(plot_df), _x_min_ci, _x_max_ci))
#     st.plotly_chart(fig2, use_container_width=True)

#     # Check-in overlap bar chart
#     st.markdown("#### ⏱️ Check-in Counter Overlap (15-min intervals)")
#     st.caption(
#         "How many flights have check-in open simultaneously — "
#         "this is what drives counter peaks."
#     )

#     ci_overlap = []
#     for bucket in range(0, 1440, 15):
#         count = sum(
#             1 for _, row in plot_df.iterrows()
#             if pd.notna(row.get("dept_min"))
#             and (int(row["dept_min"]) - ci_open) <= bucket <= (int(row["dept_min"]) - ci_close)
#         )
#         ci_overlap.append(count)

#     ci_df = pd.DataFrame({
#         "Time"   : [f"{(i*15)//60:02d}:{(i*15)%60:02d}" for i in range(96)],
#         "Flights": ci_overlap,
#     })
#     active_ci = ci_df[ci_df["Flights"] > 0]
#     if not active_ci.empty:
#         ci_df = ci_df.iloc[
#             max(0, active_ci.index[0] - 2):
#             min(95, active_ci.index[-1] + 2) + 1
#         ]

#     peak_ci = int(ci_df["Flights"].max()) if not ci_df.empty else 0

#     ci_fig = go.Figure(go.Bar(
#         x             = ci_df["Time"],
#         y             = ci_df["Flights"],
#         marker_color  = [
#             "#E74C3C" if v == peak_ci else "#9B59B6"
#             for v in ci_df["Flights"]
#         ],
#         hovertemplate = "Time: %{x}<br>Flights in check-in: %{y}<extra></extra>",
#     ))
#     ci_fig.update_layout(
#         height        = 250,
#         xaxis         = dict(title="Time", tickangle=-45),
#         yaxis         = dict(title="Flights in Check-in", dtick=1),
#         plot_bgcolor  = "#FAFAFA",
#         paper_bgcolor = "#FFFFFF",
#         margin        = dict(l=60, r=20, t=20, b=60),
#     )
#     st.plotly_chart(ci_fig, use_container_width=True)

#     if peak_ci > 0:
#         st.info(
#             f"🔴 **Peak: {peak_ci} flights in check-in simultaneously** "
#             f"— this is why counters spike at that hour."
#         )

# # ── Flight table ───────────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### Classified Flights")

# display_candidates = [
#     "Flt Num", "Equip", "Arriving From",
#     "Arr Time From Prev Sta", "Dept Sta", "Dept Time",
#     "Destination Sta", "arr_min", "dept_min", "aog_min", "flight_type"
# ]
# display_cols = [c for c in display_candidates if c in classified_df.columns]

# def _style_flight_type(val):
#     if val == "BASE":
#         return "background-color: #d4edda; color: #155724; font-weight: bold;"
#     elif val == "TURN":
#         return "background-color: #cce5ff; color: #004085; font-weight: bold;"
#     elif val == "UNKNOWN":
#         return "background-color: #fff3cd; color: #856404; font-weight: bold;"
#     return ""

# styled = (
#     classified_df[display_cols]
#     .style
#     .map(_style_flight_type, subset=["flight_type"])
#     .format({
#         "arr_min" : lambda x: f"{int(x//60):02d}:{int(x%60):02d}" if pd.notna(x) else "—",
#         "dept_min": lambda x: f"{int(x//60):02d}:{int(x%60):02d}" if pd.notna(x) else "—",
#         "aog_min" : lambda x: f"{int(x)} min" if pd.notna(x) else "—",
#     })
# )

# st.dataframe(styled, use_container_width=True, height=400)

# # ── Overnight warning ──────────────────────────────────────────────────────────
# if "dept_min" in classified_df.columns:
#     late_flights = classified_df[classified_df["dept_min"] >= 22 * 60]
#     if not late_flights.empty:
#         st.info(
#             f"⏱️ **{len(late_flights)} flight(s)** depart after 22:00. "
#             "Allocation windows crossing midnight will automatically spill over to the next day."
#         )

# st.markdown("---")
# st.success("✅ Schedule loaded and classified. Proceed to **Single Flight Rules** in the sidebar →")




###################################


"""
pages/1_Upload_Schedule.py
Step 1 — Upload flight schedule, filter by station & day, classify flights.
Includes Plotly Gantt chart with AOG view and Check-in window view.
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
    KEY_RAW_FLIGHTS, KEY_FILTERED_FLIGHTS,
    KEY_SELECTED_STATION, KEY_SELECTED_DAY,
    KEY_AOG_THRESHOLD
)


from shared.flight_classifier import (
    classify_flights, get_stations, get_available_days, FREQ_DAY_MAP
)



st.set_page_config(
    page_title="Upload Schedule | Resource Planner",
    page_icon="✈️",
    layout="wide",
)

init_session_state()
apply_global_styles()

st.title("Resource Planning — AO&CS")
st.subheader("Step 1: Upload Flight Schedule")
st.markdown("---")

# ── File Upload ────────────────────────────────────────────────────────────────
uploaded_file = st.file_uploader(
    "Upload flight schedule (Excel or CSV)",
    type=["xlsx", "xls", "xlsb", "csv"],
    help="Supports .xlsx, .xlsb, .xls and .csv formats"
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

if st.session_state[KEY_RAW_FLIGHTS] is None:
    st.info("👆 Please upload a flight schedule to continue.")
    st.stop()

raw_df = st.session_state[KEY_RAW_FLIGHTS]

# ── Serial time fix for xlsb ───────────────────────────────────────────────────
def _serial_to_hhmm(val):
    try:
        val = float(val)
        total_minutes = round(val * 24 * 60)
        h = (total_minutes % 1440) // 60
        m = total_minutes % 60
        return f"{h:02d}:{m:02d}"
    except Exception:
        return val

# ── Station + Day selectors ────────────────────────────────────────────────────
st.markdown("### Filter")
col1, col2,col3 = st.columns(3)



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
    day_labels  = {d: FREQ_DAY_MAP[d] for d in available_days}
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
    
with col3:
    aog_threshold = st.number_input(
    "BASE/TURN Threshold (mins)",
    min_value=30,
    max_value=180,
    value=st.session_state.get(KEY_AOG_THRESHOLD, 90),
    step=5,
    help=(
        "If AOG time > this value → BASE flight\n"
        "If AOG time ≤ this value → TURN flight\n"
        "Default is 90 minutes."
        )
    )
    st.session_state[KEY_AOG_THRESHOLD] = aog_threshold

# ── Classify flights ───────────────────────────────────────────────────────────
try:
    classified_df = classify_flights(raw_df, selected_station, selected_day,aog_threshold= aog_threshold)
    st.session_state[KEY_FILTERED_FLIGHTS] = classified_df
except ValueError as e:
    st.error(f"Classification error: {e}")
    st.stop()

st.markdown("---")
st.markdown(f"### Results for **{selected_station}** — **{FREQ_DAY_MAP[selected_day]}**")

if classified_df.empty:
    st.warning("No flights found for this station and day combination.")
    st.stop()

# Fix serial times for display
for col in ["Dept Time", "Arr Time From Prev Sta"]:
    if col in classified_df.columns:
        classified_df[col] = classified_df[col].apply(
            lambda v: _serial_to_hhmm(v) if isinstance(v, float) else v
        )

# ── Summary metrics ────────────────────────────────────────────────────────────
total   = len(classified_df)
base    = (classified_df["flight_type"] == "BASE").sum()
turn    = (classified_df["flight_type"] == "TURN").sum()
unknown = (classified_df["flight_type"] == "UNKNOWN").sum()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Flights", total)
m2.metric("BASE Flights",  base)
m3.metric("TURN Flights",  turn)
if unknown > 0:
    m4.metric("⚠️ Unknown", unknown)

# ── Gantt shared setup ─────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 🗓️ Flight Overlap")

# Interval Selector
interval_col1, _ = st.columns([1, 3])
with interval_col1:
    interval_str = st.selectbox(
        "⏱️ Select Overlap Interval",
        options=["15 Minutes", "30 Minutes", "60 Minutes"],
        index=0
    )
    interval_mins = int(interval_str.split(" ")[0])
    num_buckets = 1440 // interval_mins

REF_DATE      = "2000-01-01"
COLOR_BASE    = "#2ECC71"
COLOR_TURN    = "#3498DB"
COLOR_UNKNOWN = "#F39C12"
BAR_THICKNESS = 0.3

def _mins_to_dt(mins) -> str | None:
    if mins is None or (isinstance(mins, float) and np.isnan(mins)):
        return None
    mins = int(mins) % 1440
    return f"{REF_DATE} {mins//60:02d}:{mins%60:02d}:00"

# Sort flights by dept_min
plot_df = classified_df.copy()
plot_df = plot_df.sort_values("dept_min", na_position="last").reset_index(drop=True)
plot_df["_plot_start"] = plot_df.apply(
    lambda r: r["arr_min"] if pd.notna(r.get("arr_min")) else r["dept_min"] - 60,
    axis=1
)
plot_df["_plot_end"] = plot_df["dept_min"]

# Numeric y positions for thick bars
y_positions = {str(row["Flt Num"]): i for i, (_, row) in enumerate(plot_df.iterrows())}
y_tickvals  = list(range(len(plot_df)))
y_ticktext  = [
    f"FL{row['Flt Num']} ({row['Equip']})"
    for _, row in plot_df.iterrows()
]

def _make_bar_y(y_pos, thickness=BAR_THICKNESS):
    return [
        y_pos - thickness,
        y_pos - thickness,
        y_pos + thickness,
        y_pos + thickness,
        y_pos - thickness,
    ]

# ── Auto zoom range ────────────────────────────────────────────────────────────
_raw_start_min = int(plot_df["_plot_start"].dropna().min())
_raw_end_max   = int(plot_df["_plot_end"].dropna().max())
_x_min_aog     = _mins_to_dt(max(0,     _raw_start_min - 60))
_x_max_aog     = _mins_to_dt(min(1439, _raw_end_max   + 60))

def _common_layout(n_flights, x_min, x_max):
    return dict(
        height        = max(400, n_flights * 55 + 100),
        xaxis         = dict(
            type       = "date",
            tickformat = "%H:%M",
            dtick      = 1800000,   # 30 min ticks
            title      = "Time of Day",
            showgrid   = True,
            gridcolor  = "#EEEEEE",
            range      = [x_min, x_max],
        ),
        yaxis         = dict(
            tickmode  = "array",
            tickvals  = y_tickvals,
            ticktext  = y_ticktext,
            autorange = "reversed",
            showgrid  = True,
            gridcolor = "#EEEEEE",
        ),
        legend        = dict(
            title       = "Flight Type",
            orientation = "h",
            yanchor     = "bottom",
            y           = 1.02,
            xanchor     = "right",
            x           = 1,
        ),
        plot_bgcolor  = "#FAFAFA",
        paper_bgcolor = "#FFFFFF",
        margin        = dict(l=180, r=20, t=60, b=60),
        hovermode     = "closest",
    )

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab1, tab2 = st.tabs([
    "✈️ AOG Window (Aircraft on Ground)",
    "🎫 Check-in Window (Staffing)"
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — AOG Window
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.caption(
        "Each bar shows the aircraft's AOG window (Arrival → Departure). "
        "Green = BASE, Blue = TURN. Overlapping bars = simultaneous ground ops. "
        "X-axis auto-zooms to active flight period."
    )

    fig1 = go.Figure()
    traces_added1 = {"BASE": False, "TURN": False, "UNKNOWN": False}

    for _, row in plot_df.iterrows():
        flt_num   = str(row.get("Flt Num", "?"))
        equip     = str(row.get("Equip", ""))
        f_type    = str(row.get("flight_type", "UNKNOWN"))
        dest      = str(row.get("Destination Sta", ""))
        aog       = row.get("aog_min")
        start_min = row.get("_plot_start")
        end_min   = row.get("_plot_end")

        if pd.isna(start_min) or pd.isna(end_min):
            continue

        start_dt = _mins_to_dt(int(start_min))
        end_dt   = _mins_to_dt(int(end_min))

        if start_dt is None or end_dt is None:
            continue

        y_pos     = y_positions[flt_num]
        color     = COLOR_BASE if f_type == "BASE" else (
                    COLOR_TURN if f_type == "TURN" else COLOR_UNKNOWN)
        aog_label = f"{int(aog)} min" if pd.notna(aog) else "BASE (no arr)"

        hover_text = (
            f"<b>Flight {flt_num}</b><br>"
            f"Equip: {equip} | Type: {f_type}<br>"
            f"Destination: {dest}<br>"
            f"AOG Duration: {aog_label}<br>"
            f"Window: {start_dt[11:16]} → {end_dt[11:16]}"
        )

        fig1.add_trace(go.Scatter(
            x             = [start_dt, end_dt, end_dt, start_dt, start_dt],
            y             = _make_bar_y(y_pos),
            mode          = "lines",
            fill          = "toself",
            fillcolor     = color,
            line          = dict(color=color, width=0),
            opacity       = 0.85,
            name          = f_type,
            showlegend    = not traces_added1[f_type],
            hovertemplate = hover_text + "<extra></extra>",
            legendgroup   = f_type,
        ))
        traces_added1[f_type] = True

    fig1.update_layout(**_common_layout(len(plot_df), _x_min_aog, _x_max_aog))
    st.plotly_chart(fig1, use_container_width=True)

    # AOG overlap bar chart
    st.markdown(f"#### ⏱️ Flight Overlap Count ({interval_mins}-min intervals)")
    st.caption(f"How many flights are simultaneously on ground at each {interval_mins}-minute interval.")

    overlap_counts = []
    for bucket in range(0, 1440, interval_mins):
        count = sum(
            1 for _, row in plot_df.iterrows()
            if pd.notna(row.get("_plot_start")) and pd.notna(row.get("_plot_end"))
            and int(row["_plot_start"]) <= bucket <= int(row["_plot_end"])
        )
        overlap_counts.append(count)

    overlap_df = pd.DataFrame({
        "Time"             : [f"{(i*interval_mins)//60:02d}:{(i*interval_mins)%60:02d}" for i in range(num_buckets)],
        "Flights on Ground": overlap_counts,
    })
    active = overlap_df[overlap_df["Flights on Ground"] > 0]
    if not active.empty:
        overlap_df = overlap_df.iloc[
            max(0, active.index[0] - 2):
            min(num_buckets - 1, active.index[-1] + 2) + 1
        ]

    peak_aog = int(overlap_df["Flights on Ground"].max()) if not overlap_df.empty else 0

    aog_fig = go.Figure(go.Bar(
        x             = overlap_df["Time"],
        y             = overlap_df["Flights on Ground"],
        text          = [v if v > 0 else "" for v in overlap_df["Flights on Ground"]],
        textposition  = "auto",
        textfont      = dict(color="white"),
        marker_color  = [
            "#E74C3C" if v == peak_aog else "#3498DB"
            for v in overlap_df["Flights on Ground"]
        ],
        hovertemplate = "Time: %{x}<br>Flights on ground: %{y}<extra></extra>",
    ))
    aog_fig.update_layout(
        height        = 250,
        xaxis         = dict(title="Time", tickangle=-45),
        yaxis         = dict(title="Flights on Ground", dtick=1, range=[0, peak_aog + 1.5]),
        plot_bgcolor  = "#FAFAFA",
        paper_bgcolor = "#FFFFFF",
        margin        = dict(l=60, r=20, t=20, b=60),
    )
    st.plotly_chart(aog_fig, use_container_width=True)

    if peak_aog > 0:
        st.info(
            f"🔴 **Peak overlap: {peak_aog} flights on ground simultaneously** "
            "— busiest period highlighted in red."
        )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Check-in Window
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.caption(
        "Each bar shows the check-in window (D-180 to D-45). "
        "Overlapping bars show when counters are needed simultaneously — "
        "this drives the headcount peaks you see in Multi Flight rules."
    )

    ci_col1, ci_col2 = st.columns(2)
    with ci_col1:
        ci_open = st.number_input(
            "Check-in opens (D - X min)",
            min_value=60, max_value=300, value=180, step=5,
            key="gantt_ci_open"
        )
    with ci_col2:
        ci_close = st.number_input(
            "Check-in closes (D - X min)",
            min_value=0, max_value=120, value=45, step=5,
            key="gantt_ci_close"
        )

    # Check-in zoom range — wider since windows open D-180
    _ci_start_min = _raw_start_min - ci_open
    _ci_end_max   = _raw_end_max   - ci_close
    _x_min_ci     = _mins_to_dt(max(0,     _ci_start_min - 30))
    _x_max_ci     = _mins_to_dt(min(1439, _ci_end_max   + 30))

    phase_dur = (ci_open - ci_close) / 3
    fig2 = go.Figure()
    traces_added2 = {"BASE": False, "TURN": False, "UNKNOWN": False}

    for _, row in plot_df.iterrows():
        flt_num  = str(row.get("Flt Num", "?"))
        equip    = str(row.get("Equip", ""))
        f_type   = str(row.get("flight_type", "UNKNOWN"))
        dest     = str(row.get("Destination Sta", ""))
        dept_min = row.get("dept_min")

        if pd.isna(dept_min):
            continue

        dept_min  = int(dept_min)
        ci_start  = dept_min - ci_open
        ci_end    = dept_min - ci_close
        p1_end    = int(ci_start + phase_dur)
        p2_end    = int(ci_start + 2 * phase_dur)

        start_dt  = _mins_to_dt(ci_start)
        end_dt    = _mins_to_dt(ci_end)
        p1_end_dt = _mins_to_dt(p1_end)
        p2_end_dt = _mins_to_dt(p2_end)

        if start_dt is None or end_dt is None:
            continue

        y_pos = y_positions[flt_num]
        color = COLOR_BASE if f_type == "BASE" else (
                COLOR_TURN if f_type == "TURN" else COLOR_UNKNOWN)

        hover_text = (
            f"<b>Flight {flt_num}</b><br>"
            f"Equip: {equip} | Type: {f_type}<br>"
            f"Destination: {dest}<br>"
            f"Dept: {_mins_to_dt(dept_min)[11:16]}<br>"
            f"Check-in: {start_dt[11:16]} → {end_dt[11:16]}<br>"
            f"Phase 1 (20%): {start_dt[11:16]} → {p1_end_dt[11:16]}<br>"
            f"Phase 2 (50%): {p1_end_dt[11:16]} → {p2_end_dt[11:16]}<br>"
            f"Phase 3 (30%): {p2_end_dt[11:16]} → {end_dt[11:16]}"
        )

        # Main bar
        fig2.add_trace(go.Scatter(
            x             = [start_dt, end_dt, end_dt, start_dt, start_dt],
            y             = _make_bar_y(y_pos),
            mode          = "lines",
            fill          = "toself",
            fillcolor     = color,
            line          = dict(color=color, width=0),
            opacity       = 0.65,
            name          = f_type,
            showlegend    = not traces_added2[f_type],
            hovertemplate = hover_text + "<extra></extra>",
            legendgroup   = f_type,
        ))
        traces_added2[f_type] = True

        # Phase divider lines inside bar
        for p_dt in [p1_end_dt, p2_end_dt]:
            if p_dt:
                fig2.add_trace(go.Scatter(
                    x          = [p_dt, p_dt],
                    y          = [y_pos - BAR_THICKNESS, y_pos + BAR_THICKNESS],
                    mode       = "lines",
                    line       = dict(color="white", width=2, dash="dash"),
                    showlegend = False,
                    hoverinfo  = "skip",
                ))

    fig2.update_layout(**_common_layout(len(plot_df), _x_min_ci, _x_max_ci))
    st.plotly_chart(fig2, use_container_width=True)

    # Check-in overlap bar chart
    st.markdown(f"#### ⏱️ Check-in Counter Overlap ({interval_mins}-min intervals)")
    st.caption(
        "How many flights have check-in open simultaneously — "
        "this is what drives counter peaks."
    )

    ci_overlap = []
    for bucket in range(0, 1440, interval_mins):
        count = sum(
            1 for _, row in plot_df.iterrows()
            if pd.notna(row.get("dept_min"))
            and (int(row["dept_min"]) - ci_open) <= bucket <= (int(row["dept_min"]) - ci_close)
        )
        ci_overlap.append(count)

    ci_df = pd.DataFrame({
        "Time"   : [f"{(i*interval_mins)//60:02d}:{(i*interval_mins)%60:02d}" for i in range(num_buckets)],
        "Flights": ci_overlap,
    })
    active_ci = ci_df[ci_df["Flights"] > 0]
    if not active_ci.empty:
        ci_df = ci_df.iloc[
            max(0, active_ci.index[0] - 2):
            min(num_buckets - 1, active_ci.index[-1] + 2) + 1
        ]

    peak_ci = int(ci_df["Flights"].max()) if not ci_df.empty else 0

    ci_fig = go.Figure(go.Bar(
        x             = ci_df["Time"],
        y             = ci_df["Flights"],
        text          = [v if v > 0 else "" for v in ci_df["Flights"]],
        textposition  = "auto",
        textfont      = dict(color="white"),
        marker_color  = [
            "#E74C3C" if v == peak_ci else "#9B59B6"
            for v in ci_df["Flights"]
        ],
        hovertemplate = "Time: %{x}<br>Flights in check-in: %{y}<extra></extra>",
    ))
    ci_fig.update_layout(
        height        = 250,
        xaxis         = dict(title="Time", tickangle=-45),
        yaxis         = dict(title="Flights in Check-in", dtick=1, range=[0, peak_ci + 1.5]),
        plot_bgcolor  = "#FAFAFA",
        paper_bgcolor = "#FFFFFF",
        margin        = dict(l=60, r=20, t=20, b=60),
    )
    st.plotly_chart(ci_fig, use_container_width=True)

    if peak_ci > 0:
        st.info(
            f"🔴 **Peak: {peak_ci} flights in check-in simultaneously** "
            f"— this is why counters spike at that hour."
        )

# ── Flight table ───────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### Classified Flights")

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
    .format({
        "arr_min" : lambda x: f"{int(x//60):02d}:{int(x%60):02d}" if pd.notna(x) else "—",
        "dept_min": lambda x: f"{int(x//60):02d}:{int(x%60):02d}" if pd.notna(x) else "—",
        "aog_min" : lambda x: f"{int(x)} min" if pd.notna(x) else "—",
    })
)

st.dataframe(styled, use_container_width=True, height=400)

# ── Overnight warning ──────────────────────────────────────────────────────────
if "dept_min" in classified_df.columns:
    late_flights = classified_df[classified_df["dept_min"] >= 22 * 60]
    if not late_flights.empty:
        st.info(
            f"⏱️ **{len(late_flights)} flight(s)** depart after 22:00. "
            "Allocation windows crossing midnight will automatically spill over to the next day."
        )

st.markdown("---")
st.success("✅ Schedule loaded and classified. Proceed to **Single Flight Rules** in the sidebar →")