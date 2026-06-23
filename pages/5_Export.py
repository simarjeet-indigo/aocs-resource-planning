

# # # """
# # # pages/5_Export.py
# # # Export — preview all days + download Excel workbook.
# # # """

# # # import streamlit as st
# # # import pandas as pd
# # # import numpy as np
# # # import sys, os

# # # sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# # # from shared.session_state import (
# # #     init_session_state,
# # #     KEY_FILTERED_FLIGHTS, KEY_RULES,
# # #     KEY_STATIC_TASKS, KEY_SELECTED_STATION,
# # #     KEY_SELECTED_DAY, KEY_RAW_FLIGHTS,
# # #     KEY_EQUIPMENT_CAP,
# # # )
# # # from shared.flight_classifier import classify_flights, get_available_days, FREQ_DAY_MAP
# # # from shared.timeline import build_timelines, MINUTES_IN_DAY
# # # from shared.exporter import build_excel, DAY_NAMES, _aggregate_hourly, HOUR_LABELS
# # # from shared.static_helpers import build_static_timelines
# # # from shared.checkin import build_checkin_timeline

# # # st.set_page_config(
# # #     page_title="Export | Manpower Planner",
# # #     page_icon="✈️",
# # #     layout="wide",
# # # )

# # # init_session_state()

# # # st.title("📤 Export Manpower Plan")
# # # st.markdown("---")

# # # # ── Guards ─────────────────────────────────────────────────────────────────────
# # # raw_df    = st.session_state[KEY_RAW_FLIGHTS]
# # # station   = st.session_state[KEY_SELECTED_STATION]
# # # rules     = st.session_state[KEY_RULES]
# # # tasks     = st.session_state[KEY_STATIC_TASKS]
# # # equip_cap = st.session_state[KEY_EQUIPMENT_CAP]

# # # if raw_df is None:
# # #     st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
# # #     st.stop()

# # # if not station:
# # #     st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
# # #     st.stop()

# # # st.markdown(f"**Station:** `{station}`")
# # # st.markdown("---")

# # # # ── Detect month ───────────────────────────────────────────────────────────────
# # # month = "Unknown"
# # # for col in ["Month", "month"]:
# # #     if col in raw_df.columns:
# # #         vals = raw_df[col].dropna().astype(str).unique()
# # #         if len(vals) > 0:
# # #             month = vals[0].strip()
# # #         break

# # # # ── Available days ─────────────────────────────────────────────────────────────
# # # available_days = get_available_days(raw_df, station)

# # # if not available_days:
# # #     st.error("No flights found for this station.")
# # #     st.stop()

# # # # ── Day availability display ───────────────────────────────────────────────────
# # # st.markdown("### 📅 Days Available")
# # # day_cols = st.columns(7)
# # # for i, d in enumerate(["1", "2", "3", "4", "5", "6", "7"]):
# # #     label = FREQ_DAY_MAP[d][:3]
# # #     if d in available_days:
# # #         day_cols[i].success(f"✅ {label}")
# # #     else:
# # #         day_cols[i].info(f"— {label}")

# # # st.markdown("---")

# # # # ── Static timelines (day-independent) ────────────────────────────────────────
# # # static_timelines = build_static_timelines(tasks) if tasks else {}

# # # # ── Single rules ───────────────────────────────────────────────────────────────
# # # single_rules = rules[
# # #     rules["Department"].astype(str).str.strip().str.lower() == "single"
# # # ].copy()

# # # # ── Check-in config (defaults) ─────────────────────────────────────────────────
# # # checkin_config = {
# # #     "open_offset"  : 180,
# # #     "close_offset" : 45,
# # #     "traffic"      : [0.20, 0.50, 0.30],
# # #     "proc_time_sec": 70,
# # #     "load_factor"  : 0.85,
# # # }

# # # # ── Compute all days ───────────────────────────────────────────────────────────
# # # with st.spinner("Computing headcount for all days..."):
# # #     all_day_timelines = {}
# # #     for day in available_days:
# # #         try:
# # #             classified = classify_flights(raw_df, station, day)
# # #             if not classified.empty:
# # #                 # Single flight
# # #                 single_tl = build_timelines(
# # #                     classified, single_rules, department_filter="Single"
# # #                 )
# # #                 # Multi flight (check-in)
# # #                 checkin_tl = build_checkin_timeline(
# # #                     classified_flights = classified,
# # #                     equipment_capacity = equip_cap,
# # #                     checkin_config     = checkin_config,
# # #                     equip_overrides    = {},
# # #                 )
# # #                 # Store separately under single / multi keys
# # #                 all_day_timelines[day] = {
# # #                     "single": single_tl,
# # #                     "multi" : checkin_tl,
# # #                 }
# # #             else:
# # #                 all_day_timelines[day] = {"single": {}, "multi": {}}
# # #         except Exception as e:
# # #             st.warning(f"Could not compute Day {day}: {e}")
# # #             all_day_timelines[day] = {"single": {}, "multi": {}}

# # # st.success(f"✅ Computed headcount for **{len(available_days)}** days.")

# # # # ── Summary preview ────────────────────────────────────────────────────────────
# # # st.markdown("---")
# # # st.markdown("### 👁️ Summary Preview")
# # # st.caption("Hourly peak headcount per task per day. Grand Total = sum of all hours.")

# # # # Collect all task names per section
# # # all_static_tasks = list(static_timelines.keys())

# # # all_single_tasks = sorted({
# # #     task
# # #     for day_tl in all_day_timelines.values()
# # #     for task in day_tl.get("single", {}).keys()
# # # })

# # # all_multi_tasks = sorted({
# # #     task
# # #     for day_tl in all_day_timelines.values()
# # #     for task in day_tl.get("multi", {}).keys()
# # # })

# # # preview_rows = []

# # # def _make_row(day, section, task_name, hourly):
# # #     row = {
# # #         "Day"       : DAY_NAMES.get(str(day), day),
# # #         "Section"   : section,
# # #         "Allocation": task_name,
# # #     }
# # #     for h, val in zip(HOUR_LABELS, hourly):
# # #         row[h] = val if val > 0 else 0
# # #     row["Grand Total"] = sum(hourly)
# # #     return row

