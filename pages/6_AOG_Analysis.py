

# """
# pages/6_AOG_Analysis.py
# Weekly AOG Analysis — flights on ground across all days.
# Heatmap + Daily Peak + Hourly Overlap + Excel Export (with charts as images).
# """

# import streamlit as st
# import pandas as pd
# import numpy as np
# import plotly.graph_objects as go
# from io import BytesIO
# from openpyxl import Workbook
# from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
# from openpyxl.utils import get_column_letter
# from openpyxl.drawing.image import Image as XLImage
# import sys, os

# sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# # from shared.ui import apply_global_styles


# from shared.session_state import (
#     init_session_state,
#     KEY_RAW_FLIGHTS,
#     KEY_SELECTED_STATION,
#     KEY_AOG_THRESHOLD
# )
# from shared.flight_classifier import (
#     classify_flights, get_available_days, FREQ_DAY_MAP
# )




# st.set_page_config(
#     page_title="AOG Analysis | Manpower Planner",
#     page_icon="✈️",
#     layout="wide",
# )

# init_session_state()
# # apply_global_styles()

# st.title("📊 Weekly AOG Analysis")
# st.markdown("---")

# # ── Guards ─────────────────────────────────────────────────────────────────────
# raw_df  = st.session_state[KEY_RAW_FLIGHTS]
# station = st.session_state[KEY_SELECTED_STATION]

# if raw_df is None:
#     st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
#     st.stop()

# if not station:
#     st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
#     st.stop()

# # Detect month
# month = "Unknown"
# for col in ["Month", "month"]:
#     if col in raw_df.columns:
#         vals = raw_df[col].dropna().astype(str).unique()
#         if len(vals) > 0:
#             month = vals[0].strip()
#         break

# st.markdown(f"**Station:** `{station}` &nbsp;|&nbsp; **Month:** `{month}`")
# st.markdown("---")

# aog_threshold= st.session_state.get(KEY_AOG_THRESHOLD)

# # ── Interval selector ──────────────────────────────────────────────────────────
# st.markdown("### ⚙️ Settings")
# interval_options = {"15 Min": 15, "30 Min": 30, "1 Hour": 60}
# selected_label   = st.select_slider(
#     "Time Interval",
#     options=list(interval_options.keys()),
#     value="1 Hour",
#     help="Controls granularity of heatmap and line chart."
# )
# interval_min   = interval_options[selected_label]
# MINUTES_IN_DAY = 1440
# n_buckets      = MINUTES_IN_DAY // interval_min
# time_labels    = [
#     f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
#     for i in range(n_buckets)
# ]

# st.markdown("---")

# # ── AOG builder ────────────────────────────────────────────────────────────────
# def _build_aog_counts(classified_df: pd.DataFrame) -> np.ndarray:
#     counts = np.zeros(MINUTES_IN_DAY, dtype=int)
#     for _, row in classified_df.iterrows():
#         dept_min = row.get("dept_min")
#         arr_min  = row.get("arr_min")
#         if pd.isna(dept_min):
#             continue
#         dept_min = int(dept_min)
#         if arr_min is None or (isinstance(arr_min, float) and np.isnan(arr_min)):
#             arr_min = max(0, dept_min - 60)
#         else:
#             arr_min = int(arr_min)
#         start = max(0, arr_min)
#         end   = min(MINUTES_IN_DAY - 1, dept_min)
#         if start <= end:
#             counts[start: end + 1] += 1
#     return counts


# def _aggregate(counts: np.ndarray, interval: int) -> list[int]:
#     result = []
#     for i in range(0, MINUTES_IN_DAY, interval):
#         bucket = counts[i: i + interval]
#         result.append(int(bucket.max()) if len(bucket) > 0 else 0)
#     return result


# # ── Build per-day data ─────────────────────────────────────────────────────────
# available_days = get_available_days(raw_df, station)

# if not available_days:
#     st.error("No flights found for this station.")
#     st.stop()

# day_data   = {}
# day_counts = {}

# with st.spinner("Computing AOG timeline for all days..."):
#     for day in ["1","2","3","4","5","6","7"]:
#         if day not in available_days:
#             day_counts[day] = np.zeros(MINUTES_IN_DAY, dtype=int)
#             day_data[day]   = [0] * n_buckets
#             continue
#         try:
#             classified      = classify_flights(raw_df, station, day,aog_threshold=aog_threshold)
#             if not classified.empty:
#                 counts          = _build_aog_counts(classified)
#                 day_counts[day] = counts
#                 day_data[day]   = _aggregate(counts, interval_min)
#             else:
#                 day_counts[day] = np.zeros(MINUTES_IN_DAY, dtype=int)
#                 day_data[day]   = [0] * n_buckets
#         except Exception as e:
#             st.warning(f"Could not compute {FREQ_DAY_MAP[day]}: {e}")
#             day_counts[day] = np.zeros(MINUTES_IN_DAY, dtype=int)
#             day_data[day]   = [0] * n_buckets

# st.success(f"✅ Computed AOG data for **{len(available_days)}** days.")

# # ── Build weekly grid ──────────────────────────────────────────────────────────
# day_names_short = [FREQ_DAY_MAP[d][:3] for d in ["1","2","3","4","5","6","7"]]
# grid_data       = {"Time": time_labels}
# for d, name in zip(["1","2","3","4","5","6","7"], day_names_short):
#     grid_data[name] = day_data[d]

# grid_df = pd.DataFrame(grid_data).set_index("Time")

# # ── Trim to active hours ───────────────────────────────────────────────────────
# row_max    = grid_df.max(axis=1)
# active_idx = [i for i, v in enumerate(row_max.values) if v > 0]

# if active_idx:
#     first_i   = max(0, active_idx[0] - 1)
#     last_i    = min(n_buckets - 1, active_idx[-1] + 1)
#     grid_trim = grid_df.iloc[first_i: last_i + 1]
# else:
#     grid_trim = grid_df

# max_val = int(grid_df.values.max()) if grid_df.values.max() > 0 else 1

# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 1 — Heatmap
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 🌡️ Weekly AOG Heatmap")
# st.caption(
#     "Color intensity shows how many flights are simultaneously on ground. "
#     "Darker red = busier. Helps identify peak hours and days at a glance."
# )

# heatmap_fig = go.Figure(go.Heatmap(
#     z             = grid_trim.values.T,
#     x             = grid_trim.index.tolist(),
#     y             = day_names_short,
#     colorscale    = [
#         [0.0,  "#FFFFFF"],
#         [0.2,  "#FEE2E2"],
#         [0.4,  "#FCA5A5"],
#         [0.6,  "#EF4444"],
#         [0.8,  "#B91C1C"],
#         [1.0,  "#7F1D1D"],
#     ],
#     showscale     = True,
#     colorbar      = dict(
#         title     = dict(
#             text  = "Flights<br>on Ground",
#             font  = dict(size=12),
#         ),
#         thickness = 15,
#     ),
#     hovertemplate = (
#         "<b>%{y} — %{x}</b><br>"
#         "Flights on ground: %{z}<extra></extra>"
#     ),
#     text          = grid_trim.values.T,
#     texttemplate  = "%{text}",
#     textfont      = dict(size=11),
# ))

# heatmap_fig.update_layout(
#     height        = 320,
#     xaxis         = dict(title="Time of Day", tickangle=-45, side="bottom"),
#     yaxis         = dict(title="Day of Week"),
#     plot_bgcolor  = "#FFFFFF",
#     paper_bgcolor = "#FFFFFF",
#     margin        = dict(l=80, r=40, t=20, b=80),
# )

# st.plotly_chart(heatmap_fig, use_container_width=True)

# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 2 — Daily Peak Bar Chart
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 📊 Daily Peak — Flights on Ground")
# st.caption("Peak number of flights simultaneously on ground per day.")

# peak_data = {
#     FREQ_DAY_MAP[d][:3]: int(day_counts[d].max())
#     for d in ["1","2","3","4","5","6","7"]
# }
# peak_df      = pd.DataFrame({
#     "Day" : list(peak_data.keys()),
#     "Peak": list(peak_data.values()),
# })
# overall_peak = max(peak_data.values()) if peak_data else 0

# bar_fig = go.Figure(go.Bar(
#     x             = peak_df["Day"],
#     y             = peak_df["Peak"],
#     marker_color  = [
#         "#7F1D1D" if v == overall_peak and v > 0 else "#EF4444"
#         for v in peak_df["Peak"]
#     ],
#     text          = peak_df["Peak"],
#     textposition  = "outside",
#     textfont      = dict(size=13, color="#7F1D1D"),
#     hovertemplate = "<b>%{x}</b><br>Peak: %{y} flights<extra></extra>",
# ))

# if overall_peak > 0:
#     busiest_day = peak_df[peak_df["Peak"] == overall_peak]["Day"].values[0]
#     bar_fig.add_annotation(
#         x           = busiest_day,
#         y           = overall_peak,
#         text        = f"<b>Busiest: {overall_peak}</b>",
#         showarrow   = True,
#         arrowhead   = 2,
#         arrowcolor  = "#7F1D1D",
#         font        = dict(color="#7F1D1D", size=12),
#         bgcolor     = "white",
#         bordercolor = "#7F1D1D",
#         borderwidth = 1,
#         ax          = 0,
#         ay          = -40,
#     )

# bar_fig.update_layout(
#     height        = 320,
#     xaxis         = dict(title="Day of Week"),
#     yaxis         = dict(
#         title     = "Peak Flights on Ground",
#         dtick     = 1,
#         showgrid  = True,
#         gridcolor = "#EEEEEE",
#     ),
#     plot_bgcolor  = "#FAFAFA",
#     paper_bgcolor = "#FFFFFF",
#     margin        = dict(l=60, r=20, t=60, b=60),
# )

# st.plotly_chart(bar_fig, use_container_width=True)

# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 3 — Line Chart All Days
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 📈 AOG Curve — All Days Overlaid")
# st.caption(
#     "One line per day. Shows when each day peaks — "
#     "useful for spotting consistent patterns across the week."
# )

# # COLORS = [
# #     "#7F1D1D", "#B91C1C", "#EF4444",
# #     "#F97316", "#FB923C", "#FCA5A5", "#FEE2E2"
# # ]

# COLORS = [
#     "#1F77B4",  # Blue
#     "#FF7F0E",  # Orange
#     "#2CA02C",  # Green
#     "#D62728",  # Red
#     "#9467BD",  # Purple
#     "#8C564B",  # Brown
#     "#17BECF"   # Cyan
# ]

# line_fig    = go.Figure()
# active_time_indices = []

# for i, day in enumerate(["1","2","3","4","5","6","7"]):
#     day_name = FREQ_DAY_MAP[day]
#     vals     = day_data[day]
#     color    = COLORS[i % len(COLORS)]

#     if max(vals) == 0:
#         continue

#     # Track active time indices
#     for j, v in enumerate(vals):
#         if v > 0:
#             active_time_indices.append(j)

#     line_fig.add_trace(go.Scatter(
#         x             = time_labels,
#         y             = vals,
#         mode          = "lines",
#         name          = day_name,
#         line          = dict(color=color, width=2),
#         hovertemplate = f"<b>{day_name}</b> — %{{x}}<br>Flights: %{{y}}<extra></extra>",
#     ))

#     # Peak label
#     peak_val = max(vals)
#     peak_idx = vals.index(peak_val)
#     line_fig.add_annotation(
#         x           = time_labels[peak_idx],
#         y           = peak_val,
#         text        = f"{day_name[:3]}: {peak_val}",
#         showarrow   = False,
#         font        = dict(color=color, size=10),
#         bgcolor     = "white",
#         bordercolor = color,
#         borderwidth = 1,
#         yshift      = 14,
#     )

# # X axis range — active hours only
# if active_time_indices:
#     x_min = time_labels[max(0, min(active_time_indices) - 1)]
#     x_max = time_labels[min(n_buckets - 1, max(active_time_indices) + 1)]
# else:
#     x_min = time_labels[0]
#     x_max = time_labels[-1]

# line_fig.update_layout(
#     height        = 380,
#     xaxis         = dict(
#         title     = "Time of Day",
#         tickangle = -45,
#         showgrid  = True,
#         gridcolor = "#EEEEEE",
#         range     = [x_min, x_max],
#     ),
#     yaxis         = dict(
#         title     = "Flights on Ground",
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
#     margin        = dict(l=60, r=20, t=60, b=80),
#     hovermode     = "x unified",
# )

# st.plotly_chart(line_fig, use_container_width=True)

# # ── Weekly grid table ──────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### 📋 Weekly AOG Grid")
# st.caption(f"Flights on ground per {selected_label} interval per day.")

# def _style_grid(val):
#     if val == 0:
#         return "color: #CCCCCC;"
#     elif val >= max_val:
#         return "background-color: #7F1D1D; color: white; font-weight: bold;"
#     elif val >= max_val * 0.75:
#         return "background-color: #B91C1C; color: white; font-weight: bold;"
#     elif val >= max_val * 0.50:
#         return "background-color: #EF4444; color: white;"
#     elif val >= max_val * 0.25:
#         return "background-color: #FEE2E2; color: #B91C1C;"
#     return ""

# st.dataframe(
#     grid_trim.style.map(_style_grid),
#     use_container_width=True,
#     height=400,
# )

# # ── Excel Export ───────────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### 📤 Export AOG Analysis")

# def _border():
#     thin = Side(style="thin", color="CCCCCC")
#     return Border(left=thin, right=thin, top=thin, bottom=thin)

# def _fill(hex_color):
#     return PatternFill("solid", fgColor=hex_color)

# def _font(bold=False, color="000000", size=10):
#     return Font(bold=bold, color=color, size=size)

# def build_aog_excel() -> bytes:
#     wb = Workbook()

#     # ── Sheet 1 — Weekly Grid ─────────────────────────────────────────────────
#     ws1       = wb.active
#     ws1.title = "Weekly AOG Grid"
#     ws1.sheet_view.showGridLines = False

#     # Header row
#     ws1.cell(row=1, column=1, value="Time").fill      = _fill("003580")
#     ws1.cell(row=1, column=1).font                    = _font(bold=True, color="FFFFFF")
#     ws1.cell(row=1, column=1).alignment               = Alignment(horizontal="center")
#     ws1.column_dimensions["A"].width                  = 10

#     for col_idx, name in enumerate(day_names_short, start=2):
#         cell           = ws1.cell(row=1, column=col_idx, value=name)
#         cell.fill      = _fill("003580")
#         cell.font      = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center")
#         cell.border    = _border()
#         ws1.column_dimensions[get_column_letter(col_idx)].width = 10

#     ws1.freeze_panes = "B2"

#     for row_idx, (time_label, row) in enumerate(grid_trim.iterrows(), start=2):
#         ws1.cell(row=row_idx, column=1, value=time_label).font      = _font(bold=True)
#         ws1.cell(row=row_idx, column=1).alignment                   = Alignment(horizontal="center")
#         ws1.cell(row=row_idx, column=1).border                      = _border()

#         for col_idx, val in enumerate(row.values, start=2):
#             cell           = ws1.cell(row=row_idx, column=col_idx, value=int(val))
#             cell.alignment = Alignment(horizontal="center")
#             cell.border    = _border()

#             if val == 0:
#                 cell.font = _font(color="CCCCCC")
#             elif val >= max_val:
#                 cell.fill = _fill("7F1D1D")
#                 cell.font = _font(bold=True, color="FFFFFF")
#             elif val >= max_val * 0.75:
#                 cell.fill = _fill("B91C1C")
#                 cell.font = _font(bold=True, color="FFFFFF")
#             elif val >= max_val * 0.50:
#                 cell.fill = _fill("EF4444")
#                 cell.font = _font(color="FFFFFF")
#             elif val >= max_val * 0.25:
#                 cell.fill = _fill("FEE2E2")
#                 cell.font = _font(color="B91C1C")

#     # ── Sheet 2 — Daily Peak Summary ──────────────────────────────────────────
#     ws2       = wb.create_sheet("Daily Peak Summary")
#     ws2.sheet_view.showGridLines = False

#     headers = ["Day", "Peak Flights on Ground", "Busiest Hour", "Total Flight Movements"]
#     for col_idx, h in enumerate(headers, start=1):
#         cell           = ws2.cell(row=1, column=col_idx, value=h)
#         cell.fill      = _fill("003580")
#         cell.font      = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center")
#         cell.border    = _border()
#         ws2.column_dimensions[get_column_letter(col_idx)].width = 24

#     ws2.freeze_panes = "A2"

#     for row_idx, day in enumerate(["1","2","3","4","5","6","7"], start=2):
#         day_name  = FREQ_DAY_MAP[day]
#         vals      = day_data[day]
#         peak      = max(vals)
#         peak_time = time_labels[vals.index(peak)] if peak > 0 else "—"

#         # Total movements = number of flights that operated
#         if day in available_days:
#             try:
#                 classified  = classify_flights(raw_df, station, day)
#                 total_moves = len(classified)
#             except Exception:
#                 total_moves = 0
#         else:
#             total_moves = 0

#         ws2.cell(row=row_idx, column=1, value=day_name).font      = _font(bold=True)
#         ws2.cell(row=row_idx, column=1).alignment                 = Alignment(horizontal="center")
#         ws2.cell(row=row_idx, column=1).border                    = _border()

#         peak_cell           = ws2.cell(row=row_idx, column=2, value=peak)
#         peak_cell.alignment = Alignment(horizontal="center")
#         peak_cell.border    = _border()
#         if peak == overall_peak and peak > 0:
#             peak_cell.fill = _fill("7F1D1D")
#             peak_cell.font = _font(bold=True, color="FFFFFF")

#         time_cell           = ws2.cell(row=row_idx, column=3, value=peak_time)
#         time_cell.alignment = Alignment(horizontal="center")
#         time_cell.border    = _border()

#         moves_cell           = ws2.cell(row=row_idx, column=4, value=total_moves)
#         moves_cell.alignment = Alignment(horizontal="center")
#         moves_cell.border    = _border()

#     # ── Sheet 3 — Charts as images ────────────────────────────────────────────
#     ws3       = wb.create_sheet("Charts")
#     ws3.sheet_view.showGridLines = False
#     ws3.cell(row=1, column=1, value="AOG Analysis Charts").font = _font(bold=True, size=14)

#     try:
#         # Export heatmap
#         heatmap_bytes = heatmap_fig.to_image(format="png", width=900, height=400)
#         heatmap_buf   = BytesIO(heatmap_bytes)
#         heatmap_img   = XLImage(heatmap_buf)
#         heatmap_img.anchor = "A3"
#         ws3.add_image(heatmap_img)

#         # Export bar chart
#         bar_bytes = bar_fig.to_image(format="png", width=900, height=380)
#         bar_buf   = BytesIO(bar_bytes)
#         bar_img   = XLImage(bar_buf)
#         bar_img.anchor = "A28"
#         ws3.add_image(bar_img)

#         # Export line chart
#         line_bytes = line_fig.to_image(format="png", width=900, height=420)
#         line_buf   = BytesIO(line_bytes)
#         line_img   = XLImage(line_buf)
#         line_img.anchor = "A52"
#         ws3.add_image(line_img)

#     except Exception as e:
#         ws3.cell(row=3, column=1,
#                  value=f"Chart images could not be embedded: {e}. "
#                        "Install 'kaleido' package: pip install kaleido").font = _font(color="B91C1C")

#     buffer = BytesIO()
#     wb.save(buffer)
#     buffer.seek(0)
#     return buffer.getvalue()


# st.caption(
#     "Excel export includes: "
#     "**Weekly AOG Grid** (color coded) + "
#     "**Daily Peak Summary** + "
#     "**Charts Sheet** (requires `kaleido` package for chart images)."
# )

# if st.button("🔄 Generate AOG Report", type="primary"):
#     with st.spinner("Building AOG Excel report..."):
#         excel_bytes = build_aog_excel()
#         st.download_button(
#             label     = "⬇️ Download AOG Analysis",
#             data      = excel_bytes,
#             file_name = f"AOG_Analysis_{station}_{month}.xlsx",
#             mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#         )
#         st.success("✅ AOG report ready — click Download above.")

# st.caption(
#     "💡 To export charts as images in Excel, install kaleido: "
#     "`pip install kaleido`"
# )




############### New AOG Analysis Page ###############

# """
# pages/6_AOG_Analysis.py
# Weekly AOG Analysis — flights on ground across all days.
# Heatmap + Daily Peak + Line Chart + Gantt with overlap + Excel Export.
# Overlap computation is cached to prevent freeze on day change.
# """

# import streamlit as st
# import pandas as pd
# import numpy as np
# import plotly.graph_objects as go
# from io import BytesIO
# from openpyxl import Workbook
# from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
# from openpyxl.utils import get_column_letter
# from openpyxl.drawing.image import Image as XLImage
# import sys, os

# sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# from shared.session_state import (
#     init_session_state,
#     KEY_RAW_FLIGHTS,
#     KEY_SELECTED_STATION,
#     KEY_AOG_THRESHOLD,
# )
# from shared.flight_classifier import (
#     classify_flights, get_available_days, FREQ_DAY_MAP
# )

# st.set_page_config(
#     page_title="AOG Analysis | Manpower Planner",
#     page_icon="✈️",
#     layout="wide",
# )

# init_session_state()

# st.title("📊 Weekly AOG Analysis")
# st.markdown("---")

# # ── Guards ─────────────────────────────────────────────────────────────────────
# raw_df        = st.session_state[KEY_RAW_FLIGHTS]
# station       = st.session_state[KEY_SELECTED_STATION]
# aog_threshold = st.session_state.get(KEY_AOG_THRESHOLD, 90)

# if raw_df is None:
#     st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
#     st.stop()

# if not station:
#     st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
#     st.stop()

# # Detect month
# month = "Unknown"
# for col in ["Month", "month"]:
#     if col in raw_df.columns:
#         vals = raw_df[col].dropna().astype(str).unique()
#         if len(vals) > 0:
#             month = vals[0].strip()
#         break

# st.markdown(
#     f"**Station:** `{station}` &nbsp;|&nbsp; "
#     f"**Month:** `{month}` &nbsp;|&nbsp; "
#     f"**BASE/TURN Threshold:** `{aog_threshold} mins`"
# )
# st.markdown("---")

# # ── Settings ───────────────────────────────────────────────────────────────────
# st.markdown("### ⚙️ Settings")
# interval_options = {"15 Min": 15, "30 Min": 30, "1 Hour": 60}
# selected_label   = st.select_slider(
#     "Time Interval",
#     options=list(interval_options.keys()),
#     value="1 Hour",
# )
# interval_min   = interval_options[selected_label]
# MINUTES_IN_DAY = 1440
# n_buckets      = MINUTES_IN_DAY // interval_min
# time_labels    = [
#     f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
#     for i in range(n_buckets)
# ]
# st.markdown("---")


# # ── Helpers ────────────────────────────────────────────────────────────────────
# def _build_aog_counts(classified_df: pd.DataFrame) -> np.ndarray:
#     counts = np.zeros(MINUTES_IN_DAY, dtype=int)
#     for _, row in classified_df.iterrows():
#         dept_min = row.get("dept_min")
#         arr_min  = row.get("arr_min")
#         if pd.isna(dept_min):
#             continue
#         dept_min = int(dept_min)
#         if arr_min is None or (isinstance(arr_min, float) and np.isnan(arr_min)):
#             arr_min = max(0, dept_min - 60)
#         else:
#             arr_min = int(arr_min)
#         start = max(0, arr_min)
#         end   = min(MINUTES_IN_DAY - 1, dept_min)
#         if start <= end:
#             counts[start: end + 1] += 1
#     return counts


# def _aggregate(counts: np.ndarray, interval: int) -> list[int]:
#     result = []
#     for i in range(0, MINUTES_IN_DAY, interval):
#         bucket = counts[i: i + interval]
#         result.append(int(bucket.max()) if len(bucket) > 0 else 0)
#     return result


# def _mins_to_hhmm(m: int) -> str:
#     m = int(m) % MINUTES_IN_DAY
#     return f"{m // 60:02d}:{m % 60:02d}"


# # ── Cached overlap computation ─────────────────────────────────────────────────
# @st.cache_data
# def _compute_overlaps_cached(
#     station: str,
#     day_num: str,
#     aog_thresh: int,
#     raw_df_hash: str,
# ) -> tuple:
#     """
#     Cached O(N²) overlap computation.
#     Only reruns when station/day/threshold/data changes.
#     Returns (classified_df as dict, overlap_info dict).
#     """
#     try:
#         # We pass raw_df via session state inside the function
#         # raw_df_hash is just used as a cache key
#         cl = classify_flights(
#             st.session_state[KEY_RAW_FLIGHTS],
#             station, day_num,
#             aog_threshold=aog_thresh
#         )
#     except Exception:
#         return {}, {}

#     if cl.empty:
#         return {}, {}

#     cl = cl.copy()
#     cl["_start"] = cl.apply(
#         lambda r: int(r["arr_min"]) if pd.notna(r.get("arr_min"))
#                   else int(r["dept_min"]) - 60,
#         axis=1
#     )
#     cl["_end"] = cl["dept_min"].apply(
#         lambda v: int(v) if pd.notna(v) else 0
#     )
#     cl = cl.reset_index(drop=True)

#     overlap_info = {}
#     n = len(cl)
#     for i in range(n):
#         for j in range(i + 1, n):
#             ov_s = max(cl.at[i, "_start"], cl.at[j, "_start"])
#             ov_e = min(cl.at[i, "_end"],   cl.at[j, "_end"])
#             if ov_e > ov_s:
#                 ov_m = ov_e - ov_s
#                 if i not in overlap_info: overlap_info[i] = []
#                 if j not in overlap_info: overlap_info[j] = []
#                 overlap_info[i].append((j, ov_s, ov_e, ov_m))
#                 overlap_info[j].append((i, ov_s, ov_e, ov_m))

#     return cl.to_dict("records"), overlap_info


# def _get_raw_df_hash() -> str:
#     """Simple hash of raw_df shape + columns for cache key."""
#     df = st.session_state.get(KEY_RAW_FLIGHTS)
#     if df is None:
#         return "none"
#     return f"{df.shape[0]}_{df.shape[1]}"


# # ── Build per-day data ─────────────────────────────────────────────────────────
# available_days = get_available_days(raw_df, station)
# all_classified = {}

# if not available_days:
#     st.error("No flights found for this station.")
#     st.stop()

# day_data   = {}
# day_counts = {}

# with st.spinner("Computing AOG timeline for all days..."):
#     for day in ["1", "2", "3", "4", "5", "6", "7"]:
#         if day not in available_days:
#             day_counts[day]     = np.zeros(MINUTES_IN_DAY, dtype=int)
#             day_data[day]       = [0] * n_buckets
#             all_classified[day] = pd.DataFrame()
#             continue
#         try:
#             classified          = classify_flights(
#                 raw_df, station, day, aog_threshold=aog_threshold
#             )
#             all_classified[day] = classified
#             if not classified.empty:
#                 counts          = _build_aog_counts(classified)
#                 day_counts[day] = counts
#                 day_data[day]   = _aggregate(counts, interval_min)
#             else:
#                 day_counts[day] = np.zeros(MINUTES_IN_DAY, dtype=int)
#                 day_data[day]   = [0] * n_buckets
#         except Exception as e:
#             st.warning(f"Could not compute {FREQ_DAY_MAP[day]}: {e}")
#             day_counts[day]     = np.zeros(MINUTES_IN_DAY, dtype=int)
#             day_data[day]       = [0] * n_buckets
#             all_classified[day] = pd.DataFrame()

# st.success(f"✅ Computed AOG data for **{len(available_days)}** days.")

# # ── Build weekly grid ──────────────────────────────────────────────────────────
# day_names_short = [FREQ_DAY_MAP[d][:3] for d in ["1", "2", "3", "4", "5", "6", "7"]]
# grid_data       = {"Time": time_labels}
# for d, name in zip(["1", "2", "3", "4", "5", "6", "7"], day_names_short):
#     grid_data[name] = day_data[d]

# grid_df  = pd.DataFrame(grid_data).set_index("Time")
# row_max  = grid_df.max(axis=1)
# act_idx  = [i for i, v in enumerate(row_max.values) if v > 0]
# if act_idx:
#     grid_trim = grid_df.iloc[max(0, act_idx[0] - 1): min(n_buckets - 1, act_idx[-1] + 1) + 1]
# else:
#     grid_trim = grid_df
# max_val = int(grid_df.values.max()) if grid_df.values.max() > 0 else 1


# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 1 — Heatmap
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 🌡️ Weekly AOG Heatmap")
# st.caption("Color intensity = flights on ground. Darker red = busier.")

# heatmap_fig = go.Figure(go.Heatmap(
#     z             = grid_trim.values.T,
#     x             = grid_trim.index.tolist(),
#     y             = day_names_short,
#     colorscale    = [
#         [0.0, "#FFFFFF"], [0.2, "#FEE2E2"],
#         [0.4, "#FCA5A5"], [0.6, "#EF4444"],
#         [0.8, "#B91C1C"], [1.0, "#7F1D1D"],
#     ],
#     showscale     = True,
#     colorbar      = dict(
#         title     = dict(text="Flights<br>on Ground", font=dict(size=12)),
#         thickness = 15,
#     ),
#     hovertemplate = "<b>%{y} — %{x}</b><br>Flights on ground: %{z}<extra></extra>",
#     text          = grid_trim.values.T,
#     texttemplate  = "%{text}",
#     textfont      = dict(size=11),
# ))
# heatmap_fig.update_layout(
#     height       = 320,
#     xaxis        = dict(title="Time of Day", tickangle=-45),
#     yaxis        = dict(title="Day of Week"),
#     plot_bgcolor = "#FFFFFF", paper_bgcolor="#FFFFFF",
#     margin       = dict(l=80, r=40, t=20, b=80),
# )
# st.plotly_chart(heatmap_fig, use_container_width=True)


# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 2 — Daily Peak Bar
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 📊 Daily Peak — Flights on Ground")

# peak_data    = {FREQ_DAY_MAP[d][:3]: int(day_counts[d].max()) for d in ["1", "2", "3", "4", "5", "6", "7"]}
# peak_df      = pd.DataFrame({"Day": list(peak_data.keys()), "Peak": list(peak_data.values())})
# overall_peak = max(peak_data.values()) if peak_data else 0