# # # for day in available_days:
# # #     day_tl = all_day_timelines.get(day, {})

# # #     # Static rows
# # #     for task, tdata in static_timelines.items():
# # #         counts = tdata["counts"] + tdata.get("spillover", np.zeros(MINUTES_IN_DAY, dtype=int))
# # #         preview_rows.append(_make_row(day, "Static", task, _aggregate_hourly(counts)))

# # #     # Single flight rows
# # #     for task in all_single_tasks:
# # #         if task in day_tl.get("single", {}):
# # #             hourly = _aggregate_hourly(day_tl["single"][task]["counts"])
# # #         else:
# # #             hourly = [0] * 24
# # #         preview_rows.append(_make_row(day, "Single Flight", task, hourly))

# # #     # Multi flight rows
# # #     for task in all_multi_tasks:
# # #         if task in day_tl.get("multi", {}):
# # #             hourly = _aggregate_hourly(day_tl["multi"][task]["counts"])
# # #         else:
# # #             hourly = [0] * 24
# # #         preview_rows.append(_make_row(day, "Multi Flight", task, hourly))

# # # if preview_rows:
# # #     preview_df = pd.DataFrame(preview_rows)

# # #     # Day filter
# # #     selected_preview_day = st.selectbox(
# # #         "Filter preview by day",
# # #         options=["All Days"] + [DAY_NAMES[d] for d in available_days],
# # #     )
# # #     if selected_preview_day != "All Days":
# # #         preview_df = preview_df[preview_df["Day"] == selected_preview_day]

# # #     # Section filter
# # #     selected_section = st.selectbox(
# # #         "Filter by section",
# # #         options=["All Sections", "Static", "Single Flight", "Multi Flight"],
# # #     )
# # #     if selected_section != "All Sections":
# # #         preview_df = preview_df[preview_df["Section"] == selected_section]

# # #     # Style and display
# # #     section_series = preview_df["Section"].reset_index(drop=True)
# # #     display_df     = preview_df.drop(columns=["Section"]).reset_index(drop=True)

# # #     def _style_section(row):
# # #         section = section_series.iloc[row.name]
# # #         if section == "Static":
# # #             return ["background-color: #D9E1F2;"] * len(row)
# # #         elif section == "Single Flight":
# # #             return ["background-color: #E2EFDA;"] * len(row)
# # #         elif section == "Multi Flight":
# # #             return ["background-color: #FFF2CC;"] * len(row)
# # #         return [""] * len(row)

# # #     st.dataframe(
# # #         display_df.style.apply(_style_section, axis=1),
# # #         use_container_width=True,
# # #         height=400,
# # #     )

# # #     numeric_cols = HOUR_LABELS + ["Grand Total"]
# # #     totals = preview_df[numeric_cols].sum()
# # #     st.markdown(f"**Overall Grand Total (staff-hours): `{int(totals['Grand Total'])}`**")

# # # else:
# # #     st.info("No headcount data to preview. Configure rules on previous pages.")

# # # # ── Export settings ────────────────────────────────────────────────────────────
# # # st.markdown("---")
# # # st.markdown("### ⚙️ Export Settings")

# # # st.markdown("### Smoothing")

# # # # Add this inside the Export Settings section
# # # st.markdown("#### 📈 Smoothing")
# # # export_mode = st.radio(
# # #     "Export version",
# # #     options=["Raw", "Smoothed"],
# # #     horizontal=True,
# # #     help="Raw = exact calculation. Smoothed = rolling maximum for deployable schedule."
# # # )
# # # if export_mode == "Smoothed":
# # #     export_window = st.slider(
# # #         "Smoothing window (minutes)",
# # #         min_value=5, max_value=120, value=30, step=5,
# # #     )
# # # else:
# # #     export_window = 30
 

# # # col1, col2 = st.columns(2)
# # # with col1:
# # #     interval_options = {
# # #         "1 Hour": 60,
# # #         "30 Min": 30,
# # #         "15 Min": 15,
# # #         "5 Min" : 5,
# # #         "1 Min" : 1,
# # #     }
# # #     selected_interval = st.selectbox(
# # #         "Detail sheet column resolution",
# # #         options=list(interval_options.keys()),
# # #         index=0,
# # #         help="Summary sheet is always 1-hour. This controls per-day detail sheets."
# # #     )
# # #     interval_min = interval_options[selected_interval]

# # # with col2:
# # #     file_name = st.text_input(
# # #         "File name",
# # #         value=f"ManpowerPlan_{station}_{month}.xlsx",
# # #     )

# # # # ── Generate and download ──────────────────────────────────────────────────────
# # # st.markdown("---")


# # # # Apply smoothing to multi timelines if selected
# # # if export_mode == "Smoothed":
# # #     from shared.timeline import smooth_timeline
# # #     for day in all_day_timelines:
# # #         for task, tdata in all_day_timelines[day].get("multi", {}).items():
# # #             tdata["counts"] = smooth_timeline(tdata["counts"], export_window)

# # # if st.button("🔄 Generate Excel", type="primary"):
# # #     with st.spinner("Building Excel workbook..."):
# # #         try:
# # #             excel_bytes = build_excel(
# # #                 all_day_timelines = all_day_timelines,
# # #                 static_timelines  = static_timelines,
# # #                 available_days    = available_days,
# # #                 station           = station,
# # #                 month             = month,
# # #                 interval_min      = interval_min,
# # #             )
# # #             st.download_button(
# # #                 label     = "⬇️ Download Excel",
# # #                 data      = excel_bytes,
# # #                 file_name = file_name,
# # #                 mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
# # #             )
# # #             st.success("✅ Excel ready — click Download above.")

# # #         except Exception as e:
# # #             st.error(f"❌ Export failed: {e}")
# # #             st.exception(e)
            




# # """
# # pages/5_Export.py
# # Export — preview all days + download Excel workbook.
# # Smoothing applied to Multi Flight (Check-in) before export.
# # """

# # import streamlit as st
# # import pandas as pd
# # import numpy as np
# # import sys, os

# # sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# # from shared.session_state import (
# #     init_session_state,
# #     KEY_FILTERED_FLIGHTS, KEY_RULES,
# #     KEY_STATIC_TASKS, KEY_SELECTED_STATION,
# #     KEY_SELECTED_DAY, KEY_RAW_FLIGHTS,
# #     KEY_EQUIPMENT_CAP,
# # )
# # from shared.flight_classifier import classify_flights, get_available_days, FREQ_DAY_MAP
# # from shared.timeline import (
# #     build_timelines, MINUTES_IN_DAY,
# #     rolling_average, rolling_maximum,
# # )
# # from shared.exporter import build_excel, DAY_NAMES, _aggregate_hourly, HOUR_LABELS
# # from shared.static_helpers import build_static_timelines
# # from shared.checkin import build_checkin_timeline

# # st.set_page_config(
# #     page_title="Export | Manpower Planner",
# #     page_icon="✈️",
# #     layout="wide",
# # )

# # init_session_state()

# # st.title("📤 Export Manpower Plan")
# # st.markdown("---")

# # # ── Guards ─────────────────────────────────────────────────────────────────────
# # raw_df    = st.session_state[KEY_RAW_FLIGHTS]
# # station   = st.session_state[KEY_SELECTED_STATION]
# # rules     = st.session_state[KEY_RULES]
# # tasks     = st.session_state[KEY_STATIC_TASKS]
# # equip_cap = st.session_state[KEY_EQUIPMENT_CAP]

# # if raw_df is None:
# #     st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
# #     st.stop()

# # if not station:
# #     st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
# #     st.stop()

# # st.markdown(f"**Station:** `{station}`")
# # st.markdown("---")

# # # ── Detect month ───────────────────────────────────────────────────────────────
# # month = "Unknown"
# # for col in ["Month", "month"]:
# #     if col in raw_df.columns:
# #         vals = raw_df[col].dropna().astype(str).unique()
# #         if len(vals) > 0:
# #             month = vals[0].strip()
# #         break

# # # ── Available days ─────────────────────────────────────────────────────────────
# # available_days = get_available_days(raw_df, station)

# # if not available_days:
# #     st.error("No flights found for this station.")
# #     st.stop()

# # # ── Day availability display ───────────────────────────────────────────────────
# # st.markdown("### 📅 Days Available")
# # day_cols = st.columns(7)
# # for i, d in enumerate(["1", "2", "3", "4", "5", "6", "7"]):
# #     label = FREQ_DAY_MAP[d][:3]
# #     if d in available_days:
# #         day_cols[i].success(f"✅ {label}")
# #     else:
# #         day_cols[i].info(f"— {label}")

# # st.markdown("---")

# # # ── Static timelines (day-independent) ────────────────────────────────────────
# # static_timelines = build_static_timelines(tasks) if tasks else {}

# # # ── Single rules ───────────────────────────────────────────────────────────────
# # single_rules = rules[
# #     rules["Department"].astype(str).str.strip().str.lower() == "single"
# # ].copy()

# # # ── Check-in config (defaults) ─────────────────────────────────────────────────
# # checkin_config = {
# #     "open_offset"  : 180,
# #     "close_offset" : 45,
# #     "traffic"      : [0.20, 0.50, 0.30],
# #     "proc_time_sec": 70,
# #     "load_factor"  : 0.85,
# # }

# # # ── Compute all days ───────────────────────────────────────────────────────────
# # with st.spinner("Computing headcount for all days..."):
# #     all_day_timelines = {}
# #     for day in available_days:
# #         try:
# #             classified = classify_flights(raw_df, station, day)
# #             if not classified.empty:
# #                 single_tl = build_timelines(
# #                     classified, single_rules, department_filter="Single"
# #                 )
# #                 checkin_tl = build_checkin_timeline(
# #                     classified_flights = classified,
# #                     equipment_capacity = equip_cap,
# #                     checkin_config     = checkin_config,
# #                     equip_overrides    = {},
# #                 )
# #                 all_day_timelines[day] = {
# #                     "single": single_tl,
# #                     "multi" : checkin_tl,
# #                 }
# #             else:
# #                 all_day_timelines[day] = {"single": {}, "multi": {}}
# #         except Exception as e:
# #             st.warning(f"Could not compute Day {day}: {e}")
# #             all_day_timelines[day] = {"single": {}, "multi": {}}

# # st.success(f"✅ Computed headcount for **{len(available_days)}** days.")

# # # ── Summary preview ────────────────────────────────────────────────────────────
# # st.markdown("---")
# # st.markdown("### 👁️ Summary Preview")
# # st.caption(
# #     "Hourly peak headcount per task per day. "
# #     "Preview always shows Raw values — smoothing applied on export only."
# # )

# # all_static_tasks = list(static_timelines.keys())
# # all_single_tasks = sorted({
# #     task
# #     for day_tl in all_day_timelines.values()
# #     for task in day_tl.get("single", {}).keys()
# # })
# # all_multi_tasks = sorted({
# #     task
# #     for day_tl in all_day_timelines.values()
# #     for task in day_tl.get("multi", {}).keys()
# # })

# # preview_rows = []

# # def _make_row(day, section, task_name, hourly):
# #     row = {
# #         "Day"       : DAY_NAMES.get(str(day), day),
# #         "Section"   : section,
# #         "Allocation": task_name,
# #     }
# #     for h, val in zip(HOUR_LABELS, hourly):
# #         row[h] = val if val > 0 else 0
# #     row["Grand Total"] = sum(hourly)
# #     return row

# # for day in available_days:
# #     day_tl = all_day_timelines.get(day, {})

# #     # Static
# #     for task, tdata in static_timelines.items():
# #         counts = tdata["counts"] + tdata.get(
# #             "spillover", np.zeros(MINUTES_IN_DAY, dtype=int)
# #         )
# #         preview_rows.append(_make_row(day, "Static", task, _aggregate_hourly(counts)))

# #     # Single
# #     for task in all_single_tasks:
# #         if task in day_tl.get("single", {}):
# #             hourly = _aggregate_hourly(day_tl["single"][task]["counts"])
# #         else:
# #             hourly = [0] * 24
# #         preview_rows.append(_make_row(day, "Single Flight", task, hourly))

# #     # Multi
# #     for task in all_multi_tasks:
# #         if task in day_tl.get("multi", {}):
# #             hourly = _aggregate_hourly(day_tl["multi"][task]["counts"])
# #         else:
# #             hourly = [0] * 24
# #         preview_rows.append(_make_row(day, "Multi Flight", task, hourly))