# bar_fig = go.Figure(go.Bar(
#     x             = peak_df["Day"],
#     y             = peak_df["Peak"],
#     marker_color  = ["#7F1D1D" if v == overall_peak and v > 0 else "#EF4444" for v in peak_df["Peak"]],
#     text          = peak_df["Peak"],
#     textposition  = "outside",
#     hovertemplate = "<b>%{x}</b><br>Peak: %{y} flights<extra></extra>",
# ))
# if overall_peak > 0:
#     busiest = peak_df[peak_df["Peak"] == overall_peak]["Day"].values[0]
#     bar_fig.add_annotation(
#         x=busiest, y=overall_peak,
#         text=f"<b>Busiest: {overall_peak}</b>",
#         showarrow=True, arrowhead=2,
#         arrowcolor="#7F1D1D", font=dict(color="#7F1D1D", size=12),
#         bgcolor="white", bordercolor="#7F1D1D", borderwidth=1,
#         ax=0, ay=-40,
#     )
# bar_fig.update_layout(
#     height       = 320,
#     xaxis        = dict(title="Day of Week"),
#     yaxis        = dict(title="Peak Flights on Ground", dtick=1, showgrid=True, gridcolor="#EEEEEE"),
#     plot_bgcolor = "#FAFAFA", paper_bgcolor="#FFFFFF",
#     margin       = dict(l=60, r=20, t=60, b=60),
# )
# st.plotly_chart(bar_fig, use_container_width=True)


# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 3 — Line Chart
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 📈 AOG Curve — All Days Overlaid")

# COLORS              = ["#7F1D1D", "#B91C1C", "#EF4444", "#F97316", "#FB923C", "#FCA5A5", "#FEE2E2"]
# line_fig            = go.Figure()
# active_time_indices = []

# for i, day in enumerate(["1", "2", "3", "4", "5", "6", "7"]):
#     vals  = day_data[day]
#     color = COLORS[i % len(COLORS)]
#     if max(vals) == 0:
#         continue
#     for j, v in enumerate(vals):
#         if v > 0:
#             active_time_indices.append(j)
#     line_fig.add_trace(go.Scatter(
#         x=time_labels, y=vals, mode="lines",
#         name=FREQ_DAY_MAP[day], line=dict(color=color, width=2),
#         hovertemplate=f"<b>{FREQ_DAY_MAP[day]}</b> — %{{x}}<br>Flights: %{{y}}<extra></extra>",
#     ))
#     peak_val = max(vals)
#     peak_idx = vals.index(peak_val)
#     line_fig.add_annotation(
#         x=time_labels[peak_idx], y=peak_val,
#         text=f"{FREQ_DAY_MAP[day][:3]}: {peak_val}",
#         showarrow=False, font=dict(color=color, size=10),
#         bgcolor="white", bordercolor=color, borderwidth=1, yshift=14,
#     )

# if active_time_indices:
#     x_min = time_labels[max(0, min(active_time_indices) - 1)]
#     x_max = time_labels[min(n_buckets - 1, max(active_time_indices) + 1)]
# else:
#     x_min, x_max = time_labels[0], time_labels[-1]

# line_fig.update_layout(
#     height       = 380,
#     xaxis        = dict(title="Time of Day", tickangle=-45, showgrid=True, gridcolor="#EEEEEE", range=[x_min, x_max]),
#     yaxis        = dict(title="Flights on Ground", dtick=1, showgrid=True, gridcolor="#EEEEEE"),
#     legend       = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
#     plot_bgcolor = "#FAFAFA", paper_bgcolor="#FFFFFF",
#     margin       = dict(l=60, r=20, t=60, b=80),
#     hovermode    = "x unified",
# )
# st.plotly_chart(line_fig, use_container_width=True)


# # ── Weekly grid table ──────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### 📋 Weekly AOG Grid")

# def _style_grid(val):
#     if val == 0:              return "color: #CCCCCC;"
#     elif val >= max_val:      return "background-color: #7F1D1D; color: white; font-weight: bold;"
#     elif val >= max_val*0.75: return "background-color: #B91C1C; color: white; font-weight: bold;"
#     elif val >= max_val*0.50: return "background-color: #EF4444; color: white;"
#     elif val >= max_val*0.25: return "background-color: #FEE2E2; color: #B91C1C;"
#     return ""

# st.dataframe(grid_trim.style.map(_style_grid), use_container_width=True, height=400)


# # ══════════════════════════════════════════════════════════════════════════════
# # GANTT SECTION
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("---")
# st.markdown("### 🗓️ Flight AOG Gantt Chart")
# st.caption(
#     "Bars = AOG window per flight. "
#     "🟠 Orange regions = overlap between flights. "
#     "Label inside orange = overlap duration in minutes."
# )

# # ── Day selector ──────────────────────────────────────────────────────────────
# gantt_day_options = [FREQ_DAY_MAP[d] for d in available_days]
# gantt_day_label   = st.selectbox("Select Day for Gantt", options=gantt_day_options)
# gantt_day_num     = [d for d in available_days if FREQ_DAY_MAP[d] == gantt_day_label][0]

# # ── Time range + toggle ───────────────────────────────────────────────────────
# gcol1, gcol2, gcol3 = st.columns(3)
# with gcol1:
#     time_from = st.number_input("From (hour)", min_value=0, max_value=23, value=0, step=1)
# with gcol2:
#     time_to   = st.number_input("To (hour)",   min_value=1, max_value=24, value=24, step=1)
# with gcol3:
#     overlap_only = st.toggle(
#         "Overlapping flights only", value=False,
#         help="Show only flights that overlap with at least one other flight."
#     )

# from_min = time_from * 60
# to_min   = time_to   * 60

# # ── Cached overlap computation ────────────────────────────────────────────────
# with st.spinner("Computing overlaps..."):
#     raw_hash             = _get_raw_df_hash()
#     cl_records, full_ov  = _compute_overlaps_cached(
#         station, gantt_day_num, aog_threshold, raw_hash
#     )

# if not cl_records:
#     st.warning("No flights for this day.")
# else:
#     full_fg = pd.DataFrame(cl_records)

#     # ── Filter by time range (fast — no recompute) ────────────────────────────
#     fg = full_fg[
#         (full_fg["_end"] >= from_min) &
#         (full_fg["_start"] <= to_min)
#     ].copy().reset_index(drop=True)

#     # Remap overlap indices to filtered set
#     kept_old_indices = list(full_fg[
#         (full_fg["_end"] >= from_min) &
#         (full_fg["_start"] <= to_min)
#     ].index)
#     old_to_new = {old: new for new, old in enumerate(kept_old_indices)}

#     overlap_info       = {}
#     overlap_flight_idx = set()

#     for old_i, ov_list in full_ov.items():
#         if old_i not in old_to_new:
#             continue
#         new_i = old_to_new[old_i]
#         for (old_j, ov_s, ov_e, ov_m) in ov_list:
#             if old_j not in old_to_new:
#                 continue
#             new_j = old_to_new[old_j]
#             if new_i not in overlap_info: overlap_info[new_i] = []
#             overlap_info[new_i].append((new_j, ov_s, ov_e, ov_m))
#             overlap_flight_idx.update([new_i, new_j])

#     # ── Apply overlap only toggle (fast — just filter) ─────────────────────────
#     if overlap_only:
#         kept  = list(overlap_flight_idx)
#         fg    = fg[fg.index.isin(kept)].copy().reset_index(drop=True)
#         old2  = {old: new for new, old in enumerate(kept)}
#         ov2   = {}
#         ov_fi = set()
#         for oi, ol in overlap_info.items():
#             if oi not in old2: continue
#             ni = old2[oi]
#             for (oj, s, e, m) in ol:
#                 if oj not in old2: continue
#                 nj = old2[oj]
#                 if ni not in ov2: ov2[ni] = []
#                 ov2[ni].append((nj, s, e, m))
#                 ov_fi.update([ni, nj])
#         overlap_info       = ov2
#         overlap_flight_idx = ov_fi
#         fg = fg.reset_index(drop=True)

#     if fg.empty:
#         st.info("No flights match the selected filters.")
#     else:
#         # Metrics
#         mc1, mc2, mc3 = st.columns(3)
#         mc1.metric("Flights in Range",    len(fg))
#         mc2.metric("Overlapping Flights", len(overlap_flight_idx))
#         mc3.metric("Overlap Pairs",       sum(len(v) for v in overlap_info.values()) // 2)

#         # Sort by start
#         fg = fg.sort_values("_start").reset_index(drop=True)

#         REF_DATE      = "2000-01-01"
#         COLOR_BASE    = "#2ECC71"
#         COLOR_TURN    = "#3498DB"
#         BAR_THICKNESS = 0.38

#         def _m2dt(m):
#             m = int(m) % MINUTES_IN_DAY
#             return f"{REF_DATE} {m//60:02d}:{m%60:02d}:00"

#         y_ticktext = [
#             f"FL{row.get('Flt Num','?')} ({row.get('Equip','')})"
#             for _, row in fg.iterrows()
#         ]

#         gantt_fig    = go.Figure()
#         traces_added = {"BASE": False, "TURN": False}

#         # ── Flight bars ───────────────────────────────────────────────────────
#         for idx, row in fg.iterrows():
#             flt_num = str(row.get("Flt Num", "?"))
#             equip   = str(row.get("Equip", ""))
#             f_type  = str(row.get("flight_type", "TURN"))
#             dest    = str(row.get("Destination Sta", ""))
#             start_m = row["_start"]
#             end_m   = row["_end"]
#             aog_m   = row.get("aog_min")
#             color   = COLOR_BASE if f_type == "BASE" else COLOR_TURN
#             y_pos   = idx
#             ov_cnt  = len(overlap_info.get(idx, []))

#             hover = (
#                 f"<b>FL{flt_num}</b><br>"
#                 f"Equip: {equip} | Type: {f_type}<br>"
#                 f"Dest: {dest}<br>"
#                 f"AOG: {int(aog_m) if pd.notna(aog_m) else '—'} min<br>"
#                 f"Window: {_mins_to_hhmm(start_m)} → {_mins_to_hhmm(end_m)}<br>"
#                 f"{'⚠️ Overlaps: ' + str(ov_cnt) + ' flight(s)' if ov_cnt > 0 else '✅ No overlaps'}"
#             )

#             gantt_fig.add_trace(go.Scatter(
#                 x=[_m2dt(start_m), _m2dt(end_m), _m2dt(end_m), _m2dt(start_m), _m2dt(start_m)],
#                 y=[y_pos-BAR_THICKNESS]*2 + [y_pos+BAR_THICKNESS]*2 + [y_pos-BAR_THICKNESS],
#                 mode="lines", fill="toself",
#                 fillcolor=color, line=dict(color=color, width=0),
#                 opacity=0.80, name=f_type,
#                 showlegend=not traces_added.get(f_type, False),
#                 hovertemplate=hover + "<extra></extra>",
#                 legendgroup=f_type,
#             ))
#             traces_added[f_type] = True

#         # ── Overlap regions ───────────────────────────────────────────────────
#         drawn_pairs = set()
#         first_ov    = True
#         for idx, ov_list in overlap_info.items():
#             for (other_idx, ov_s, ov_e, ov_m) in ov_list:
#                 pair = tuple(sorted([idx, other_idx]))
#                 if pair in drawn_pairs:
#                     continue
#                 drawn_pairs.add(pair)

#                 y1     = idx
#                 y2     = other_idx
#                 y_low  = min(y1, y2) - BAR_THICKNESS
#                 y_high = max(y1, y2) + BAR_THICKNESS
#                 y_mid  = (y1 + y2) / 2
#                 flt1   = str(fg.at[idx, "Flt Num"])
#                 flt2   = str(fg.at[other_idx, "Flt Num"])

#                 gantt_fig.add_trace(go.Scatter(
#                     x=[_m2dt(ov_s), _m2dt(ov_e), _m2dt(ov_e), _m2dt(ov_s), _m2dt(ov_s)],
#                     y=[y_low, y_low, y_high, y_high, y_low],
#                     mode="lines", fill="toself",
#                     fillcolor="rgba(255,165,0,0.35)",
#                     line=dict(color="orange", width=1.5, dash="dot"),
#                     name="Overlap",
#                     showlegend=first_ov,
#                     hovertemplate=(
#                         f"<b>⚠️ Overlap</b><br>"
#                         f"FL{flt1} ∩ FL{flt2}<br>"
#                         f"Duration: <b>{ov_m} mins</b><br>"
#                         f"{_mins_to_hhmm(ov_s)} → {_mins_to_hhmm(ov_e)}"
#                         "<extra></extra>"
#                     ),
#                     legendgroup="overlap",
#                 ))
#                 first_ov = False

#                 # Duration label inside overlap region
#                 gantt_fig.add_annotation(
#                     x=_m2dt((ov_s + ov_e) // 2), y=y_mid,
#                     text=f"<b>{ov_m}m</b>",
#                     showarrow=False,
#                     font=dict(size=9, color="#7F3F00"),
#                     bgcolor="rgba(255,200,0,0.85)",
#                     bordercolor="orange", borderwidth=1,
#                 )

#         gantt_fig.update_layout(
#             height        = max(400, len(fg) * 52 + 100),
#             xaxis         = dict(
#                 type      = "date", tickformat="%H:%M", dtick=1800000,
#                 title     = "Time of Day", showgrid=True, gridcolor="#EEEEEE",
#                 range     = [
#                     _m2dt(max(0, from_min - 15)),
#                     _m2dt(min(MINUTES_IN_DAY - 1, to_min + 15)),
#                 ],
#             ),
#             yaxis         = dict(
#                 tickmode  = "array",
#                 tickvals  = list(range(len(fg))),
#                 ticktext  = y_ticktext,
#                 autorange = "reversed",
#                 showgrid  = True, gridcolor="#EEEEEE",
#             ),
#             legend        = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
#             plot_bgcolor  = "#FAFAFA", paper_bgcolor="#FFFFFF",
#             margin        = dict(l=180, r=20, t=60, b=60),
#             hovermode     = "closest",
#         )

#         st.plotly_chart(gantt_fig, use_container_width=True)

#         # ── Overlap summary table ─────────────────────────────────────────────
#         if overlap_info:
#             st.markdown("#### 📋 Overlap Summary Table")
#             ov_rows = []
#             shown   = set()
#             for idx, ov_list in overlap_info.items():
#                 for (other_idx, ov_s, ov_e, ov_m) in ov_list:
#                     pair = tuple(sorted([idx, other_idx]))
#                     if pair in shown: continue
#                     shown.add(pair)
#                     ov_rows.append({
#                         "Flight 1"       : f"FL{fg.at[idx, 'Flt Num']}",
#                         "Flight 2"       : f"FL{fg.at[other_idx, 'Flt Num']}",
#                         "Overlap Start"  : _mins_to_hhmm(ov_s),
#                         "Overlap End"    : _mins_to_hhmm(ov_e),
#                         "Duration (mins)": ov_m,
#                     })
#             if ov_rows:
#                 st.dataframe(
#                     pd.DataFrame(ov_rows).sort_values("Duration (mins)", ascending=False),
#                     use_container_width=True, hide_index=True,
#                 )


# # ══════════════════════════════════════════════════════════════════════════════
# # EXCEL EXPORT
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("---")
# st.markdown("### 📤 Export AOG Analysis")

# def _border():
#     thin = Side(style="thin", color="CCCCCC")
#     return Border(left=thin, right=thin, top=thin, bottom=thin)

# def _fill(hex_color):  return PatternFill("solid", fgColor=hex_color)
# def _font(bold=False, color="000000", size=10): return Font(bold=bold, color=color, size=size)


# def build_aog_excel() -> bytes:
#     wb = Workbook()

#     # ── Sheet 1 — Weekly Grid ─────────────────────────────────────────────────
#     ws1       = wb.active
#     ws1.title = "Weekly AOG Grid"
#     ws1.sheet_view.showGridLines = False

#     ws1.cell(row=1, column=1, value="Time").fill      = _fill("003580")
#     ws1.cell(row=1, column=1).font                    = _font(bold=True, color="FFFFFF")
#     ws1.cell(row=1, column=1).alignment               = Alignment(horizontal="center")
#     ws1.column_dimensions["A"].width                  = 10

#     for col_idx, name in enumerate(day_names_short, start=2):
#         cell           = ws1.cell(row=1, column=col_idx, value=name)
#         cell.fill      = _fill("003580")
#         cell.font      = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center")
#         cell.border    = _border()
#         ws1.column_dimensions[get_column_letter(col_idx)].width = 10
#     ws1.freeze_panes = "B2"

#     for row_idx, (tl, row) in enumerate(grid_trim.iterrows(), start=2):
#         ws1.cell(row=row_idx, column=1, value=tl).font      = _font(bold=True)
#         ws1.cell(row=row_idx, column=1).alignment           = Alignment(horizontal="center")
#         ws1.cell(row=row_idx, column=1).border              = _border()
#         for col_idx, val in enumerate(row.values, start=2):
#             cell           = ws1.cell(row=row_idx, column=col_idx, value=int(val))
#             cell.alignment = Alignment(horizontal="center")
#             cell.border    = _border()
#             if val == 0:              cell.font = _font(color="CCCCCC")
#             elif val >= max_val:      cell.fill = _fill("7F1D1D"); cell.font = _font(bold=True, color="FFFFFF")
#             elif val >= max_val*0.75: cell.fill = _fill("B91C1C"); cell.font = _font(bold=True, color="FFFFFF")
#             elif val >= max_val*0.50: cell.fill = _fill("EF4444"); cell.font = _font(color="FFFFFF")
#             elif val >= max_val*0.25: cell.fill = _fill("FEE2E2"); cell.font = _font(color="B91C1C")

#     # ── Sheet 2 — Daily Peak Summary ──────────────────────────────────────────
#     ws2       = wb.create_sheet("Daily Peak Summary")
#     ws2.sheet_view.showGridLines = False
#     for col_idx, h in enumerate(["Day", "Peak Flights", "Busiest Hour", "Total Flights"], start=1):
#         cell           = ws2.cell(row=1, column=col_idx, value=h)
#         cell.fill      = _fill("003580")
#         cell.font      = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center")
#         cell.border    = _border()
#         ws2.column_dimensions[get_column_letter(col_idx)].width = 20

#     for row_idx, day in enumerate(["1", "2", "3", "4", "5", "6", "7"], start=2):
#         vals      = day_data[day]
#         peak      = max(vals)
#         peak_time = time_labels[vals.index(peak)] if peak > 0 else "—"
#         total_f   = len(all_classified.get(day, pd.DataFrame()))

#         ws2.cell(row=row_idx, column=1, value=FREQ_DAY_MAP[day]).font      = _font(bold=True)
#         ws2.cell(row=row_idx, column=1).alignment                          = Alignment(horizontal="center")
#         ws2.cell(row=row_idx, column=1).border                             = _border()
#         pc           = ws2.cell(row=row_idx, column=2, value=peak)
#         pc.alignment = Alignment(horizontal="center"); pc.border = _border()
#         if peak == overall_peak and peak > 0:
#             pc.fill = _fill("7F1D1D"); pc.font = _font(bold=True, color="FFFFFF")
#         tc           = ws2.cell(row=row_idx, column=3, value=peak_time)
#         tc.alignment = Alignment(horizontal="center"); tc.border = _border()
#         fc           = ws2.cell(row=row_idx, column=4, value=total_f)
#         fc.alignment = Alignment(horizontal="center"); fc.border = _border()

#     # ── Sheet 3 — Overlap Summary (all days) ──────────────────────────────────
#     ws3       = wb.create_sheet("Overlap Summary")
#     ws3.sheet_view.showGridLines = False
#     for col_idx, h in enumerate(
#         ["Day", "Flight 1", "Flight 2", "Overlap Start", "Overlap End", "Duration (mins)"],
#         start=1
#     ):
#         cell           = ws3.cell(row=1, column=col_idx, value=h)
#         cell.fill      = _fill("003580")
#         cell.font      = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center")
#         cell.border    = _border()
#         ws3.column_dimensions[get_column_letter(col_idx)].width = 18

#     row_idx = 2
#     for day in ["1", "2", "3", "4", "5", "6", "7"]:
#         cl = all_classified.get(day, pd.DataFrame())
#         if cl.empty: continue
#         cl = cl.copy()
#         cl["_start"] = cl.apply(
#             lambda r: int(r["arr_min"]) if pd.notna(r.get("arr_min"))
#                       else int(r["dept_min"]) - 60, axis=1
#         )
#         cl["_end"] = cl["dept_min"].apply(lambda v: int(v) if pd.notna(v) else 0)
#         cl = cl.reset_index(drop=True)
#         shown = set()
#         for i in range(len(cl)):
#             for j in range(i + 1, len(cl)):
#                 pair = (i, j)
#                 if pair in shown: continue
#                 shown.add(pair)
#                 ov_s = max(cl.at[i, "_start"], cl.at[j, "_start"])
#                 ov_e = min(cl.at[i, "_end"],   cl.at[j, "_end"])
#                 if ov_e <= ov_s: continue
#                 ov_m = ov_e - ov_s
#                 ws3.cell(row=row_idx, column=1, value=FREQ_DAY_MAP[day]).border = _border()
#                 ws3.cell(row=row_idx, column=2, value=f"FL{cl.at[i,'Flt Num']}").border = _border()
#                 ws3.cell(row=row_idx, column=3, value=f"FL{cl.at[j,'Flt Num']}").border = _border()
#                 ws3.cell(row=row_idx, column=4, value=_mins_to_hhmm(ov_s)).border = _border()
#                 ws3.cell(row=row_idx, column=5, value=_mins_to_hhmm(ov_e)).border = _border()
#                 dc           = ws3.cell(row=row_idx, column=6, value=ov_m)
#                 dc.alignment = Alignment(horizontal="center"); dc.border = _border()
#                 if ov_m >= 30:
#                     dc.fill = _fill("FEE2E2"); dc.font = _font(color="B91C1C", bold=True)
#                 row_idx += 1

#     # ── Sheet 4 — Analysis Charts ─────────────────────────────────────────────
#     ws4       = wb.create_sheet("Analysis Charts")
#     ws4.sheet_view.showGridLines = False
#     ws4.cell(row=1, column=1, value="AOG Analysis Charts").font = _font(bold=True, size=14)
#     try:
#         for fig, anchor in [(heatmap_fig, "A3"), (bar_fig, "A28"), (line_fig, "A52")]:
#             img        = XLImage(BytesIO(fig.to_image(format="png", width=900, height=380)))
#             img.anchor = anchor
#             ws4.add_image(img)
#     except Exception as e:
#         ws4.cell(row=3, column=1,
#             value=f"Install kaleido for chart images: pip install kaleido | {e}"
#         ).font = _font(color="B91C1C")

#     # ── Sheet 5 — Gantt Chart (separate) ──────────────────────────────────────
#     ws5       = wb.create_sheet("Gantt Chart")
#     ws5.sheet_view.showGridLines = False
#     ws5.cell(row=1, column=1,
#         value=f"AOG Gantt — {gantt_day_label} | {time_from:02d}:00 → {time_to:02d}:00"
#     ).font = _font(bold=True, size=12)
#     try:
#         if "gantt_fig" in dir() and not fg.empty:
#             h   = max(400, len(fg) * 52 + 100)
#             img = XLImage(BytesIO(gantt_fig.to_image(format="png", width=1200, height=h)))
#             img.anchor = "A3"
#             ws5.add_image(img)
#     except Exception as e:
#         ws5.cell(row=3, column=1,
#             value=f"Install kaleido for Gantt image: pip install kaleido | {e}"
#         ).font = _font(color="B91C1C")

#     buffer = BytesIO()
#     wb.save(buffer)
#     buffer.seek(0)
#     return buffer.getvalue()


# st.caption(
#     "Excel: Weekly AOG Grid + Daily Peak + Overlap Summary + "
#     "Analysis Charts + Gantt Chart. Install `kaleido` for chart images."
# )

# if st.button("🔄 Generate AOG Report", type="primary"):
#     with st.spinner("Building AOG Excel report..."):
#         try:
#             excel_bytes = build_aog_excel()
#             st.download_button(
#                 label     = "⬇️ Download AOG Analysis",
#                 data      = excel_bytes,
#                 file_name = f"AOG_Analysis_{station}_{month}.xlsx",
#                 mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#             )
#             st.success("✅ AOG report ready — click Download above.")
#         except Exception as e:
#             st.error(f"❌ Export failed: {e}")
#             st.exception(e)




############# new table version view ################################



# """
# pages/6_AOG_Analysis.py
# Weekly AOG Analysis — flights on ground across all days.
# Heatmap + Daily Peak + Line Chart + Clean Gantt + Overlap Table + Excel Export.
# """

# import streamlit as st
# import pandas as pd
# import numpy as np
# import plotly.graph_objects as go
# from io import BytesIO
# from openpyxl import Workbook
# from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
# from openpyxl.utils import get_column_letter
# from openpyxl.drawing.image import Image as XLImage
# import sys, os

# sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# from shared.session_state import (
#     init_session_state,
#     KEY_RAW_FLIGHTS,
#     KEY_SELECTED_STATION,
#     KEY_AOG_THRESHOLD,
# )
# from shared.flight_classifier import (
#     classify_flights, get_available_days, FREQ_DAY_MAP
# )

# st.set_page_config(
#     page_title="AOG Analysis | Manpower Planner",
#     page_icon="✈️",
#     layout="wide",
# )

# init_session_state()

# st.title("📊 Weekly AOG Analysis")
# st.markdown("---")

# # ── Guards ─────────────────────────────────────────────────────────────────────
# raw_df        = st.session_state[KEY_RAW_FLIGHTS]
# station       = st.session_state[KEY_SELECTED_STATION]
# aog_threshold = st.session_state.get(KEY_AOG_THRESHOLD, 90)

# if raw_df is None:
#     st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
#     st.stop()

# if not station:
#     st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
#     st.stop()

# # Detect month
# month = "Unknown"
# for col in ["Month", "month"]:
#     if col in raw_df.columns:
#         vals = raw_df[col].dropna().astype(str).unique()
#         if len(vals) > 0:
#             month = vals[0].strip()
#         break

# st.markdown(
#     f"**Station:** `{station}` &nbsp;|&nbsp; "
#     f"**Month:** `{month}` &nbsp;|&nbsp; "
#     f"**BASE/TURN Threshold:** `{aog_threshold} mins`"
# )
# st.markdown("---")

# # ── Settings ───────────────────────────────────────────────────────────────────
# st.markdown("### ⚙️ Settings")
# interval_options = {"15 Min": 15, "30 Min": 30, "1 Hour": 60}
# selected_label   = st.select_slider(
#     "Time Interval",
#     options=list(interval_options.keys()),
#     value="1 Hour",
# )
# interval_min   = interval_options[selected_label]
# MINUTES_IN_DAY = 1440
# n_buckets      = MINUTES_IN_DAY // interval_min
# time_labels    = [
#     f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
#     for i in range(n_buckets)
# ]
# st.markdown("---")


# # ── Helpers ────────────────────────────────────────────────────────────────────
# def _build_aog_counts(classified_df: pd.DataFrame) -> np.ndarray:
#     counts = np.zeros(MINUTES_IN_DAY, dtype=int)
#     for _, row in classified_df.iterrows():
#         dept_min = row.get("dept_min")
#         arr_min  = row.get("arr_min")
#         if pd.isna(dept_min):
#             continue
#         dept_min = int(dept_min)
#         if arr_min is None or (isinstance(arr_min, float) and np.isnan(arr_min)):
#             arr_min = max(0, dept_min - 60)
#         else:
#             arr_min = int(arr_min)
#         start = max(0, arr_min)
#         end   = min(MINUTES_IN_DAY - 1, dept_min)
#         if start <= end:
#             counts[start: end + 1] += 1
#     return counts


# def _aggregate(counts: np.ndarray, interval: int) -> list[int]:
#     result = []
#     for i in range(0, MINUTES_IN_DAY, interval):
#         bucket = counts[i: i + interval]
#         result.append(int(bucket.max()) if len(bucket) > 0 else 0)
#     return result


# def _mins_to_hhmm(m: int) -> str:
#     m = int(m) % MINUTES_IN_DAY
#     return f"{m // 60:02d}:{m % 60:02d}"


# # ── Cached overlap computation ─────────────────────────────────────────────────
# @st.cache_data
# def _compute_overlaps_cached(
#     station: str,
#     day_num: str,
#     aog_thresh: int,
#     raw_df_hash: str,
# ) -> tuple:
#     """
#     Cached O(N²) overlap computation.
#     Only reruns when station/day/threshold/data changes.
#     """
#     try:
#         cl = classify_flights(
#             st.session_state[KEY_RAW_FLIGHTS],
#             station, day_num,
#             aog_threshold=aog_thresh
#         )
#     except Exception:
#         return {}, {}

#     if cl.empty:
#         return {}, {}

#     cl = cl.copy()
#     cl["_start"] = cl.apply(
#         lambda r: int(r["arr_min"]) if pd.notna(r.get("arr_min"))
#                   else int(r["dept_min"]) - 60,
#         axis=1
#     )
#     cl["_end"] = cl["dept_min"].apply(
#         lambda v: int(v) if pd.notna(v) else 0
#     )
#     cl = cl.reset_index(drop=True)

#     overlap_info = {}
#     n = len(cl)
#     for i in range(n):
#         for j in range(i + 1, n):
#             ov_s = max(cl.at[i, "_start"], cl.at[j, "_start"])
#             ov_e = min(cl.at[i, "_end"],   cl.at[j, "_end"])
#             if ov_e > ov_s:
#                 ov_m = ov_e - ov_s
#                 if i not in overlap_info: overlap_info[i] = []
#                 if j not in overlap_info: overlap_info[j] = []
#                 overlap_info[i].append((j, ov_s, ov_e, ov_m))
#                 overlap_info[j].append((i, ov_s, ov_e, ov_m))

#     return cl.to_dict("records"), overlap_info


# def _get_raw_df_hash() -> str:
#     df = st.session_state.get(KEY_RAW_FLIGHTS)
#     if df is None:
#         return "none"
#     return f"{df.shape[0]}_{df.shape[1]}"


# # ── Build per-day data ─────────────────────────────────────────────────────────
# available_days = get_available_days(raw_df, station)
# all_classified = {}

# if not available_days:
#     st.error("No flights found for this station.")
#     st.stop()

# day_data   = {}
# day_counts = {}

# with st.spinner("Computing AOG timeline for all days..."):
#     for day in ["1", "2", "3", "4", "5", "6", "7"]:
#         if day not in available_days:
#             day_counts[day]     = np.zeros(MINUTES_IN_DAY, dtype=int)
#             day_data[day]       = [0] * n_buckets
#             all_classified[day] = pd.DataFrame()
#             continue
#         try:
#             classified          = classify_flights(
#                 raw_df, station, day, aog_threshold=aog_threshold
#             )
#             all_classified[day] = classified
#             if not classified.empty:
#                 counts          = _build_aog_counts(classified)
#                 day_counts[day] = counts
#                 day_data[day]   = _aggregate(counts, interval_min)
#             else:
#                 day_counts[day] = np.zeros(MINUTES_IN_DAY, dtype=int)
#                 day_data[day]   = [0] * n_buckets
#         except Exception as e:
#             st.warning(f"Could not compute {FREQ_DAY_MAP[day]}: {e}")
#             day_counts[day]     = np.zeros(MINUTES_IN_DAY, dtype=int)
#             day_data[day]       = [0] * n_buckets
#             all_classified[day] = pd.DataFrame()