# # if preview_rows:
# #     preview_df = pd.DataFrame(preview_rows)

# #     # Day filter
# #     selected_preview_day = st.selectbox(
# #         "Filter preview by day",
# #         options=["All Days"] + [DAY_NAMES[d] for d in available_days],
# #     )
# #     if selected_preview_day != "All Days":
# #         preview_df = preview_df[preview_df["Day"] == selected_preview_day]

# #     # Section filter
# #     selected_section = st.selectbox(
# #         "Filter by section",
# #         options=["All Sections", "Static", "Single Flight", "Multi Flight"],
# #     )
# #     if selected_section != "All Sections":
# #         preview_df = preview_df[preview_df["Section"] == selected_section]

# #     # Style and display
# #     section_series = preview_df["Section"].reset_index(drop=True)
# #     display_df     = preview_df.drop(columns=["Section"]).reset_index(drop=True)

# #     def _style_section(row):
# #         section = section_series.iloc[row.name]
# #         if section == "Static":
# #             return ["background-color: #D9E1F2;"] * len(row)
# #         elif section == "Single Flight":
# #             return ["background-color: #E2EFDA;"] * len(row)
# #         elif section == "Multi Flight":
# #             return ["background-color: #FFF2CC;"] * len(row)
# #         return [""] * len(row)

# #     st.dataframe(
# #         display_df.style.apply(_style_section, axis=1),
# #         use_container_width=True,
# #         height=400,
# #     )

# #     numeric_cols = HOUR_LABELS + ["Grand Total"]
# #     totals       = preview_df[numeric_cols].sum()
# #     st.markdown(
# #         f"**Overall Grand Total (staff-hours): `{int(totals['Grand Total'])}`**"
# #     )
# # else:
# #     st.info("No headcount data to preview. Configure rules on previous pages.")

# # # ── Export settings ────────────────────────────────────────────────────────────
# # st.markdown("---")
# # st.markdown("### ⚙️ Export Settings")

# # col1, col2 = st.columns(2)

# # with col1:
# #     interval_options = {
# #         "1 Hour": 60,
# #         "30 Min": 30,
# #         "15 Min": 15,
# #         "5 Min" : 5,
# #         "1 Min" : 1,
# #     }
# #     selected_interval = st.selectbox(
# #         "Detail sheet column resolution",
# #         options=list(interval_options.keys()),
# #         index=0,
# #         help="Summary sheet is always 1-hour. This controls per-day detail sheets."
# #     )
# #     interval_min = interval_options[selected_interval]

# # with col2:
# #     file_name = st.text_input(
# #         "File name",
# #         value=f"ManpowerPlan_{station}_{month}.xlsx",
# #     )

# # # ── Smoothing settings ─────────────────────────────────────────────────────────
# # st.markdown("#### 📈 Smoothing (Multi Flight / Check-in only)")
# # st.caption(
# #     "Smoothing flattens the check-in counter curve for realistic deployment. "
# #     "Single Flight and Static tasks are not affected."
# # )

# # smooth_col1, smooth_col2, smooth_col3 = st.columns(3)

# # with smooth_col1:
# #     export_mode = st.radio(
# #         "Export version",
# #         options=["Raw", "Rolling Average", "Rolling Maximum"],
# #         help=(
# #             "Raw = exact calculation.\n"
# #             "Rolling Average = cost-efficient flattened curve.\n"
# #             "Rolling Maximum = safety-first, never under-staffs."
# #         )
# #     )

# # with smooth_col2:
# #     export_window = st.slider(
# #         "Smoothing Window (mins)",
# #         min_value=5,
# #         max_value=120,
# #         value=30,
# #         step=5,
# #         disabled=(export_mode == "Raw"),
# #         help="Window size for smoothing. Larger = smoother curve."
# #     )

# # with smooth_col3:
# #     if export_mode == "Rolling Average":
# #         export_avg_type = st.radio(
# #             "Average Type",
# #             options=["Centered", "Look-ahead"],
# #             horizontal=True,
# #             help=(
# #                 "Centered: N/2 mins before and after.\n"
# #                 "Look-ahead: next N mins from current point."
# #             )
# #         )
# #     else:
# #         export_avg_type = "Centered"

# # # ── Smoothing preview ──────────────────────────────────────────────────────────
# # if export_mode != "Raw":
# #     st.caption(
# #         f"📊 **{export_mode}** with **{export_window} min** window "
# #         f"{'(' + export_avg_type + ')' if export_mode == 'Rolling Average' else ''} "
# #         f"will be applied to Check-in counters in the exported file."
# #     )

# # # ── Generate and download ──────────────────────────────────────────────────────
# # st.markdown("---")

# # if st.button("🔄 Generate Excel", type="primary"):
# #     with st.spinner("Building Excel workbook..."):
# #         try:
# #             # Deep copy timelines so preview is not affected
# #             import copy
# #             export_timelines = copy.deepcopy(all_day_timelines)

# #             # Apply smoothing to multi timelines if selected
# #             if export_mode != "Raw":
# #                 for day in export_timelines:
# #                     for task, tdata in export_timelines[day].get("multi", {}).items():
# #                         if export_mode == "Rolling Average":
# #                             tdata["counts"] = rolling_average(
# #                                 tdata["counts"],
# #                                 export_window,
# #                                 export_avg_type.lower().replace("-", ""),
# #                             )
# #                         else:
# #                             tdata["counts"] = rolling_maximum(
# #                                 tdata["counts"],
# #                                 export_window,
# #                             )

# #             excel_bytes = build_excel(
# #                 all_day_timelines = export_timelines,
# #                 static_timelines  = static_timelines,
# #                 available_days    = available_days,
# #                 station           = station,
# #                 month             = month,
# #                 interval_min      = interval_min,
# #             )

# #             st.download_button(
# #                 label     = "⬇️ Download Excel",
# #                 data      = excel_bytes,
# #                 file_name = file_name,
# #                 mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
# #             )
# #             st.success(
# #                 f"✅ Excel ready — "
# #                 f"{'Raw' if export_mode == 'Raw' else export_mode + ' (' + str(export_window) + ' min)'} "
# #                 f"version. Click Download above."
# #             )