# st.success(f"✅ Computed AOG data for **{len(available_days)}** days.")

# # ── Build weekly grid ──────────────────────────────────────────────────────────
# day_names_short = [FREQ_DAY_MAP[d][:3] for d in ["1", "2", "3", "4", "5", "6", "7"]]
# grid_data       = {"Time": time_labels}
# for d, name in zip(["1", "2", "3", "4", "5", "6", "7"], day_names_short):
#     grid_data[name] = day_data[d]

# grid_df  = pd.DataFrame(grid_data).set_index("Time")
# row_max  = grid_df.max(axis=1)
# act_idx  = [i for i, v in enumerate(row_max.values) if v > 0]
# if act_idx:
#     grid_trim = grid_df.iloc[max(0, act_idx[0] - 1): min(n_buckets - 1, act_idx[-1] + 1) + 1]
# else:
#     grid_trim = grid_df
# max_val = int(grid_df.values.max()) if grid_df.values.max() > 0 else 1


# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 1 — Heatmap
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 🌡️ Weekly AOG Heatmap")
# st.caption("Color intensity = flights on ground. Darker red = busier.")

# heatmap_fig = go.Figure(go.Heatmap(
#     z             = grid_trim.values.T,
#     x             = grid_trim.index.tolist(),
#     y             = day_names_short,
#     colorscale    = [
#         [0.0, "#FFFFFF"], [0.2, "#FEE2E2"],
#         [0.4, "#FCA5A5"], [0.6, "#EF4444"],
#         [0.8, "#B91C1C"], [1.0, "#7F1D1D"],
#     ],
#     showscale     = True,
#     colorbar      = dict(
#         title     = dict(text="Flights<br>on Ground", font=dict(size=12)),
#         thickness = 15,
#     ),
#     hovertemplate = "<b>%{y} — %{x}</b><br>Flights on ground: %{z}<extra></extra>",
#     text          = grid_trim.values.T,
#     texttemplate  = "%{text}",
#     textfont      = dict(size=11),
# ))
# heatmap_fig.update_layout(
#     height       = 320,
#     xaxis        = dict(title="Time of Day", tickangle=-45),
#     yaxis        = dict(title="Day of Week"),
#     plot_bgcolor = "#FFFFFF", paper_bgcolor="#FFFFFF",
#     margin       = dict(l=80, r=40, t=20, b=80),
# )
# st.plotly_chart(heatmap_fig, use_container_width=True)


# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 2 — Daily Peak Bar
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 📊 Daily Peak — Flights on Ground")

# peak_data    = {FREQ_DAY_MAP[d][:3]: int(day_counts[d].max()) for d in ["1", "2", "3", "4", "5", "6", "7"]}
# peak_df      = pd.DataFrame({"Day": list(peak_data.keys()), "Peak": list(peak_data.values())})
# overall_peak = max(peak_data.values()) if peak_data else 0

# bar_fig = go.Figure(go.Bar(
#     x             = peak_df["Day"],
#     y             = peak_df["Peak"],
#     marker_color  = ["#7F1D1D" if v == overall_peak and v > 0 else "#EF4444" for v in peak_df["Peak"]],
#     text          = peak_df["Peak"],
#     textposition  = "outside",
#     hovertemplate = "<b>%{x}</b><br>Peak: %{y} flights<extra></extra>",
# ))
# if overall_peak > 0:
#     busiest = peak_df[peak_df["Peak"] == overall_peak]["Day"].values[0]
#     bar_fig.add_annotation(
#         x=busiest, y=overall_peak,
#         text=f"<b>Busiest: {overall_peak}</b>",
#         showarrow=True, arrowhead=2,
#         arrowcolor="#7F1D1D", font=dict(color="#7F1D1D", size=12),
#         bgcolor="white", bordercolor="#7F1D1D", borderwidth=1,
#         ax=0, ay=-40,
#     )
# bar_fig.update_layout(
#     height       = 320,
#     xaxis        = dict(title="Day of Week"),
#     yaxis        = dict(title="Peak Flights on Ground", dtick=1, showgrid=True, gridcolor="#EEEEEE"),
#     plot_bgcolor = "#FAFAFA", paper_bgcolor="#FFFFFF",
#     margin       = dict(l=60, r=20, t=60, b=60),
# )
# st.plotly_chart(bar_fig, use_container_width=True)


# # ══════════════════════════════════════════════════════════════════════════════
# # CHART 3 — Line Chart
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("### 📈 AOG Curve — All Days Overlaid")

# COLORS              = ["#7F1D1D", "#B91C1C", "#EF4444", "#F97316", "#FB923C", "#FCA5A5", "#FEE2E2"]
# line_fig            = go.Figure()
# active_time_indices = []

# for i, day in enumerate(["1", "2", "3", "4", "5", "6", "7"]):
#     vals  = day_data[day]
#     color = COLORS[i % len(COLORS)]
#     if max(vals) == 0:
#         continue
#     for j, v in enumerate(vals):
#         if v > 0:
#             active_time_indices.append(j)
#     line_fig.add_trace(go.Scatter(
#         x=time_labels, y=vals, mode="lines",
#         name=FREQ_DAY_MAP[day], line=dict(color=color, width=2),
#         hovertemplate=f"<b>{FREQ_DAY_MAP[day]}</b> — %{{x}}<br>Flights: %{{y}}<extra></extra>",
#     ))
#     peak_val = max(vals)
#     peak_idx = vals.index(peak_val)
#     line_fig.add_annotation(
#         x=time_labels[peak_idx], y=peak_val,
#         text=f"{FREQ_DAY_MAP[day][:3]}: {peak_val}",
#         showarrow=False, font=dict(color=color, size=10),
#         bgcolor="white", bordercolor=color, borderwidth=1, yshift=14,
#     )

# if active_time_indices:
#     x_min = time_labels[max(0, min(active_time_indices) - 1)]
#     x_max = time_labels[min(n_buckets - 1, max(active_time_indices) + 1)]
# else:
#     x_min, x_max = time_labels[0], time_labels[-1]

# line_fig.update_layout(
#     height       = 380,
#     xaxis        = dict(title="Time of Day", tickangle=-45, showgrid=True, gridcolor="#EEEEEE", range=[x_min, x_max]),
#     yaxis        = dict(title="Flights on Ground", dtick=1, showgrid=True, gridcolor="#EEEEEE"),
#     legend       = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
#     plot_bgcolor = "#FAFAFA", paper_bgcolor="#FFFFFF",
#     margin       = dict(l=60, r=20, t=60, b=80),
#     hovermode    = "x unified",
# )
# st.plotly_chart(line_fig, use_container_width=True)


# # ── Weekly grid table ──────────────────────────────────────────────────────────
# st.markdown("---")
# st.markdown("### 📋 Weekly AOG Grid")

# def _style_grid(val):
#     if val == 0:              return "color: #CCCCCC;"
#     elif val >= max_val:      return "background-color: #7F1D1D; color: white; font-weight: bold;"
#     elif val >= max_val*0.75: return "background-color: #B91C1C; color: white; font-weight: bold;"
#     elif val >= max_val*0.50: return "background-color: #EF4444; color: white;"
#     elif val >= max_val*0.25: return "background-color: #FEE2E2; color: #B91C1C;"
#     return ""

# st.dataframe(grid_trim.style.map(_style_grid), use_container_width=True, height=400)


# # ══════════════════════════════════════════════════════════════════════════════
# # COMPREHENSIVE OVERLAP TABLE — ALL DAYS
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("---")
# st.markdown("### 🔄 Flight Overlap Analysis — All Days")
# st.caption(
#     "Shows every overlap pair across all days. "
#     "Filter by day, duration, or flight type to analyse specific scenarios."
# )

# # Build full overlap table for all days
# all_overlap_rows = []

# for day in ["1", "2", "3", "4", "5", "6", "7"]:
#     cl = all_classified.get(day, pd.DataFrame())
#     if cl.empty:
#         continue
#     cl = cl.copy()
#     cl["_start"] = cl.apply(
#         lambda r: int(r["arr_min"]) if pd.notna(r.get("arr_min"))
#                   else int(r["dept_min"]) - 60,
#         axis=1
#     )
#     cl["_end"] = cl["dept_min"].apply(lambda v: int(v) if pd.notna(v) else 0)
#     cl = cl.reset_index(drop=True)

#     shown = set()
#     for i in range(len(cl)):
#         for j in range(i + 1, len(cl)):
#             pair = (i, j)
#             if pair in shown:
#                 continue
#             shown.add(pair)
#             ov_s = max(cl.at[i, "_start"], cl.at[j, "_start"])
#             ov_e = min(cl.at[i, "_end"],   cl.at[j, "_end"])
#             if ov_e <= ov_s:
#                 continue
#             ov_m = ov_e - ov_s

#             f1_type = str(cl.at[i, "flight_type"])
#             f2_type = str(cl.at[j, "flight_type"])
#             ov_type = f"{f1_type}-{f2_type}"

#             # AOG duration for each flight
#             f1_aog = cl.at[i, "aog_min"]
#             f2_aog = cl.at[j, "aog_min"]

#             all_overlap_rows.append({
#                 "Day"               : FREQ_DAY_MAP[day],
#                 "Flight 1"          : f"FL{cl.at[i,'Flt Num']}",
#                 "F1 Equip"          : str(cl.at[i, "Equip"]),
#                 "F1 Type"           : f1_type,
#                 "F1 Dest"           : str(cl.at[i, "Destination Sta"]),
#                 "F1 AOG (mins)"     : int(f1_aog) if pd.notna(f1_aog) else 0,
#                 "F1 Window"         : f"{_mins_to_hhmm(cl.at[i,'_start'])} → {_mins_to_hhmm(cl.at[i,'_end'])}",
#                 "Flight 2"          : f"FL{cl.at[j,'Flt Num']}",
#                 "F2 Equip"          : str(cl.at[j, "Equip"]),
#                 "F2 Type"           : f2_type,
#                 "F2 Dest"           : str(cl.at[j, "Destination Sta"]),
#                 "F2 AOG (mins)"     : int(f2_aog) if pd.notna(f2_aog) else 0,
#                 "F2 Window"         : f"{_mins_to_hhmm(cl.at[j,'_start'])} → {_mins_to_hhmm(cl.at[j,'_end'])}",
#                 "Overlap Start"     : _mins_to_hhmm(ov_s),
#                 "Overlap End"       : _mins_to_hhmm(ov_e),
#                 "Overlap (mins)"    : ov_m,
#                 "Overlap Type"      : ov_type,
#             })

# if all_overlap_rows:
#     overlap_full_df = pd.DataFrame(all_overlap_rows).sort_values(
#         ["Day", "Overlap (mins)"], ascending=[True, False]
#     )

#     # Summary metrics
#     sm1, sm2, sm3, sm4 = st.columns(4)
#     sm1.metric("Total Overlap Pairs",    len(overlap_full_df))
#     sm2.metric("Max Overlap Duration",   f"{overlap_full_df['Overlap (mins)'].max()} min")
#     sm3.metric("Avg Overlap Duration",   f"{overlap_full_df['Overlap (mins)'].mean():.0f} min")
#     sm4.metric("Days with Overlaps",     overlap_full_df["Day"].nunique())

#     # Filters
#     filter_col1, filter_col2, filter_col3 = st.columns(3)

#     with filter_col1:
#         day_filter = st.multiselect(
#             "Filter by Day",
#             options=sorted(overlap_full_df["Day"].unique()),
#             default=[],
#             help="Leave empty to show all days"
#         )

#     with filter_col2:
#         type_filter = st.multiselect(
#             "Filter by Overlap Type",
#             options=sorted(overlap_full_df["Overlap Type"].unique()),
#             default=[],
#             help="BASE-BASE, BASE-TURN, TURN-TURN"
#         )

#     with filter_col3:
#         min_duration = st.number_input(
#             "Min Overlap Duration (mins)",
#             min_value=0, max_value=120, value=0, step=5,
#             help="Show only overlaps longer than this"
#         )

#     # Apply filters
#     filtered_ov = overlap_full_df.copy()
#     if day_filter:
#         filtered_ov = filtered_ov[filtered_ov["Day"].isin(day_filter)]
#     if type_filter:
#         filtered_ov = filtered_ov[filtered_ov["Overlap Type"].isin(type_filter)]
#     if min_duration > 0:
#         filtered_ov = filtered_ov[filtered_ov["Overlap (mins)"] >= min_duration]

#     st.caption(f"Showing **{len(filtered_ov)}** of **{len(overlap_full_df)}** overlap pairs.")

#     # Style table
#     def _style_overlap(row):
#         duration = row["Overlap (mins)"]
#         if duration >= 60:
#             return ["background-color: #7F1D1D; color: white;"] * len(row)
#         elif duration >= 30:
#             return ["background-color: #FEE2E2; color: #B91C1C;"] * len(row)
#         return [""] * len(row)

#     st.dataframe(
#         filtered_ov.style.apply(_style_overlap, axis=1),
#         use_container_width=True,
#         height=400,
#         hide_index=True,
#     )
#     st.caption("🔴 Red = overlap ≥ 60 mins | 🟥 Light red = overlap ≥ 30 mins")

# else:
#     st.info("No flight overlaps found for this station.")
#     overlap_full_df = pd.DataFrame()


# # ══════════════════════════════════════════════════════════════════════════════
# # CLEAN GANTT CHART
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("---")
# st.markdown("### 🗓️ Flight AOG Gantt Chart")
# st.caption("Clean view of AOG windows per flight. Use time range filter and toggle for focus.")

# # Day selector
# gantt_day_options = [FREQ_DAY_MAP[d] for d in available_days]
# gantt_day_label   = st.selectbox("Select Day for Gantt", options=gantt_day_options)
# gantt_day_num     = [d for d in available_days if FREQ_DAY_MAP[d] == gantt_day_label][0]

# # Time range + toggle
# gcol1, gcol2, gcol3 = st.columns(3)
# with gcol1:
#     time_from = st.number_input("From (hour)", min_value=0, max_value=23, value=0, step=1)
# with gcol2:
#     time_to   = st.number_input("To (hour)",   min_value=1, max_value=24, value=24, step=1)
# with gcol3:
#     overlap_only = st.toggle(
#         "Overlapping flights only", value=False,
#         help="Show only flights that overlap with at least one other flight."
#     )

# from_min = time_from * 60
# to_min   = time_to   * 60

# # Cached overlap computation
# raw_hash            = _get_raw_df_hash()
# cl_records, full_ov = _compute_overlaps_cached(
#     station, gantt_day_num, aog_threshold, raw_hash
# )

# gantt_fig = None
# fg        = pd.DataFrame()

# if not cl_records:
#     st.warning("No flights for this day.")
# else:
#     full_fg = pd.DataFrame(cl_records)

#     # Filter by time range
#     fg = full_fg[
#         (full_fg["_end"] >= from_min) &
#         (full_fg["_start"] <= to_min)
#     ].copy().reset_index(drop=True)

#     # Find overlapping flights in filtered set
#     kept_old      = list(full_fg[
#         (full_fg["_end"] >= from_min) &
#         (full_fg["_start"] <= to_min)
#     ].index)
#     old_to_new    = {old: new for new, old in enumerate(kept_old)}
#     overlap_idx   = set()
#     for old_i, ov_list in full_ov.items():
#         if old_i not in old_to_new:
#             continue
#         for (old_j, _, _, _) in ov_list:
#             if old_j in old_to_new:
#                 overlap_idx.add(old_to_new[old_i])
#                 overlap_idx.add(old_to_new[old_j])

#     # Apply toggle
#     if overlap_only:
#         fg = fg[fg.index.isin(overlap_idx)].copy().reset_index(drop=True)

#     if fg.empty:
#         st.info("No flights match the selected filters.")
#     else:
#         mc1, mc2 = st.columns(2)
#         mc1.metric("Flights in Range",    len(fg))
#         mc2.metric("Overlapping Flights", len([i for i in fg.index if i in overlap_idx]) if not overlap_only else len(fg))

#         fg = fg.sort_values("_start").reset_index(drop=True)

#         REF_DATE      = "2000-01-01"
#         COLOR_BASE    = "#2ECC71"
#         COLOR_TURN    = "#3498DB"
#         COLOR_OVERLAP = "#E74C3C"  # red outline for overlapping flights
#         BAR_THICKNESS = 0.38

#         def _m2dt(m):
#             m = int(m) % MINUTES_IN_DAY
#             return f"{REF_DATE} {m//60:02d}:{m%60:02d}:00"

#         y_ticktext = [
#             f"FL{row.get('Flt Num','?')} ({row.get('Equip','')})"
#             for _, row in fg.iterrows()
#         ]

#         gantt_fig    = go.Figure()
#         traces_added = {"BASE": False, "TURN": False}

#         for idx, row in fg.iterrows():
#             flt_num    = str(row.get("Flt Num", "?"))
#             equip      = str(row.get("Equip", ""))
#             f_type     = str(row.get("flight_type", "TURN"))
#             dest       = str(row.get("Destination Sta", ""))
#             start_m    = row["_start"]
#             end_m      = row["_end"]
#             aog_m      = row.get("aog_min")
#             color      = COLOR_BASE if f_type == "BASE" else COLOR_TURN
#             y_pos      = idx
#             has_ov     = idx in overlap_idx
#             # Red border for overlapping flights
#             line_color = COLOR_OVERLAP if has_ov else color
#             line_width = 2 if has_ov else 0

#             hover = (
#                 f"<b>FL{flt_num}</b><br>"
#                 f"Equip: {equip} | Type: {f_type}<br>"
#                 f"Dest: {dest}<br>"
#                 f"AOG: {int(aog_m) if pd.notna(aog_m) else '—'} min<br>"
#                 f"Window: {_mins_to_hhmm(start_m)} → {_mins_to_hhmm(end_m)}<br>"
#                 f"{'⚠️ Has overlapping flights' if has_ov else '✅ No overlaps'}"
#             )

#             gantt_fig.add_trace(go.Scatter(
#                 x=[_m2dt(start_m), _m2dt(end_m), _m2dt(end_m), _m2dt(start_m), _m2dt(start_m)],
#                 y=[y_pos-BAR_THICKNESS]*2 + [y_pos+BAR_THICKNESS]*2 + [y_pos-BAR_THICKNESS],
#                 mode="lines", fill="toself",
#                 fillcolor=color,
#                 line=dict(color=line_color, width=line_width),
#                 opacity=0.85, name=f_type,
#                 showlegend=not traces_added.get(f_type, False),
#                 hovertemplate=hover + "<extra></extra>",
#                 legendgroup=f_type,
#             ))
#             traces_added[f_type] = True

#         gantt_fig.update_layout(
#             height        = max(400, len(fg) * 52 + 100),
#             xaxis         = dict(
#                 type      = "date", tickformat="%H:%M", dtick=1800000,
#                 title     = "Time of Day", showgrid=True, gridcolor="#EEEEEE",
#                 range     = [
#                     _m2dt(max(0, from_min - 15)),
#                     _m2dt(min(MINUTES_IN_DAY - 1, to_min + 15)),
#                 ],
#             ),
#             yaxis         = dict(
#                 tickmode  = "array",
#                 tickvals  = list(range(len(fg))),
#                 ticktext  = y_ticktext,
#                 autorange = "reversed",
#                 showgrid  = True, gridcolor="#EEEEEE",
#             ),
#             legend        = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
#             plot_bgcolor  = "#FAFAFA", paper_bgcolor="#FFFFFF",
#             margin        = dict(l=180, r=20, t=60, b=60),
#             hovermode     = "closest",
#         )

#         st.plotly_chart(gantt_fig, use_container_width=True)
#         st.caption("🟢 Green = BASE | 🔵 Blue = TURN | Red border = has overlapping flights")


# # ══════════════════════════════════════════════════════════════════════════════
# # EXCEL EXPORT
# # ══════════════════════════════════════════════════════════════════════════════
# st.markdown("---")
# st.markdown("### 📤 Export AOG Analysis")

# def _border():
#     thin = Side(style="thin", color="CCCCCC")
#     return Border(left=thin, right=thin, top=thin, bottom=thin)

# def _fill(hex_color):  return PatternFill("solid", fgColor=hex_color)
# def _font(bold=False, color="000000", size=10): return Font(bold=bold, color=color, size=size)


# def build_aog_excel() -> bytes:
#     wb = Workbook()

#     # ── Sheet 1 — Weekly Grid ─────────────────────────────────────────────────
#     ws1       = wb.active
#     ws1.title = "Weekly AOG Grid"
#     ws1.sheet_view.showGridLines = False
#     ws1.cell(row=1, column=1, value="Time").fill      = _fill("003580")
#     ws1.cell(row=1, column=1).font                    = _font(bold=True, color="FFFFFF")
#     ws1.cell(row=1, column=1).alignment               = Alignment(horizontal="center")
#     ws1.column_dimensions["A"].width                  = 10
#     for col_idx, name in enumerate(day_names_short, start=2):
#         cell           = ws1.cell(row=1, column=col_idx, value=name)
#         cell.fill      = _fill("003580"); cell.font = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center"); cell.border = _border()
#         ws1.column_dimensions[get_column_letter(col_idx)].width = 10
#     ws1.freeze_panes = "B2"
#     for row_idx, (tl, row) in enumerate(grid_trim.iterrows(), start=2):
#         ws1.cell(row=row_idx, column=1, value=tl).font      = _font(bold=True)
#         ws1.cell(row=row_idx, column=1).alignment           = Alignment(horizontal="center")
#         ws1.cell(row=row_idx, column=1).border              = _border()
#         for col_idx, val in enumerate(row.values, start=2):
#             cell           = ws1.cell(row=row_idx, column=col_idx, value=int(val))
#             cell.alignment = Alignment(horizontal="center"); cell.border = _border()
#             if val == 0:              cell.font = _font(color="CCCCCC")
#             elif val >= max_val:      cell.fill = _fill("7F1D1D"); cell.font = _font(bold=True, color="FFFFFF")
#             elif val >= max_val*0.75: cell.fill = _fill("B91C1C"); cell.font = _font(bold=True, color="FFFFFF")
#             elif val >= max_val*0.50: cell.fill = _fill("EF4444"); cell.font = _font(color="FFFFFF")
#             elif val >= max_val*0.25: cell.fill = _fill("FEE2E2"); cell.font = _font(color="B91C1C")

#     # ── Sheet 2 — Daily Peak Summary ──────────────────────────────────────────
#     ws2       = wb.create_sheet("Daily Peak Summary")
#     ws2.sheet_view.showGridLines = False
#     for col_idx, h in enumerate(["Day", "Peak Flights", "Busiest Hour", "Total Flights"], start=1):
#         cell           = ws2.cell(row=1, column=col_idx, value=h)
#         cell.fill      = _fill("003580"); cell.font = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center"); cell.border = _border()
#         ws2.column_dimensions[get_column_letter(col_idx)].width = 20
#     for row_idx, day in enumerate(["1", "2", "3", "4", "5", "6", "7"], start=2):
#         vals      = day_data[day]; peak = max(vals)
#         peak_time = time_labels[vals.index(peak)] if peak > 0 else "—"
#         total_f   = len(all_classified.get(day, pd.DataFrame()))
#         ws2.cell(row=row_idx, column=1, value=FREQ_DAY_MAP[day]).font = _font(bold=True)
#         ws2.cell(row=row_idx, column=1).alignment = Alignment(horizontal="center")
#         ws2.cell(row=row_idx, column=1).border    = _border()
#         pc = ws2.cell(row=row_idx, column=2, value=peak)
#         pc.alignment = Alignment(horizontal="center"); pc.border = _border()
#         if peak == overall_peak and peak > 0:
#             pc.fill = _fill("7F1D1D"); pc.font = _font(bold=True, color="FFFFFF")
#         tc = ws2.cell(row=row_idx, column=3, value=peak_time)
#         tc.alignment = Alignment(horizontal="center"); tc.border = _border()
#         fc = ws2.cell(row=row_idx, column=4, value=total_f)
#         fc.alignment = Alignment(horizontal="center"); fc.border = _border()

#     # ── Sheet 3 — Full Overlap Table (filterable) ─────────────────────────────
#     ws3       = wb.create_sheet("Full Overlap Table")
#     ws3.sheet_view.showGridLines = False

#     ov_cols = [
#         "Day", "Flight 1", "F1 Equip", "F1 Type", "F1 Dest", "F1 AOG (mins)", "F1 Window",
#         "Flight 2", "F2 Equip", "F2 Type", "F2 Dest", "F2 AOG (mins)", "F2 Window",
#         "Overlap Start", "Overlap End", "Overlap (mins)", "Overlap Type",
#     ]
#     col_widths = [12, 10, 8, 8, 8, 12, 18, 10, 8, 8, 8, 12, 18, 14, 14, 14, 14]

#     for col_idx, (h, w) in enumerate(zip(ov_cols, col_widths), start=1):
#         cell           = ws3.cell(row=1, column=col_idx, value=h)
#         cell.fill      = _fill("003580"); cell.font = _font(bold=True, color="FFFFFF")
#         cell.alignment = Alignment(horizontal="center"); cell.border = _border()
#         ws3.column_dimensions[get_column_letter(col_idx)].width = w

#     ws3.freeze_panes = "A2"

#     if not overlap_full_df.empty:
#         for row_idx, row in enumerate(
#             overlap_full_df.sort_values(["Day", "Overlap (mins)"], ascending=[True, False]).itertuples(),
#             start=2
#         ):
#             ov_m = row._asdict().get("Overlap (mins)", 0)
#             for col_idx, col_name in enumerate(ov_cols, start=1):
#                 val  = row._asdict().get(col_name, "")
#                 cell = ws3.cell(row=row_idx, column=col_idx, value=val)
#                 cell.alignment = Alignment(horizontal="center")
#                 cell.border    = _border()
#                 if ov_m >= 60:
#                     cell.fill = _fill("FEE2E2"); cell.font = _font(color="7F1D1D", bold=(col_name == "Overlap (mins)"))
#                 elif ov_m >= 30:
#                     cell.fill = _fill("FFF3F3"); cell.font = _font(color="B91C1C", bold=(col_name == "Overlap (mins)"))

#     # Add AutoFilter
#     ws3.auto_filter.ref = f"A1:{get_column_letter(len(ov_cols))}1"

#     # ── Sheet 4 — Analysis Charts ─────────────────────────────────────────────
#     ws4       = wb.create_sheet("Analysis Charts")
#     ws4.sheet_view.showGridLines = False
#     ws4.cell(row=1, column=1, value="AOG Analysis Charts").font = _font(bold=True, size=14)
#     try:
#         for fig, anchor in [(heatmap_fig, "A3"), (bar_fig, "A28"), (line_fig, "A52")]:
#             img        = XLImage(BytesIO(fig.to_image(format="png", width=900, height=380)))
#             img.anchor = anchor; ws4.add_image(img)
#     except Exception as e:
#         ws4.cell(row=3, column=1,
#             value=f"Install kaleido for chart images: pip install kaleido | {e}"
#         ).font = _font(color="B91C1C")

#     # ── Sheet 5 — Gantt Chart (separate sheet) ────────────────────────────────
#     ws5       = wb.create_sheet("Gantt Chart")
#     ws5.sheet_view.showGridLines = False
#     ws5.cell(row=1, column=1,
#         value=f"AOG Gantt — {gantt_day_label} | {time_from:02d}:00 → {time_to:02d}:00"
#     ).font = _font(bold=True, size=12)
#     try:
#         if gantt_fig is not None and not fg.empty:
#             h   = max(400, len(fg) * 52 + 100)
#             img = XLImage(BytesIO(gantt_fig.to_image(format="png", width=1200, height=h)))
#             img.anchor = "A3"; ws5.add_image(img)
#     except Exception as e:
#         ws5.cell(row=3, column=1,
#             value=f"Install kaleido for Gantt image: pip install kaleido | {e}"
#         ).font = _font(color="B91C1C")

#     buffer = BytesIO(); wb.save(buffer); buffer.seek(0)
#     return buffer.getvalue()


# st.caption(
#     "Excel: Weekly AOG Grid + Daily Peak + **Full Overlap Table (filterable)** + "
#     "Analysis Charts + Gantt Chart. Install `kaleido` for chart images."
# )

# if st.button("🔄 Generate AOG Report", type="primary"):
#     with st.spinner("Building AOG Excel report..."):
#         try:
#             excel_bytes = build_aog_excel()
#             st.download_button(
#                 label     = "⬇️ Download AOG Analysis",
#                 data      = excel_bytes,
#                 file_name = f"AOG_Analysis_{station}_{month}.xlsx",
#                 mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#             )
#             st.success("✅ AOG report ready — click Download above.")
#         except Exception as e:
#             st.error(f"❌ Export failed: {e}")
#             st.exception(e)





##################### new version without filter in the web interface and excel corrected ###################