# #         except Exception as e:
# #             st.error(f"❌ Export failed: {e}")
# #             st.exception(e)




# """
# pages/5_Export.py
# Export — preview all days + download Excel workbook.
# Smoothing and cap settings read from Multi Flight page via session state.
# """

# import streamlit as st
# import pandas as pd
# import numpy as np
# import copy
# import sys, os

# sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
# from shared.ui import apply_global_styles
# # apply_global_styles()


# from shared.session_state import (
#     init_session_state,
#     KEY_FILTERED_FLIGHTS, KEY_RULES,
#     KEY_STATIC_TASKS, KEY_SELECTED_STATION,
#     KEY_SELECTED_DAY, KEY_RAW_FLIGHTS,
#     KEY_EQUIPMENT_CAP,
#     KEY_CHECKIN_VIEW_MODE, KEY_CHECKIN_WINDOW,
#     KEY_CHECKIN_APPLY_CAP, KEY_CHECKIN_MIN_COUNTERS,
#     KEY_CHECKIN_MAX_COUNTERS,KEY_CHECKIN_BUCKET_SIZE,
#     KEY_AOG_THRESHOLD
# )
# from shared.flight_classifier import classify_flights, get_available_days, FREQ_DAY_MAP
# from shared.timeline import (
#     build_timelines, MINUTES_IN_DAY,
#     rolling_average, rolling_maximum,
#     apply_cap,bucket_minimum
# )
# from shared.exporter import build_excel, DAY_NAMES, _aggregate_hourly, HOUR_LABELS
# from shared.static_helpers import build_static_timelines
# from shared.checkin import build_checkin_timeline


# st.set_page_config(
#     page_title="Export | Manpower Planner",
#     page_icon="✈️",
#     layout="wide",
# )

# init_session_state()
# apply_global_styles()

# st.title("📤 Export Manpower Plan")
# st.markdown("---")

# # ── Guards ─────────────────────────────────────────────────────────────────────
# raw_df    = st.session_state[KEY_RAW_FLIGHTS]
# station   = st.session_state[KEY_SELECTED_STATION]
# rules     = st.session_state[KEY_RULES]
# tasks     = st.session_state[KEY_STATIC_TASKS]
# equip_cap = st.session_state[KEY_EQUIPMENT_CAP]

# if raw_df is None:
#     st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
#     st.stop()

# if not station:
#     st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
#     st.stop()

# st.markdown(f"**Station:** `{station}`")
# st.markdown("---")


# aog_threshold = st.session_state.get(KEY_AOG_THRESHOLD)
# # ── Detect month ───────────────────────────────────────────────────────────────
# month = "Unknown"
# for col in ["Month", "month"]:
#     if col in raw_df.columns:
#         vals = raw_df[col].dropna().astype(str).unique()
#         if len(vals) > 0:
#             month = vals[0].strip()
#         break

# # ── Available days ─────────────────────────────────────────────────────────────
# available_days = get_available_days(raw_df, station)

# if not available_days:
#     st.error("No flights found for this station.")
#     st.stop()

# # ── Day availability display ───────────────────────────────────────────────────
# st.markdown("### 📅 Days Available")
# day_cols = st.columns(7)
# for i, d in enumerate(["1", "2", "3", "4", "5", "6", "7"]):
#     label = FREQ_DAY_MAP[d][:3]
#     if d in available_days:
#         day_cols[i].success(f"✅ {label}")
#     else:
#         day_cols[i].info(f"— {label}")

# st.markdown("---")

# # ── Static timelines (day-independent) ────────────────────────────────────────
# static_timelines = build_static_timelines(tasks) if tasks else {}

# # ── Single rules ───────────────────────────────────────────────────────────────
# single_rules = rules[
#     rules["Department"].astype(str).str.strip().str.lower() == "single"
# ].copy()

# # ── Check-in config (defaults) ─────────────────────────────────────────────────
# checkin_config = {
#     "open_offset"  : 180,
#     "close_offset" : 45,
#     "traffic"      : [0.20, 0.50, 0.30],
#     "proc_time_sec": 70,
#     "load_factor"  : 0.85,
# }

# # ── Compute all days ───────────────────────────────────────────────────────────
# with st.spinner("Computing headcount for all days..."):
#     all_day_timelines = {}
#     for day in available_days:
#         try:
#             classified = classify_flights(raw_df, station, day,aog_threshold=aog_threshold)
#             if not classified.empty:
#                 single_tl  = build_timelines(
#                     classified, single_rules, department_filter="Single"
#                 )
#                 checkin_tl = build_checkin_timeline(
#                     classified_flights = classified,
#                     equipment_capacity = equip_cap,
#                     checkin_config     = checkin_config,
#                     equip_overrides    = {},
#                 )
#                 all_day_timelines[day] = {
#                     "single": single_tl,
#                     "multi" : checkin_tl,
#                 }
#             else:
#                 all_day_timelines[day] = {"single": {}, "multi": {}}
#         except Exception as e:
#             st.warning(f"Could not compute Day {day}: {e}")
#             all_day_timelines[day] = {"single": {}, "multi": {}}

# st.success(f"✅ Computed headcount for **{len(available_days)}** days.")

# # ── Summary preview ────────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### 👁️ Summary Preview")
# st.caption(
#     "Preview always shows Raw values. "
#     "Smoothing and cap are applied on export only."
# )

# all_static_tasks = list(static_timelines.keys())
# all_single_tasks = sorted({
#     task
#     for day_tl in all_day_timelines.values()
#     for task in day_tl.get("single", {}).keys()
# })
# all_multi_tasks = sorted({
#     task
#     for day_tl in all_day_timelines.values()
#     for task in day_tl.get("multi", {}).keys()
# })

# preview_rows = []

# def _make_row(day, section, task_name, hourly):
#     row = {
#         "Day"       : DAY_NAMES.get(str(day), day),
#         "Section"   : section,
#         "Allocation": task_name,
#     }
#     for h, val in zip(HOUR_LABELS, hourly):
#         row[h] = val if val > 0 else 0
#     row["Grand Total"] = sum(hourly)
#     return row

# for day in available_days:
#     day_tl = all_day_timelines.get(day, {})

#     # Static
#     for task, tdata in static_timelines.items():
#         counts = tdata["counts"] + tdata.get(
#             "spillover", np.zeros(MINUTES_IN_DAY, dtype=int)
#         )
#         preview_rows.append(_make_row(day, "Static", task, _aggregate_hourly(counts)))

#     # Single
#     for task in all_single_tasks:
#         if task in day_tl.get("single", {}):
#             hourly = _aggregate_hourly(day_tl["single"][task]["counts"])
#         else:
#             hourly = [0] * 24
#         preview_rows.append(_make_row(day, "Single Flight", task, hourly))

#     # Multi
#     for task in all_multi_tasks:
#         if task in day_tl.get("multi", {}):
#             hourly = _aggregate_hourly(day_tl["multi"][task]["counts"])
#         else:
#             hourly = [0] * 24
#         preview_rows.append(_make_row(day, "Multi Flight", task, hourly))

# if preview_rows:
#     preview_df = pd.DataFrame(preview_rows)

#     # Day filter
#     selected_preview_day = st.selectbox(
#         "Filter preview by day",
#         options=["All Days"] + [DAY_NAMES[d] for d in available_days],
#     )
#     if selected_preview_day != "All Days":
#         preview_df = preview_df[preview_df["Day"] == selected_preview_day]

#     # Section filter
#     selected_section = st.selectbox(
#         "Filter by section",
#         options=["All Sections", "Static", "Single Flight", "Multi Flight"],
#     )
#     if selected_section != "All Sections":
#         preview_df = preview_df[preview_df["Section"] == selected_section]

#     # Style and display
#     section_series = preview_df["Section"].reset_index(drop=True)
#     display_df     = preview_df.drop(columns=["Section"]).reset_index(drop=True)

#     def _style_section(row):
#         section = section_series.iloc[row.name]
#         if section == "Static":
#             return ["background-color: #D9E1F2;"] * len(row)
#         elif section == "Single Flight":
#             return ["background-color: #E2EFDA;"] * len(row)
#         elif section == "Multi Flight":
#             return ["background-color: #FFF2CC;"] * len(row)
#         return [""] * len(row)

#     st.dataframe(
#         display_df.style.apply(_style_section, axis=1),
#         use_container_width=True,
#         height=400,
#     )

#     numeric_cols = HOUR_LABELS + ["Grand Total"]
#     totals       = preview_df[numeric_cols].sum()
#     st.markdown(
#         f"**Overall Grand Total (staff-hours): `{int(totals['Grand Total'])}`**"
#     )

# else:
#     st.info("No headcount data to preview. Configure rules on previous pages.")

# # ── Export settings ────────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### ⚙️ Export Settings")

# col1, col2 = st.columns(2)

# with col1:
#     interval_options = {
#         "1 Hour": 60,
#         "30 Min": 30,
#         "15 Min": 15,
#         "5 Min" : 5,
#         "1 Min" : 1,
#     }
#     selected_interval = st.selectbox(
#         "Detail sheet column resolution",
#         options=list(interval_options.keys()),
#         index=0,
#         help="Summary sheet is always 1-hour. This controls per-day detail sheets."
#     )
#     interval_min = interval_options[selected_interval]

# with col2:
#     file_name = st.text_input(
#         "File name",
#         value=f"ManpowerPlan_{station}_{month}.xlsx",
#     )

# # ── Read smoothing + cap settings from Multi Flight page ──────────────────────
# st.markdown("#### 📈 Check-in Export Settings")
# st.caption("These settings are carried over from the Multi Flight page.")

# export_mode      = st.session_state.get(KEY_CHECKIN_VIEW_MODE,    "Raw")
# export_window    = st.session_state.get(KEY_CHECKIN_WINDOW,        30)
# apply_cap_export = st.session_state.get(KEY_CHECKIN_APPLY_CAP,     False)
# min_counters     = st.session_state.get(KEY_CHECKIN_MIN_COUNTERS,  1)
# max_counters     = st.session_state.get(KEY_CHECKIN_MAX_COUNTERS,  50)
# export_bucket_size = st.session_state.get(KEY_CHECKIN_BUCKET_SIZE, 15)

# # Build info message
# # mode_label = export_mode
# # if export_mode != "Raw":
# #     mode_label += f" | Window: {export_window} min"
# # if apply_cap_export:
# #     mode_label += f" | Cap: {min_counters}–{max_counters} counters"

# mode_label = export_mode
# if export_mode == "Rolling Average":
#     mode_label += f" | Window: {export_window} min"
# elif export_mode == "Rolling Maximum":
#     mode_label += f" | Window: {export_window} min"
# elif export_mode == "Bucket Minimum":
#     mode_label += f" | Bucket: {export_bucket_size} min"
# if apply_cap_export:
#     mode_label += f" | Cap: {min_counters}–{max_counters} counters"

# st.info(f"📊 **Check-in will be exported as:** {mode_label}")

# # ── Generate and download ──────────────────────────────────────────────────────
# st.markdown("---")

# if st.button("🔄 Generate Excel", type="primary"):
#     with st.spinner("Building Excel workbook..."):
#         try:
#             # Deep copy so preview is not affected
#             export_timelines = copy.deepcopy(all_day_timelines)

#             # Apply smoothing + cap to multi timelines
#             for day in export_timelines:
#                 for task, tdata in export_timelines[day].get("multi", {}).items():

#                     # Step 1 — Smoothing
#                     if export_mode == "Rolling Average":
#                         tdata["counts"] = rolling_average(
#                             tdata["counts"], export_window, "centered"
#                         )
#                     elif export_mode == "Rolling Maximum":
#                         tdata["counts"] = rolling_maximum(
#                             tdata["counts"], export_window
#                         )
#                     elif export_mode == "Bucket Mimimum":
#                         tdata["counts"] = bucket_minimum(
#                             tdata["counts"], export_bucket_size
#                         )
#                     # Raw — no smoothing

#                     # Step 2 — Cap (after smoothing)
#                     if apply_cap_export:
#                         tdata["counts"] = apply_cap(
#                             tdata["counts"], min_counters, max_counters
#                         )