"""
pages/6_AOG_Analysis.py
Weekly AOG Analysis — flights on ground across all days.
Heatmap + Daily Peak + Line Chart + Clean Gantt + Overlap Table + Excel Export.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as XLImage
import sys, os
from shared.ui import apply_global_styles
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.session_state import (
    init_session_state,
    KEY_RAW_FLIGHTS,
    KEY_SELECTED_STATION,
    KEY_AOG_THRESHOLD,
)
from shared.flight_classifier import (
    classify_flights, get_available_days, FREQ_DAY_MAP
)

st.set_page_config(
    page_title="AOG Analysis | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)

init_session_state()
apply_global_styles()

st.title("📊 Weekly AOG Analysis")
st.markdown("---")

# ── Guards ─────────────────────────────────────────────────────────────────────
raw_df        = st.session_state[KEY_RAW_FLIGHTS]
station       = st.session_state[KEY_SELECTED_STATION]
aog_threshold = st.session_state.get(KEY_AOG_THRESHOLD, 90)

if raw_df is None:
    st.warning("⚠️ No schedule uploaded. Please go to **Upload Schedule** first.")
    st.stop()

if not station:
    st.warning("⚠️ No station selected. Please go to **Upload Schedule** first.")
    st.stop()

# Detect month
month = "Unknown"
for col in ["Month", "month"]:
    if col in raw_df.columns:
        vals = raw_df[col].dropna().astype(str).unique()
        if len(vals) > 0:
            month = vals[0].strip()
        break

st.markdown(
    f"**Station:** `{station}` &nbsp;|&nbsp; "
    f"**Month:** `{month}` &nbsp;|&nbsp; "
    f"**BASE/TURN Threshold:** `{aog_threshold} mins`"
)
st.markdown("---")

# ── Settings ───────────────────────────────────────────────────────────────────
st.markdown("### ⚙️ Settings")
interval_options = {"15 Min": 15, "30 Min": 30, "1 Hour": 60}
selected_label   = st.select_slider(
    "Time Interval",
    options=list(interval_options.keys()),
    value="1 Hour",
)
interval_min   = interval_options[selected_label]
MINUTES_IN_DAY = 1440
n_buckets      = MINUTES_IN_DAY // interval_min
time_labels    = [
    f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
    for i in range(n_buckets)
]
st.markdown("---")


# ── Helpers ────────────────────────────────────────────────────────────────────
def _build_aog_counts(classified_df: pd.DataFrame) -> np.ndarray:
    counts = np.zeros(MINUTES_IN_DAY, dtype=int)
    for _, row in classified_df.iterrows():
        dept_min = row.get("dept_min")
        arr_min  = row.get("arr_min")
        if pd.isna(dept_min):
            continue
        dept_min = int(dept_min)
        if arr_min is None or (isinstance(arr_min, float) and np.isnan(arr_min)):
            arr_min = max(0, dept_min - 60)
        else:
            arr_min = int(arr_min)
        start = max(0, arr_min)
        end   = min(MINUTES_IN_DAY - 1, dept_min)
        if start <= end:
            counts[start: end + 1] += 1
    return counts


def _aggregate(counts: np.ndarray, interval: int) -> list[int]:
    result = []
    for i in range(0, MINUTES_IN_DAY, interval):
        bucket = counts[i: i + interval]
        result.append(int(bucket.max()) if len(bucket) > 0 else 0)
    return result


def _mins_to_hhmm(m: int) -> str:
    m = int(m) % MINUTES_IN_DAY
    return f"{m // 60:02d}:{m % 60:02d}"


# ── Cached overlap computation ─────────────────────────────────────────────────
@st.cache_data
def _compute_overlaps_cached(
    station: str,
    day_num: str,
    aog_thresh: int,
    raw_df_hash: str,
) -> tuple:
    try:
        cl = classify_flights(
            st.session_state[KEY_RAW_FLIGHTS],
            station, day_num,
            aog_threshold=aog_thresh
        )
    except Exception:
        return {}, {}

    if cl.empty:
        return {}, {}

    cl = cl.copy()
    cl["_start"] = cl.apply(
        lambda r: int(r["arr_min"]) if pd.notna(r.get("arr_min"))
                  else int(r["dept_min"]) - 60,
        axis=1
    )
    cl["_end"] = cl["dept_min"].apply(
        lambda v: int(v) if pd.notna(v) else 0
    )
    cl = cl.reset_index(drop=True)

    overlap_info = {}
    n = len(cl)
    for i in range(n):
        for j in range(i + 1, n):
            ov_s = max(cl.at[i, "_start"], cl.at[j, "_start"])
            ov_e = min(cl.at[i, "_end"],   cl.at[j, "_end"])
            if ov_e > ov_s:
                ov_m = ov_e - ov_s
                if i not in overlap_info: overlap_info[i] = []
                if j not in overlap_info: overlap_info[j] = []
                overlap_info[i].append((j, ov_s, ov_e, ov_m))
                overlap_info[j].append((i, ov_s, ov_e, ov_m))

    return cl.to_dict("records"), overlap_info


def _get_raw_df_hash() -> str:
    df = st.session_state.get(KEY_RAW_FLIGHTS)
    if df is None:
        return "none"
    return f"{df.shape[0]}_{df.shape[1]}"


# ── Build per-day data ─────────────────────────────────────────────────────────
available_days = get_available_days(raw_df, station)
all_classified = {}

if not available_days:
    st.error("No flights found for this station.")
    st.stop()

day_data   = {}
day_counts = {}

with st.spinner("Computing AOG timeline for all days..."):
    for day in ["1", "2", "3", "4", "5", "6", "7"]:
        if day not in available_days:
            day_counts[day]     = np.zeros(MINUTES_IN_DAY, dtype=int)
            day_data[day]       = [0] * n_buckets
            all_classified[day] = pd.DataFrame()
            continue
        try:
            classified          = classify_flights(
                raw_df, station, day, aog_threshold=aog_threshold
            )
            all_classified[day] = classified
            if not classified.empty:
                counts          = _build_aog_counts(classified)
                day_counts[day] = counts
                day_data[day]   = _aggregate(counts, interval_min)
            else:
                day_counts[day] = np.zeros(MINUTES_IN_DAY, dtype=int)
                day_data[day]   = [0] * n_buckets
        except Exception as e:
            st.warning(f"Could not compute {FREQ_DAY_MAP[day]}: {e}")
            day_counts[day]     = np.zeros(MINUTES_IN_DAY, dtype=int)
            day_data[day]       = [0] * n_buckets
            all_classified[day] = pd.DataFrame()

st.success(f"✅ Computed AOG data for **{len(available_days)}** days.")

# ── Build weekly grid ──────────────────────────────────────────────────────────
day_names_short = [FREQ_DAY_MAP[d][:3] for d in ["1", "2", "3", "4", "5", "6", "7"]]
grid_data       = {"Time": time_labels}
for d, name in zip(["1", "2", "3", "4", "5", "6", "7"], day_names_short):
    grid_data[name] = day_data[d]

grid_df  = pd.DataFrame(grid_data).set_index("Time")
row_max  = grid_df.max(axis=1)
act_idx  = [i for i, v in enumerate(row_max.values) if v > 0]
if act_idx:
    grid_trim = grid_df.iloc[max(0, act_idx[0] - 1): min(n_buckets - 1, act_idx[-1] + 1) + 1]
else:
    grid_trim = grid_df
max_val = int(grid_df.values.max()) if grid_df.values.max() > 0 else 1


# ══════════════════════════════════════════════════════════════════════════════
# CHART 1 — Heatmap
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("### 🌡️ Weekly AOG Heatmap")
st.caption("Color intensity = flights on ground. Darker red = busier.")

heatmap_fig = go.Figure(go.Heatmap(
    z             = grid_trim.values.T,
    x             = grid_trim.index.tolist(),
    y             = day_names_short,
    colorscale    = [
        [0.0, "#FFFFFF"], [0.2, "#FEE2E2"],
        [0.4, "#FCA5A5"], [0.6, "#EF4444"],
        [0.8, "#B91C1C"], [1.0, "#7F1D1D"],
    ],
    showscale     = True,
    colorbar      = dict(
        title     = dict(text="Flights<br>on Ground", font=dict(size=12)),
        thickness = 15,
    ),
    hovertemplate = "<b>%{y} — %{x}</b><br>Flights on ground: %{z}<extra></extra>",
    text          = grid_trim.values.T,
    texttemplate  = "%{text}",
    textfont      = dict(size=11),
))
heatmap_fig.update_layout(
    height       = 320,
    xaxis        = dict(title="Time of Day", tickangle=-45),
    yaxis        = dict(title="Day of Week"),
    plot_bgcolor = "#FFFFFF", paper_bgcolor="#FFFFFF",
    margin       = dict(l=80, r=40, t=20, b=80),
)
st.plotly_chart(heatmap_fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# CHART 2 — Daily Peak Bar
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("### 📊 Daily Peak — Flights on Ground")

peak_data    = {FREQ_DAY_MAP[d][:3]: int(day_counts[d].max()) for d in ["1", "2", "3", "4", "5", "6", "7"]}
peak_df      = pd.DataFrame({"Day": list(peak_data.keys()), "Peak": list(peak_data.values())})
overall_peak = max(peak_data.values()) if peak_data else 0

bar_fig = go.Figure(go.Bar(
    x             = peak_df["Day"],
    y             = peak_df["Peak"],
    marker_color  = ["#7F1D1D" if v == overall_peak and v > 0 else "#EF4444" for v in peak_df["Peak"]],
    text          = peak_df["Peak"],
    textposition  = "outside",
    hovertemplate = "<b>%{x}</b><br>Peak: %{y} flights<extra></extra>",
))
if overall_peak > 0:
    busiest = peak_df[peak_df["Peak"] == overall_peak]["Day"].values[0]
    bar_fig.add_annotation(
        x=busiest, y=overall_peak,
        text=f"<b>Busiest: {overall_peak}</b>",
        showarrow=True, arrowhead=2,
        arrowcolor="#7F1D1D", font=dict(color="#7F1D1D", size=12),
        bgcolor="white", bordercolor="#7F1D1D", borderwidth=1,
        ax=0, ay=-40,
    )
bar_fig.update_layout(
    height       = 320,
    xaxis        = dict(title="Day of Week"),
    yaxis        = dict(title="Peak Flights on Ground", dtick=1, showgrid=True, gridcolor="#EEEEEE"),
    plot_bgcolor = "#FAFAFA", paper_bgcolor="#FFFFFF",
    margin       = dict(l=60, r=20, t=60, b=60),
)
st.plotly_chart(bar_fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# CHART 3 — Line Chart
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("### 📈 AOG Curve — All Days Overlaid")

COLORS              = ["#7F1D1D", "#B91C1C", "#EF4444", "#F97316", "#FB923C", "#FCA5A5", "#FEE2E2"]
line_fig            = go.Figure()
active_time_indices = []

for i, day in enumerate(["1", "2", "3", "4", "5", "6", "7"]):
    vals  = day_data[day]
    color = COLORS[i % len(COLORS)]
    if max(vals) == 0:
        continue
    for j, v in enumerate(vals):
        if v > 0:
            active_time_indices.append(j)
    line_fig.add_trace(go.Scatter(
        x=time_labels, y=vals, mode="lines",
        name=FREQ_DAY_MAP[day], line=dict(color=color, width=2),
        hovertemplate=f"<b>{FREQ_DAY_MAP[day]}</b> — %{{x}}<br>Flights: %{{y}}<extra></extra>",
    ))
    peak_val = max(vals)
    peak_idx = vals.index(peak_val)
    line_fig.add_annotation(
        x=time_labels[peak_idx], y=peak_val,
        text=f"{FREQ_DAY_MAP[day][:3]}: {peak_val}",
        showarrow=False, font=dict(color=color, size=10),
        bgcolor="white", bordercolor=color, borderwidth=1, yshift=14,
    )

if active_time_indices:
    x_min = time_labels[max(0, min(active_time_indices) - 1)]
    x_max = time_labels[min(n_buckets - 1, max(active_time_indices) + 1)]
else:
    x_min, x_max = time_labels[0], time_labels[-1]

line_fig.update_layout(
    height       = 380,
    xaxis        = dict(title="Time of Day", tickangle=-45, showgrid=True, gridcolor="#EEEEEE", range=[x_min, x_max]),
    yaxis        = dict(title="Flights on Ground", dtick=1, showgrid=True, gridcolor="#EEEEEE"),
    legend       = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    plot_bgcolor = "#FAFAFA", paper_bgcolor="#FFFFFF",
    margin       = dict(l=60, r=20, t=60, b=80),
    hovermode    = "x unified",
)
st.plotly_chart(line_fig, use_container_width=True)


# ── Weekly grid table ──────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("### 📋 Weekly AOG Grid")

def _style_grid(val):
    if val == 0:              return "color: #CCCCCC;"
    elif val >= max_val:      return "background-color: #7F1D1D; color: white; font-weight: bold;"
    elif val >= max_val*0.75: return "background-color: #B91C1C; color: white; font-weight: bold;"
    elif val >= max_val*0.50: return "background-color: #EF4444; color: white;"
    elif val >= max_val*0.25: return "background-color: #FEE2E2; color: #B91C1C;"
    return ""

st.dataframe(grid_trim.style.map(_style_grid), use_container_width=True, height=400)


# ══════════════════════════════════════════════════════════════════════════════
# COMPREHENSIVE OVERLAP TABLE — ALL DAYS
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("### 🔄 Flight Overlap Analysis — All Days")
st.caption(
    "Every overlap pair across all days. "
    "Export to Excel to filter by day, duration, or flight type."
)

# Build full overlap table for all days
all_overlap_rows = []

for day in ["1", "2", "3", "4", "5", "6", "7"]:
    cl = all_classified.get(day, pd.DataFrame())
    if cl.empty:
        continue
    cl = cl.copy()
    cl["_start"] = cl.apply(
        lambda r: int(r["arr_min"]) if pd.notna(r.get("arr_min"))
                  else int(r["dept_min"]) - 60,
        axis=1
    )
    cl["_end"] = cl["dept_min"].apply(lambda v: int(v) if pd.notna(v) else 0)
    cl = cl.reset_index(drop=True)

    shown = set()
    for i in range(len(cl)):
        for j in range(i + 1, len(cl)):
            pair = (i, j)
            if pair in shown:
                continue
            shown.add(pair)
            ov_s = max(cl.at[i, "_start"], cl.at[j, "_start"])
            ov_e = min(cl.at[i, "_end"],   cl.at[j, "_end"])
            if ov_e <= ov_s:
                continue
            ov_m    = ov_e - ov_s
            f1_type = str(cl.at[i, "flight_type"])
            f2_type = str(cl.at[j, "flight_type"])
            f1_aog  = cl.at[i, "aog_min"]
            f2_aog  = cl.at[j, "aog_min"]

            all_overlap_rows.append({
                "Day"            : FREQ_DAY_MAP[day],
                "Flight 1"       : f"FL{cl.at[i,'Flt Num']}",
                "F1 Equip"       : str(cl.at[i, "Equip"]),
                "F1 Type"        : f1_type,
                "F1 Dest"        : str(cl.at[i, "Destination Sta"]),
                "F1 AOG (mins)"  : int(f1_aog) if pd.notna(f1_aog) else 0,
                "F1 Window"      : f"{_mins_to_hhmm(cl.at[i,'_start'])} → {_mins_to_hhmm(cl.at[i,'_end'])}",
                "Flight 2"       : f"FL{cl.at[j,'Flt Num']}",
                "F2 Equip"       : str(cl.at[j, "Equip"]),
                "F2 Type"        : f2_type,
                "F2 Dest"        : str(cl.at[j, "Destination Sta"]),
                "F2 AOG (mins)"  : int(f2_aog) if pd.notna(f2_aog) else 0,
                "F2 Window"      : f"{_mins_to_hhmm(cl.at[j,'_start'])} → {_mins_to_hhmm(cl.at[j,'_end'])}",
                "Overlap Start"  : _mins_to_hhmm(ov_s),
                "Overlap End"    : _mins_to_hhmm(ov_e),
                "Overlap (mins)" : ov_m,
                "Overlap Type"   : f"{f1_type}-{f2_type}",
            })

if all_overlap_rows:
    overlap_full_df = pd.DataFrame(all_overlap_rows).sort_values(
        ["Day", "Overlap (mins)"], ascending=[True, False]
    ).reset_index(drop=True)

    # ── Summary metrics — 3 only ──────────────────────────────────────────────
    sm1, sm2, sm3, sm4 = st.columns(4)
    sm1.metric("Total Overlap Pairs",   len(overlap_full_df))
    sm2.metric("Max Overlap Duration",  f"{overlap_full_df['Overlap (mins)'].max()} min")
    sm3.metric("Avg Overlap Duration",  f"{overlap_full_df['Overlap (mins)'].mean():.0f} min")
    sm4.metric("Min Overlap Duration",  f"{overlap_full_df['Overlap (mins)'].min()} min")

    # ── Table — no filters, just full table ───────────────────────────────────
    def _style_overlap(row):
        duration = row["Overlap (mins)"]
        if duration >= 60:
            return ["background-color: #FEE2E2; color: #7F1D1D; font-weight: bold;"] * len(row)
        elif duration >= 30:
            return ["background-color: #FFF3F3; color: #B91C1C;"] * len(row)
        return [""] * len(row)

    st.dataframe(
        overlap_full_df.style.apply(_style_overlap, axis=1),
        use_container_width=True,
        height=450,
        hide_index=True,
    )
    st.caption("🔴 Red = overlap ≥ 60 mins | 🟥 Light red = overlap ≥ 30 mins | Export to Excel to filter")

else:
    overlap_full_df = pd.DataFrame()
    st.info("No flight overlaps found for this station.")


# ══════════════════════════════════════════════════════════════════════════════
# CLEAN GANTT CHART
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("### 🗓️ Flight AOG Gantt Chart")
st.caption("Clean view of AOG windows. Red border = flight has overlaps.")

gantt_day_options = [FREQ_DAY_MAP[d] for d in available_days]
gantt_day_label   = st.selectbox("Select Day for Gantt", options=gantt_day_options)
gantt_day_num     = [d for d in available_days if FREQ_DAY_MAP[d] == gantt_day_label][0]

gcol1, gcol2, gcol3 = st.columns(3)
with gcol1:
    time_from = st.number_input("From (hour)", min_value=0, max_value=23, value=0, step=1)
with gcol2:
    time_to   = st.number_input("To (hour)",   min_value=1, max_value=24, value=24, step=1)
with gcol3:
    overlap_only = st.toggle(
        "Overlapping flights only", value=False,
        help="Show only flights that overlap with at least one other."
    )

from_min = time_from * 60
to_min   = time_to   * 60

raw_hash            = _get_raw_df_hash()
cl_records, full_ov = _compute_overlaps_cached(
    station, gantt_day_num, aog_threshold, raw_hash
)

gantt_fig = None
fg        = pd.DataFrame()

if not cl_records:
    st.warning("No flights for this day.")
else:
    full_fg = pd.DataFrame(cl_records)

    fg = full_fg[
        (full_fg["_end"] >= from_min) &
        (full_fg["_start"] <= to_min)
    ].copy().reset_index(drop=True)

    kept_old   = list(full_fg[
        (full_fg["_end"] >= from_min) &
        (full_fg["_start"] <= to_min)
    ].index)
    old_to_new = {old: new for new, old in enumerate(kept_old)}
    overlap_idx = set()
    for old_i, ov_list in full_ov.items():
        if old_i not in old_to_new:
            continue
        for (old_j, _, _, _) in ov_list:
            if old_j in old_to_new:
                overlap_idx.add(old_to_new[old_i])
                overlap_idx.add(old_to_new[old_j])

    if overlap_only:
        fg = fg[fg.index.isin(overlap_idx)].copy().reset_index(drop=True)

    if fg.empty:
        st.info("No flights match the selected filters.")
    else:
        mc1, mc2 = st.columns(2)
        mc1.metric("Flights in Range",    len(fg))
        mc2.metric("Overlapping Flights", len([i for i in range(len(fg)) if i in overlap_idx]))

        fg = fg.sort_values("_start").reset_index(drop=True)

        REF_DATE      = "2000-01-01"
        COLOR_BASE    = "#2ECC71"
        COLOR_TURN    = "#3498DB"
        COLOR_OVERLAP = "#E74C3C"
        BAR_THICKNESS = 0.38

        def _m2dt(m):
            m = int(m) % MINUTES_IN_DAY
            return f"{REF_DATE} {m//60:02d}:{m%60:02d}:00"

        y_ticktext = [
            f"FL{row.get('Flt Num','?')} ({row.get('Equip','')})"
            for _, row in fg.iterrows()
        ]

        gantt_fig    = go.Figure()
        traces_added = {"BASE": False, "TURN": False}

        for idx, row in fg.iterrows():
            flt_num    = str(row.get("Flt Num", "?"))
            equip      = str(row.get("Equip", ""))
            f_type     = str(row.get("flight_type", "TURN"))
            dest       = str(row.get("Destination Sta", ""))
            start_m    = row["_start"]
            end_m      = row["_end"]
            aog_m      = row.get("aog_min")
            color      = COLOR_BASE if f_type == "BASE" else COLOR_TURN
            y_pos      = idx
            has_ov     = idx in overlap_idx
            line_color = COLOR_OVERLAP if has_ov else color
            line_width = 2 if has_ov else 0

            hover = (
                f"<b>FL{flt_num}</b><br>"
                f"Equip: {equip} | Type: {f_type}<br>"
                f"Dest: {dest}<br>"
                f"AOG: {int(aog_m) if pd.notna(aog_m) else '—'} min<br>"
                f"Window: {_mins_to_hhmm(start_m)} → {_mins_to_hhmm(end_m)}<br>"
                f"{'⚠️ Has overlapping flights' if has_ov else '✅ No overlaps'}"
            )

            gantt_fig.add_trace(go.Scatter(
                x=[_m2dt(start_m), _m2dt(end_m), _m2dt(end_m), _m2dt(start_m), _m2dt(start_m)],
                y=[y_pos-BAR_THICKNESS]*2 + [y_pos+BAR_THICKNESS]*2 + [y_pos-BAR_THICKNESS],
                mode="lines", fill="toself",
                fillcolor=color,
                line=dict(color=line_color, width=line_width),
                opacity=0.85, name=f_type,
                showlegend=not traces_added.get(f_type, False),
                hovertemplate=hover + "<extra></extra>",
                legendgroup=f_type,
            ))
            traces_added[f_type] = True

        gantt_fig.update_layout(
            height        = max(400, len(fg) * 52 + 100),
            xaxis         = dict(
                type      = "date", tickformat="%H:%M", dtick=1800000,
                title     = "Time of Day", showgrid=True, gridcolor="#EEEEEE",
                range     = [
                    _m2dt(max(0, from_min - 15)),
                    _m2dt(min(MINUTES_IN_DAY - 1, to_min + 15)),
                ],
            ),
            yaxis         = dict(
                tickmode  = "array",
                tickvals  = list(range(len(fg))),
                ticktext  = y_ticktext,
                autorange = "reversed",
                showgrid  = True, gridcolor="#EEEEEE",
            ),
            legend        = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            plot_bgcolor  = "#FAFAFA", paper_bgcolor="#FFFFFF",
            margin        = dict(l=180, r=20, t=60, b=60),
            hovermode     = "closest",
        )

        st.plotly_chart(gantt_fig, use_container_width=True)
        st.caption("🟢 Green = BASE | 🔵 Blue = TURN | Red border = has overlapping flights")


# ══════════════════════════════════════════════════════════════════════════════
# EXCEL EXPORT
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("### 📤 Export AOG Analysis")

def _border():
    thin = Side(style="thin", color="CCCCCC")
    return Border(left=thin, right=thin, top=thin, bottom=thin)

def _fill(hex_color):  return PatternFill("solid", fgColor=hex_color)
def _font(bold=False, color="000000", size=10): return Font(bold=bold, color=color, size=size)


def build_aog_excel() -> bytes:
    wb = Workbook()

    # ── Sheet 1 — Weekly Grid ─────────────────────────────────────────────────
    ws1       = wb.active
    ws1.title = "Weekly AOG Grid"
    ws1.sheet_view.showGridLines = False
    ws1.cell(row=1, column=1, value="Time").fill      = _fill("003580")
    ws1.cell(row=1, column=1).font                    = _font(bold=True, color="FFFFFF")
    ws1.cell(row=1, column=1).alignment               = Alignment(horizontal="center")
    ws1.column_dimensions["A"].width                  = 10
    for col_idx, name in enumerate(day_names_short, start=2):
        cell           = ws1.cell(row=1, column=col_idx, value=name)
        cell.fill      = _fill("003580"); cell.font = _font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center"); cell.border = _border()
        ws1.column_dimensions[get_column_letter(col_idx)].width = 10
    ws1.freeze_panes = "B2"
    for row_idx, (tl, row) in enumerate(grid_trim.iterrows(), start=2):
        ws1.cell(row=row_idx, column=1, value=tl).font      = _font(bold=True)
        ws1.cell(row=row_idx, column=1).alignment           = Alignment(horizontal="center")
        ws1.cell(row=row_idx, column=1).border              = _border()
        for col_idx, val in enumerate(row.values, start=2):
            cell           = ws1.cell(row=row_idx, column=col_idx, value=int(val))
            cell.alignment = Alignment(horizontal="center"); cell.border = _border()
            if val == 0:              cell.font = _font(color="CCCCCC")
            elif val >= max_val:      cell.fill = _fill("7F1D1D"); cell.font = _font(bold=True, color="FFFFFF")
            elif val >= max_val*0.75: cell.fill = _fill("B91C1C"); cell.font = _font(bold=True, color="FFFFFF")
            elif val >= max_val*0.50: cell.fill = _fill("EF4444"); cell.font = _font(color="FFFFFF")
            elif val >= max_val*0.25: cell.fill = _fill("FEE2E2"); cell.font = _font(color="B91C1C")

    # ── Sheet 2 — Daily Peak Summary ──────────────────────────────────────────
    ws2       = wb.create_sheet("Daily Peak Summary")
    ws2.sheet_view.showGridLines = False
    for col_idx, h in enumerate(["Day", "Peak Flights", "Busiest Hour", "Total Flights"], start=1):
        cell           = ws2.cell(row=1, column=col_idx, value=h)
        cell.fill      = _fill("003580"); cell.font = _font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center"); cell.border = _border()
        ws2.column_dimensions[get_column_letter(col_idx)].width = 20
    for row_idx, day in enumerate(["1", "2", "3", "4", "5", "6", "7"], start=2):
        vals      = day_data[day]; peak = max(vals)
        peak_time = time_labels[vals.index(peak)] if peak > 0 else "—"
        total_f   = len(all_classified.get(day, pd.DataFrame()))
        ws2.cell(row=row_idx, column=1, value=FREQ_DAY_MAP[day]).font = _font(bold=True)
        ws2.cell(row=row_idx, column=1).alignment = Alignment(horizontal="center")
        ws2.cell(row=row_idx, column=1).border    = _border()
        pc = ws2.cell(row=row_idx, column=2, value=peak)
        pc.alignment = Alignment(horizontal="center"); pc.border = _border()
        if peak == overall_peak and peak > 0:
            pc.fill = _fill("7F1D1D"); pc.font = _font(bold=True, color="FFFFFF")
        tc = ws2.cell(row=row_idx, column=3, value=peak_time)
        tc.alignment = Alignment(horizontal="center"); tc.border = _border()
        fc = ws2.cell(row=row_idx, column=4, value=total_f)
        fc.alignment = Alignment(horizontal="center"); fc.border = _border()

    # ── Sheet 3 — Full Overlap Table (AutoFilter) ─────────────────────────────
    ws3       = wb.create_sheet("Full Overlap Table")
    ws3.sheet_view.showGridLines = False

    ov_cols = [
        "Day", "Flight 1", "F1 Equip", "F1 Type", "F1 Dest",
        "F1 AOG (mins)", "F1 Window",
        "Flight 2", "F2 Equip", "F2 Type", "F2 Dest",
        "F2 AOG (mins)", "F2 Window",
        "Overlap Start", "Overlap End", "Overlap (mins)", "Overlap Type",
    ]
    col_widths = [12, 10, 8, 8, 8, 14, 20, 10, 8, 8, 8, 14, 20, 14, 14, 14, 14]

    for col_idx, (h, w) in enumerate(zip(ov_cols, col_widths), start=1):
        cell           = ws3.cell(row=1, column=col_idx, value=h)
        cell.fill      = _fill("003580"); cell.font = _font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center"); cell.border = _border()
        ws3.column_dimensions[get_column_letter(col_idx)].width = w

    ws3.freeze_panes = "A2"

    if not overlap_full_df.empty:
        sorted_ov = overlap_full_df.sort_values(
            ["Day", "Overlap (mins)"], ascending=[True, False]
        ).reset_index(drop=True)

        for row_idx, (_, df_row) in enumerate(sorted_ov.iterrows(), start=2):
            ov_m = df_row.get("Overlap (mins)", 0)
            for col_idx, col_name in enumerate(ov_cols, start=1):
                val  = df_row.get(col_name, "")
                cell = ws3.cell(row=row_idx, column=col_idx, value=val)
                cell.alignment = Alignment(horizontal="center")
                cell.border    = _border()
                if ov_m >= 60:
                    cell.fill = _fill("FEE2E2")
                    cell.font = _font(
                        color="7F1D1D",
                        bold=(col_name == "Overlap (mins)")
                    )
                elif ov_m >= 30:
                    cell.fill = _fill("FFF3F3")
                    cell.font = _font(
                        color="B91C1C",
                        bold=(col_name == "Overlap (mins)")
                    )

    # AutoFilter on all columns
    ws3.auto_filter.ref = f"A1:{get_column_letter(len(ov_cols))}1"

    # ── Sheet 4 — Analysis Charts ─────────────────────────────────────────────
    ws4       = wb.create_sheet("Analysis Charts")
    ws4.sheet_view.showGridLines = False
    ws4.cell(row=1, column=1, value="AOG Analysis Charts").font = _font(bold=True, size=14)
    try:
        for fig, anchor in [(heatmap_fig, "A3"), (bar_fig, "A28"), (line_fig, "A52")]:
            img        = XLImage(BytesIO(fig.to_image(format="png", width=900, height=380)))
            img.anchor = anchor; ws4.add_image(img)
    except Exception as e:
        ws4.cell(row=3, column=1,
            value=f"Install kaleido for chart images: pip install kaleido | {e}"
        ).font = _font(color="B91C1C")

    # ── Sheet 5 — Gantt Chart ─────────────────────────────────────────────────
    ws5       = wb.create_sheet("Gantt Chart")
    ws5.sheet_view.showGridLines = False
    ws5.cell(row=1, column=1,
        value=f"AOG Gantt — {gantt_day_label} | {time_from:02d}:00 → {time_to:02d}:00"
    ).font = _font(bold=True, size=12)
    try:
        if gantt_fig is not None and not fg.empty:
            h   = max(400, len(fg) * 52 + 100)
            img = XLImage(BytesIO(
                gantt_fig.to_image(format="png", width=1200, height=h)
            ))
            img.anchor = "A3"; ws5.add_image(img)
    except Exception as e:
        ws5.cell(row=3, column=1,
            value=f"Install kaleido for Gantt image: pip install kaleido | {e}"
        ).font = _font(color="B91C1C")

    buffer = BytesIO(); wb.save(buffer); buffer.seek(0)
    return buffer.getvalue()


st.caption(
    "Excel: Weekly AOG Grid + Daily Peak + **Full Overlap Table (AutoFilter)** + "
    "Analysis Charts + Gantt Chart. Install `kaleido` for chart images."
)

if st.button("🔄 Generate AOG Report", type="primary"):
    with st.spinner("Building AOG Excel report..."):
        try:
            excel_bytes = build_aog_excel()
            st.download_button(
                label     = "⬇️ Download AOG Analysis",
                data      = excel_bytes,
                file_name = f"AOG_Analysis_{station}_{month}.xlsx",
                mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.success("✅ AOG report ready — click Download above.")
        except Exception as e:
            st.error(f"❌ Export failed: {e}")
            st.exception(e)