#             # excel_bytes = build_excel(
#             #     all_day_timelines = export_timelines,
#             #     static_timelines  = static_timelines,
#             #     available_days    = available_days,
#             #     station           = station,
#             #     month             = month,
#             #     interval_min      = interval_min,
#             # )
            
#             excel_bytes = build_excel(
#                 all_day_timelines = all_day_timelines,
#                 static_timelines  = static_timelines,
#                 available_days    = available_days,
#                 station           = station,
#                 month             = month,
#                 interval_min      = interval_min,
#                 rules_df          = rules,
#                 static_tasks      = tasks,
#             )

#             st.download_button(
#                 label     = "⬇️ Download Excel",
#                 data      = excel_bytes,
#                 file_name = file_name,
#                 mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#             )
#             st.success(
#                 f"✅ Excel ready — exported as **{mode_label}**. "
#                 "Click Download above."
#             )

#         except Exception as e:
#             st.error(f"❌ Export failed: {e}")
#             st.exception(e)



"""
pages/5_Export.py
Export — preview all days + download Excel workbook.
Smoothing and cap settings read from Multi Flight page via session state.
"""

import streamlit as st
import pandas as pd
import numpy as np
import copy
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from shared.ui import apply_global_styles


from shared.session_state import (
    init_session_state,
    KEY_FILTERED_FLIGHTS, KEY_RULES,
    KEY_STATIC_TASKS, KEY_SELECTED_STATION,
    KEY_SELECTED_DAY, KEY_RAW_FLIGHTS,
    KEY_EQUIPMENT_CAP,
    KEY_CHECKIN_VIEW_MODE, KEY_CHECKIN_WINDOW,
    KEY_CHECKIN_APPLY_CAP, KEY_CHECKIN_MIN_COUNTERS,
    KEY_CHECKIN_MAX_COUNTERS, KEY_CHECKIN_BUCKET_SIZE,
    KEY_AOG_THRESHOLD,
)
from shared.flight_classifier import classify_flights, get_available_days, FREQ_DAY_MAP
from shared.timeline import (
    build_timelines, MINUTES_IN_DAY,
    rolling_average, rolling_maximum,
    apply_cap, bucket_minimum,
)
from shared.exporter import build_excel, DAY_NAMES, _aggregate_hourly, HOUR_LABELS
from shared.static_helpers import build_static_timelines
from shared.checkin import build_checkin_timeline


st.set_page_config(
    page_title="Export | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)

init_session_state()
apply_global_styles()

st.title("📤 Export Manpower Plan")
st.markdown("---")

# ── Guards ─────────────────────────────────────────────────────────────────────
raw_df    = st.session_state[KEY_RAW_FLIGHTS]
station   = st.session_state[KEY_SELECTED_STATION]
rules     = st.session_state[KEY_RULES]
tasks     = st.session_state[KEY_STATIC_TASKS]
equip_cap = st.session_state[KEY_EQUIPMENT_CAP]

if raw_df is None:
    st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
    st.stop()

if not station:
    st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
    st.stop()

st.markdown(f"**Station:** `{station}`")
st.markdown("---")

# FIX 1 — Added default of 90. Without this, aog_threshold could be None
# which silently breaks classify_flights() for every day except the one
# where session state happened to already be populated, causing the
# try/except below to swallow the error and return empty data (all zeros).
aog_threshold = st.session_state.get(KEY_AOG_THRESHOLD, 90)

# ── Detect month ───────────────────────────────────────────────────────────────
month = "Unknown"
for col in ["Month", "month"]:
    if col in raw_df.columns:
        vals = raw_df[col].dropna().astype(str).unique()
        if len(vals) > 0:
            month = vals[0].strip()
        break

# ── Available days ─────────────────────────────────────────────────────────────
available_days = get_available_days(raw_df, station)

if not available_days:
    st.error("No flights found for this station.")
    st.stop()

# ── Day availability display ───────────────────────────────────────────────────
st.markdown("### 📅 Days Available")
day_cols = st.columns(7)
for i, d in enumerate(["1", "2", "3", "4", "5", "6", "7"]):
    label = FREQ_DAY_MAP[d][:3]
    if d in available_days:
        day_cols[i].success(f"✅ {label}")
    else:
        day_cols[i].info(f"— {label}")

st.markdown("---")

# ── Static timelines (day-independent) ────────────────────────────────────────
static_timelines = build_static_timelines(tasks) if tasks else {}

# ── Single rules ───────────────────────────────────────────────────────────────
single_rules = rules[
    rules["Department"].astype(str).str.strip().str.lower() == "single"
].copy()

# ── Check-in config (defaults) ─────────────────────────────────────────────────
checkin_config = {
    "open_offset"  : 180,
    "close_offset" : 45,
    "traffic"      : [0.20, 0.50, 0.30],
    "proc_time_sec": 70,
    "load_factor"  : 0.85,
}

# ── Compute all days ───────────────────────────────────────────────────────────
with st.spinner("Computing headcount for all days..."):
    all_day_timelines = {}
    for day in available_days:
        try:
            classified = classify_flights(
                raw_df, station, day, aog_threshold=aog_threshold
            )
            if not classified.empty:
                single_tl  = build_timelines(
                    classified, single_rules, department_filter="Single"
                )
                checkin_tl = build_checkin_timeline(
                    classified_flights = classified,
                    equipment_capacity = equip_cap,
                    checkin_config     = checkin_config,
                    equip_overrides    = {},
                )
                all_day_timelines[day] = {
                    "single": single_tl,
                    "multi" : checkin_tl,
                }
            else:
                all_day_timelines[day] = {"single": {}, "multi": {}}
        except Exception as e:
            st.warning(f"Could not compute {FREQ_DAY_MAP.get(day, day)}: {e}")
            all_day_timelines[day] = {"single": {}, "multi": {}}

st.success(f"✅ Computed headcount for **{len(available_days)}** days.")

# ── Summary preview ────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 👁️ Summary Preview")
st.caption(
    "Preview always shows Raw values. "
    "Smoothing and cap are applied on export only."
)

all_static_tasks = list(static_timelines.keys())
all_single_tasks = sorted({
    task
    for day_tl in all_day_timelines.values()
    for task in day_tl.get("single", {}).keys()
})
all_multi_tasks = sorted({
    task
    for day_tl in all_day_timelines.values()
    for task in day_tl.get("multi", {}).keys()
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
    day_tl = all_day_timelines.get(day, {})

    # Static
    for task, tdata in static_timelines.items():
        counts = tdata["counts"] + tdata.get(
            "spillover", np.zeros(MINUTES_IN_DAY, dtype=int)
        )
        preview_rows.append(_make_row(day, "Static", task, _aggregate_hourly(counts)))

    # Single
    for task in all_single_tasks:
        if task in day_tl.get("single", {}):
            hourly = _aggregate_hourly(day_tl["single"][task]["counts"])
        else:
            hourly = [0] * 24
        preview_rows.append(_make_row(day, "Single Flight", task, hourly))

    # Multi
    for task in all_multi_tasks:
        if task in day_tl.get("multi", {}):
            hourly = _aggregate_hourly(day_tl["multi"][task]["counts"])
        else:
            hourly = [0] * 24
        preview_rows.append(_make_row(day, "Multi Flight", task, hourly))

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
        options=["All Sections", "Static", "Single Flight", "Multi Flight"],
    )
    if selected_section != "All Sections":
        preview_df = preview_df[preview_df["Section"] == selected_section]

    # Style and display
    section_series = preview_df["Section"].reset_index(drop=True)
    display_df     = preview_df.drop(columns=["Section"]).reset_index(drop=True)

    def _style_section(row):
        section = section_series.iloc[row.name]
        if section == "Static":
            return ["background-color: #D9E1F2;"] * len(row)
        elif section == "Single Flight":
            return ["background-color: #E2EFDA;"] * len(row)
        elif section == "Multi Flight":
            return ["background-color: #FFF2CC;"] * len(row)
        return [""] * len(row)

    st.dataframe(
        display_df.style.apply(_style_section, axis=1),
        use_container_width=True,
        height=400,
    )

    numeric_cols = HOUR_LABELS + ["Grand Total"]
    totals       = preview_df[numeric_cols].sum()
    st.markdown(
        f"**Overall Grand Total (staff-hours): `{int(totals['Grand Total'])}`**"
    )

else:
    st.info("No headcount data to preview. Configure rules on previous pages.")

# ── Export settings ────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### ⚙️ Export Settings")

col1, col2 = st.columns(2)

with col1:
    interval_options = {
        "1 Hour": 60,
        "30 Min": 30,
        "15 Min": 15,
        "5 Min" : 5,
        "1 Min" : 1,
    }
    selected_interval = st.selectbox(
        "Detail sheet column resolution",
        options=list(interval_options.keys()),
        index=0,
        help="Summary sheet is always 1-hour. This controls per-day detail sheets."
    )
    interval_min = interval_options[selected_interval]

with col2:
    file_name = st.text_input(
        "File name",
        value=f"ManpowerPlan_{station}_{month}.xlsx",
    )

# ── Read smoothing + cap settings from Multi Flight page ──────────────────────
st.markdown("#### 📈 Check-in Export Settings")
st.caption("These settings are carried over from the Multi Flight page.")

export_mode        = st.session_state.get(KEY_CHECKIN_VIEW_MODE,    "Raw")
export_window      = st.session_state.get(KEY_CHECKIN_WINDOW,        30)
apply_cap_export   = st.session_state.get(KEY_CHECKIN_APPLY_CAP,     False)
min_counters       = st.session_state.get(KEY_CHECKIN_MIN_COUNTERS,  1)
max_counters       = st.session_state.get(KEY_CHECKIN_MAX_COUNTERS,  50)
export_bucket_size = st.session_state.get(KEY_CHECKIN_BUCKET_SIZE,   15)

mode_label = export_mode
if export_mode == "Rolling Average":
    mode_label += f" | Window: {export_window} min"
elif export_mode == "Rolling Maximum":
    mode_label += f" | Window: {export_window} min"
elif export_mode == "Bucket Minimum":
    mode_label += f" | Bucket: {export_bucket_size} min"
if apply_cap_export:
    mode_label += f" | Cap: {min_counters}–{max_counters} counters"

st.info(f"📊 **Check-in will be exported as:** {mode_label}")

# ── Generate and download ──────────────────────────────────────────────────────
st.markdown("---")

if st.button("🔄 Generate Excel", type="primary"):
    with st.spinner("Building Excel workbook..."):
        try:
            # Deep copy so preview is not affected
            export_timelines = copy.deepcopy(all_day_timelines)

            # Apply smoothing + cap to multi timelines
            for day in export_timelines:
                for task, tdata in export_timelines[day].get("multi", {}).items():

                    # Step 1 — Smoothing
                    if export_mode == "Rolling Average":
                        tdata["counts"] = rolling_average(
                            tdata["counts"], export_window, "centered"
                        )
                    elif export_mode == "Rolling Maximum":
                        tdata["counts"] = rolling_maximum(
                            tdata["counts"], export_window
                        )
                    # FIX 2 — was "Bucket Mimimum" (typo), now matches the
                    # actual value set on the Multi Flight page so this
                    # branch actually runs when selected.
                    elif export_mode == "Bucket Minimum":
                        tdata["counts"] = bucket_minimum(
                            tdata["counts"], export_bucket_size
                        )
                    # Raw — no smoothing

                    # Step 2 — Cap (after smoothing)
                    if apply_cap_export:
                        tdata["counts"] = apply_cap(
                            tdata["counts"], min_counters, max_counters
                        )

            # FIX 3 — was passing all_day_timelines (raw, unsmoothed) here.
            # Now correctly passes export_timelines, the deep-copied version
            # that actually has smoothing + cap applied above.
            excel_bytes = build_excel(
                all_day_timelines = export_timelines,
                static_timelines  = static_timelines,
                available_days    = available_days,
                station           = station,
                month             = month,
                interval_min      = interval_min,
                rules_df          = rules,
                static_tasks      = tasks,
            )

            st.download_button(
                label     = "⬇️ Download Excel",
                data      = excel_bytes,
                file_name = file_name,
                mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.success(
                f"✅ Excel ready — exported as **{mode_label}**. "
                "Click Download above."
            )

        except Exception as e:
            st.error(f"❌ Export failed: {e}")
            st.exception(e)
