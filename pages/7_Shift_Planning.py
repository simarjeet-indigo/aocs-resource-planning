"""
pages/7_Shift_Planning.py
Shift Planning — compute minimum shifts per department to cover headcount requirement.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from shared.session_state import (
    init_session_state,
    KEY_RAW_FLIGHTS, KEY_RULES, KEY_STATIC_TASKS,
    KEY_SELECTED_STATION, KEY_SELECTED_DAY,
    KEY_EQUIPMENT_CAP, KEY_CHECKIN_VIEW_MODE,
    KEY_CHECKIN_WINDOW, KEY_CHECKIN_APPLY_CAP,
    KEY_CHECKIN_MIN_COUNTERS, KEY_CHECKIN_MAX_COUNTERS,
    KEY_CHECKIN_BUCKET_SIZE, KEY_AOG_THRESHOLD,
)
from shared.flight_classifier import classify_flights, get_available_days, FREQ_DAY_MAP
from shared.timeline import (
    build_timelines, MINUTES_IN_DAY,
    rolling_average, rolling_maximum, apply_cap, bucket_minimum,
)
from shared.checkin import build_checkin_timeline
from shared.static_helpers import build_static_timelines
from shared.exporter import _aggregate_hourly, HOUR_LABELS, DAY_NAMES

st.set_page_config(
    page_title="Shift Planning | Manpower Planner",
    page_icon="✈️",
    layout="wide",
)

init_session_state()

st.title("Shift Planning")
st.markdown("---")

# ── Guards ─────────────────────────────────────────────────────────────────────
raw_df    = st.session_state[KEY_RAW_FLIGHTS]
station   = st.session_state[KEY_SELECTED_STATION]
rules     = st.session_state[KEY_RULES]
tasks     = st.session_state[KEY_STATIC_TASKS]
equip_cap = st.session_state[KEY_EQUIPMENT_CAP]

if raw_df is None:
    st.warning("No schedule uploaded. Please go to Upload Schedule first.")
    st.stop()

if not station:
    st.warning("No station selected. Please go to Upload Schedule first.")
    st.stop()

aog_threshold = st.session_state.get(KEY_AOG_THRESHOLD, 90)
st.markdown(f"**Station:** `{station}`")
st.markdown("---")

# ── Detect month ───────────────────────────────────────────────────────────────
month = "Unknown"
for col in ["Month", "month"]:
    if col in raw_df.columns:
        vals = raw_df[col].dropna().astype(str).unique()
        if len(vals) > 0:
            month = vals[0].strip()
        break

# ── Day selector ───────────────────────────────────────────────────────────────
available_days = get_available_days(raw_df, station)
if not available_days:
    st.error("No flights found for this station.")
    st.stop()

day_options        = [FREQ_DAY_MAP[d] for d in available_days]
selected_day_label = st.selectbox("Select Day", options=day_options)
selected_day_num   = [d for d in available_days if FREQ_DAY_MAP[d] == selected_day_label][0]

st.markdown("---")

# ── Build task to department mapping ──────────────────────────────────────────
task_dept_map = {}

single_rules = rules[
    rules["Department"].astype(str).str.strip().str.lower() == "single"
].copy()

for _, row in single_rules.iterrows():
    task = str(row.get("Task Name", "")).strip()
    dept = str(row.get("Department_Group", "CS")).strip()
    if task:
        task_dept_map[task] = dept

for t in tasks:
    name = str(t.get("Task Name", "")).strip()
    dept = str(t.get("Department", "CS")).strip()
    if name:
        task_dept_map[name] = dept

task_dept_map["Check-in"] = "CS"

DEPARTMENTS = ["CS", "Ramp", "Security"]

DEPT_COLORS = {
    "CS"      : "#3498DB",
    "Ramp"    : "#2ECC71",
    "Security": "#E74C3C",
}

# ── Compute headcount for selected day ─────────────────────────────────────────
with st.spinner(f"Computing headcount for {selected_day_label}..."):
    try:
        classified = classify_flights(
            raw_df, station, selected_day_num,
            aog_threshold=aog_threshold
        )
    except Exception as e:
        st.error(f"Classification error: {e}")
        st.stop()

    # Single flight timelines
    single_tl = build_timelines(
        classified, single_rules, department_filter="Single"
    ) if not classified.empty else {}

    # Check-in timeline
    checkin_config = {
        "open_offset"  : 180,
        "close_offset" : 45,
        "traffic"      : [0.20, 0.50, 0.30],
        "proc_time_sec": 70,
        "load_factor"  : 0.85,
    }
    view_mode    = st.session_state.get(KEY_CHECKIN_VIEW_MODE, "Raw")
    window_min   = st.session_state.get(KEY_CHECKIN_WINDOW, 30)
    apply_cap_on = st.session_state.get(KEY_CHECKIN_APPLY_CAP, False)
    min_ctrs     = st.session_state.get(KEY_CHECKIN_MIN_COUNTERS, 1)
    max_ctrs     = st.session_state.get(KEY_CHECKIN_MAX_COUNTERS, 50)
    bucket_size  = st.session_state.get(KEY_CHECKIN_BUCKET_SIZE, 15)

    checkin_tl = build_checkin_timeline(
        classified_flights = classified,
        equipment_capacity = equip_cap,
        checkin_config     = checkin_config,
        equip_overrides    = {},
    ) if not classified.empty else {}

    # Apply smoothing and cap to check-in
    if "Check-in" in checkin_tl:
        raw_counts = checkin_tl["Check-in"]["counts"].copy()
        if view_mode == "Rolling Average":
            smoothed = rolling_average(raw_counts, window_min, "centered")
        elif view_mode == "Rolling Maximum":
            smoothed = rolling_maximum(raw_counts, window_min)
        elif view_mode == "Bucket Minimum":
            smoothed = bucket_minimum(raw_counts, bucket_size)
        else:
            smoothed = raw_counts.copy()
        if apply_cap_on:
            smoothed = apply_cap(smoothed, min_ctrs, max_ctrs)
        checkin_tl["Check-in"]["counts"] = smoothed

    # Static timelines
    static_tl = build_static_timelines(tasks) if tasks else {}

    # Build hourly per department
    dept_hourly = {d: np.zeros(24, dtype=int) for d in DEPARTMENTS}
    dept_tasks  = {d: {} for d in DEPARTMENTS}

    # Single flight
    for task, tdata in single_tl.items():
        dept   = task_dept_map.get(task, "CS")
        hourly = _aggregate_hourly(tdata["counts"])
        dept_tasks[dept][task]  = hourly
        dept_hourly[dept]      += np.array(hourly)

    # Check-in always CS
    for task, tdata in checkin_tl.items():
        hourly = _aggregate_hourly(tdata["counts"])
        dept_tasks["CS"][task]  = hourly
        dept_hourly["CS"]      += np.array(hourly)

    # Static
    for task, tdata in static_tl.items():
        dept   = task_dept_map.get(task, "CS")
        counts = tdata["counts"] + tdata.get(
            "spillover", np.zeros(MINUTES_IN_DAY, dtype=int)
        )
        hourly = _aggregate_hourly(counts)
        dept_tasks[dept][task]  = hourly
        dept_hourly[dept]      += np.array(hourly)


# ── Shift algorithm ────────────────────────────────────────────────────────────
def compute_shifts(requirement: np.ndarray, shift_hours: int) -> list:
    """
    Greedy minimum shift cover algorithm.
    For each hour with unmet requirement deploy a shift of that size
    running for shift_hours. Repeat until no shortfall.
    """
    remaining = requirement.copy().astype(int)
    shifts    = []

    for hour in range(24):
        if remaining[hour] <= 0:
            continue

        size     = int(remaining[hour])
        end_hour = min(hour + shift_hours, 24)

        shifts.append({
            "Shift No"  : len(shifts) + 1,
            "Start Hour": hour,
            "End Hour"  : end_hour,
            "Start"     : f"{hour:02d}:00",
            "End"       : f"{end_hour % 24:02d}:00" if end_hour < 24 else "00:00 +1",
            "Size"      : size,
            "Cumulative": 0,
        })

        remaining[hour:end_hour] -= size

    total = 0
    for s in shifts:
        total          += s["Size"]
        s["Cumulative"] = total

    return shifts


def build_deployed_array(shifts: list) -> np.ndarray:
    deployed = np.zeros(24, dtype=int)
    for s in shifts:
        deployed[s["Start Hour"]: s["End Hour"]] += s["Size"]
    return deployed


# ══════════════════════════════════════════════════════════════════════════════
# SHIFT PLANNING UI PER DEPARTMENT
# ══════════════════════════════════════════════════════════════════════════════
st.markdown(f"### Shift Planning — {selected_day_label}")
st.caption(
    "Set shift duration per department. "
    "Algorithm deploys minimum shifts to cover the hourly requirement."
)

# Shift duration inputs
dur_col1, dur_col2, dur_col3 = st.columns(3)
shift_durations = {}

with dur_col1:
    shift_durations["CS"] = st.number_input(
        "CS Shift Duration (hrs)",
        min_value=1, max_value=12, value=9, step=1,
        help="Customer Service shift length in hours"
    )
with dur_col2:
    shift_durations["Ramp"] = st.number_input(
        "Ramp Shift Duration (hrs)",
        min_value=1, max_value=12, value=8, step=1,
        help="Ramp Operations shift length in hours"
    )
with dur_col3:
    shift_durations["Security"] = st.number_input(
        "Security Shift Duration (hrs)",
        min_value=1, max_value=12, value=10, step=1,
        help="Security shift length in hours"
    )

st.markdown("---")

all_dept_shifts   = {}
all_dept_deployed = {}

for dept in DEPARTMENTS:
    requirement = dept_hourly[dept]

    if requirement.max() == 0:
        st.info(f"No headcount requirement for **{dept}** on {selected_day_label}.")
        continue

    shifts   = compute_shifts(requirement, shift_durations[dept])
    deployed = build_deployed_array(shifts)
    gap      = deployed - requirement

    all_dept_shifts[dept]   = shifts
    all_dept_deployed[dept] = deployed

    color    = DEPT_COLORS[dept]
    dept_icon = "CS" if dept == "CS" else "Ramp" if dept == "Ramp" else "Security"

    st.markdown(f"### {dept_icon} — {dept}")

    # Role breakdown
    with st.expander(f"{dept} Role Breakdown", expanded=False):
        role_rows = []
        for task, hourly in dept_tasks[dept].items():
            row = {"Role": task}
            for h, val in zip(HOUR_LABELS, hourly):
                row[h] = val if val > 0 else 0
            row["Total"] = sum(hourly)
            role_rows.append(row)
        if role_rows:
            st.dataframe(
                pd.DataFrame(role_rows).set_index("Role"),
                use_container_width=True,
            )

    # Shift table
    st.markdown("#### Shift Schedule")

    shifts_df = pd.DataFrame(shifts)[
        ["Shift No", "Start", "End", "Size", "Cumulative"]
    ]
    shifts_df.columns = [
        "Shift No", "Start", "End",
        "People Deployed", "Cumulative Total"
    ]

    def _hl_shifts(row):
        if row["Shift No"] == len(shifts):
            return ["background-color: #2c3e50; color: white; font-weight: bold;"] * len(row)
        return [""] * len(row)

    st.dataframe(
        shifts_df.style.apply(_hl_shifts, axis=1),
        use_container_width=True,
        hide_index=True,
    )

    total_deployed = shifts[-1]["Cumulative"] if shifts else 0
    st.markdown(
        f"**Total staff deployed: `{total_deployed}` people across `{len(shifts)}` shifts**"
    )

    # Chart requirement vs deployed vs gap
    hours = [f"{h:02d}:00" for h in range(24)]
    active = [i for i in range(24) if requirement[i] > 0 or deployed[i] > 0]

    if active:
        first_h      = max(0, active[0] - 1)
        last_h       = min(23, active[-1] + 1)
        hours_trim   = hours[first_h: last_h + 1]
        req_trim     = requirement[first_h: last_h + 1].tolist()
        dep_trim     = deployed[first_h: last_h + 1].tolist()
        gap_trim     = gap[first_h: last_h + 1].tolist()
    else:
        hours_trim   = hours
        req_trim     = requirement.tolist()
        dep_trim     = deployed.tolist()
        gap_trim     = gap.tolist()

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=hours_trim, y=req_trim,
        mode="lines+markers",
        name="Requirement",
        line=dict(color=color, width=2.5, dash="dot"),
        marker=dict(size=6),
    ))

    fig.add_trace(go.Scatter(
        x=hours_trim, y=dep_trim,
        mode="lines",
        name="Deployed",
        line=dict(color="#2C3E50", width=2.5),
        fill="tonexty",
        fillcolor="rgba(44,62,80,0.08)",
    ))

    gap_colors = ["#2ECC71" if v >= 0 else "#E74C3C" for v in gap_trim]

    fig.add_trace(go.Bar(
        x=hours_trim, y=gap_trim,
        name="Surplus / Deficit",
        marker_color=gap_colors,
        opacity=0.7,
        yaxis="y2",
    ))

    # # Shift start markers
    # for s in shifts:
    #     sh = s["Start Hour"]
    #     if first_h <= sh <= last_h:
    #         idx = sh - first_h
    #         if idx < len(hours_trim):
    #             fig.add_vline(
    #                 x=hours_trim[idx],
    #                 line_dash="dash",
    #                 line_color=color,
    #                 line_width=1.5,
    #                 annotation_text=f"S{s['Shift No']} +{s['Size']}",
    #                 annotation_position="top",
    #                 annotation_font=dict(size=10, color=color),
    #             )
    
    # Shift start markers — use scatter instead of vline (string x axis)
    for s in shifts:
        sh  = s["Start Hour"]
        idx = sh - first_h
        if 0 <= idx < len(hours_trim):
            # Vertical line as scatter trace
            fig.add_trace(go.Scatter(
                x=[hours_trim[idx], hours_trim[idx]],
                y=[0, max(dep_trim + req_trim) * 1.1],
                mode="lines",
                line=dict(color=color, width=1.5, dash="dash"),
                showlegend=False,
                hoverinfo="skip",
            ))
            # Annotation as separate scatter point at top
            fig.add_trace(go.Scatter(
                x=[hours_trim[idx]],
                y=[max(dep_trim + req_trim) * 1.05],
                mode="text",
                text=[f"S{s['Shift No']} +{s['Size']}"],
                textposition="top center",
                textfont=dict(size=9, color=color),
                showlegend=False,
                hoverinfo="skip",
            ))

    fig.update_layout(
        height        = 380,
        xaxis         = dict(title="Hour", tickangle=-45),
        yaxis         = dict(
            title     = "Headcount",
            showgrid  = True,
            gridcolor = "#EEEEEE",
        ),
        yaxis2        = dict(
            title      = "Surplus / Deficit",
            overlaying = "y",
            side       = "right",
            showgrid   = False,
            zeroline   = True,
            zerolinecolor = "#999999",
        ),
        legend        = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        plot_bgcolor  = "#FAFAFA",
        paper_bgcolor = "#FFFFFF",
        margin        = dict(l=60, r=60, t=60, b=60),
        hovermode     = "x unified",
        barmode       = "overlay",
    )

    st.plotly_chart(fig, use_container_width=True)

    # Gap analysis table
    with st.expander(f"{dept} Hourly Gap Analysis", expanded=False):
        gap_df = pd.DataFrame({
            "Hour"       : hours,
            "Requirement": requirement.tolist(),
            "Deployed"   : deployed.tolist(),
            "Gap"        : gap.tolist(),
        })
        gap_df = gap_df[
            (gap_df["Requirement"] > 0) | (gap_df["Deployed"] > 0)
        ].copy()

        def _hl_gap(row):
            if row["Gap"] < 0:
                return ["background-color: #FEE2E2; color: #B91C1C;"] * len(row)
            elif row["Gap"] > 0:
                return ["background-color: #D4EDDA; color: #155724;"] * len(row)
            return [""] * len(row)

        st.dataframe(
            gap_df.style.apply(_hl_gap, axis=1),
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("---")


# ══════════════════════════════════════════════════════════════════════════════
# OVERALL SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
if all_dept_shifts:
    st.markdown("### Overall Summary")

    sum_col1, sum_col2, sum_col3, sum_col4 = st.columns(4)

    total_all    = sum(
        s[-1]["Cumulative"] for s in all_dept_shifts.values() if s
    )
    total_shifts = sum(len(s) for s in all_dept_shifts.values())
    total_req    = sum(int(dept_hourly[d].max()) for d in DEPARTMENTS)

    sum_col1.metric("Total Staff Deployed", total_all)
    sum_col2.metric("Total Shifts",         total_shifts)
    sum_col3.metric("Peak Requirement",      total_req)
    sum_col4.metric("Departments Planned",   len(all_dept_shifts))

    # Combined chart
    st.markdown("#### Combined Headcount — All Departments")

    combined_req      = sum(dept_hourly[d] for d in DEPARTMENTS)
    combined_deployed = sum(
        all_dept_deployed.get(d, np.zeros(24, dtype=int))
        for d in DEPARTMENTS
    )

    active_all = [
        i for i in range(24)
        if combined_req[i] > 0 or combined_deployed[i] > 0
    ]
    if active_all:
        fh        = max(0, active_all[0] - 1)
        lh        = min(23, active_all[-1] + 1)
        hours_all = [f"{h:02d}:00" for h in range(fh, lh + 1)]
        req_all   = combined_req[fh: lh + 1].tolist()
        dep_all   = combined_deployed[fh: lh + 1].tolist()
    else:
        hours_all = [f"{h:02d}:00" for h in range(24)]
        req_all   = combined_req.tolist()
        dep_all   = combined_deployed.tolist()

    fig_all = go.Figure()
    fig_all.add_trace(go.Scatter(
        x=hours_all, y=req_all,
        mode="lines+markers", name="Total Requirement",
        line=dict(color="#E74C3C", width=2, dash="dot"),
        marker=dict(size=5),
    ))
    fig_all.add_trace(go.Scatter(
        x=hours_all, y=dep_all,
        mode="lines", name="Total Deployed",
        line=dict(color="#2C3E50", width=2.5),
        fill="tonexty", fillcolor="rgba(44,62,80,0.08)",
    ))
    fig_all.update_layout(
        height       = 320,
        xaxis        = dict(title="Hour", tickangle=-45),
        yaxis        = dict(title="Headcount", showgrid=True, gridcolor="#EEEEEE"),
        legend       = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        plot_bgcolor = "#FAFAFA", paper_bgcolor="#FFFFFF",
        margin       = dict(l=60, r=20, t=40, b=60),
        hovermode    = "x unified",
    )
    st.plotly_chart(fig_all, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# EXCEL EXPORT
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.markdown("### Export Shift Plan")


def _border():
    thin = Side(style="thin", color="CCCCCC")
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def _font(bold=False, color="000000", size=10):
    return Font(bold=bold, color=color, size=size)


DEPT_HEX = {"CS": "DBEAFE", "Ramp": "D4EDDA", "Security": "FEE2E2"}
DEPT_HDR  = {"CS": "1D4ED8", "Ramp": "155724", "Security": "7F1D1D"}


def build_shift_excel() -> bytes:
    wb    = Workbook()
    first = True

    for dept in DEPARTMENTS:
        if dept not in all_dept_shifts:
            continue

        shifts   = all_dept_shifts[dept]
        deployed = all_dept_deployed[dept]
        req      = dept_hourly[dept]
        gap      = deployed - req
        hours    = [f"{h:02d}:00" for h in range(24)]

        if first:
            ws    = wb.active
            ws.title = dept
            first = False
        else:
            ws = wb.create_sheet(title=dept)

        ws.sheet_view.showGridLines = False
        hdr_fill = _fill(DEPT_HDR[dept])
        row_fill = _fill(DEPT_HEX[dept])

        # Title
        ws.cell(
            row=1, column=1,
            value=f"{dept} Shift Plan — {station} | {selected_day_label} | {month}"
        ).font = _font(bold=True, size=13)

        # Shift table header
        ws.cell(row=3, column=1, value="Shift Schedule").font = _font(bold=True, size=11)

        shift_headers = ["Shift No", "Start", "End", "People Deployed", "Cumulative Total"]
        for col_idx, h in enumerate(shift_headers, start=1):
            cell           = ws.cell(row=4, column=col_idx, value=h)
            cell.fill      = hdr_fill
            cell.font      = _font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center")
            cell.border    = _border()
            ws.column_dimensions[get_column_letter(col_idx)].width = 18

        # Shift rows
        for row_idx, s in enumerate(shifts, start=5):
            for col_idx, val in enumerate(
                [s["Shift No"], s["Start"], s["End"], s["Size"], s["Cumulative"]],
                start=1
            ):
                cell           = ws.cell(row=row_idx, column=col_idx, value=val)
                cell.fill      = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border    = _border()
                if col_idx in [4, 5]:
                    cell.font  = _font(bold=True)

        # Hourly analysis
        analysis_row = 5 + len(shifts) + 2
        ws.cell(row=analysis_row, column=1, value="Hourly Analysis").font = _font(bold=True, size=11)

        analysis_headers = ["Hour", "Requirement", "Deployed", "Gap"]
        for col_idx, h in enumerate(analysis_headers, start=1):
            cell           = ws.cell(row=analysis_row + 1, column=col_idx, value=h)
            cell.fill      = hdr_fill
            cell.font      = _font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center")
            cell.border    = _border()
            ws.column_dimensions[get_column_letter(col_idx)].width = 14

        data_row_start = analysis_row + 2
        for h_idx, hour in enumerate(hours):
            r_val = int(req[h_idx])
            d_val = int(deployed[h_idx])
            g_val = int(gap[h_idx])
            if r_val == 0 and d_val == 0:
                continue
            data_row = data_row_start + h_idx
            for col_idx, val in enumerate([hour, r_val, d_val, g_val], start=1):
                cell           = ws.cell(row=data_row, column=col_idx, value=val)
                cell.alignment = Alignment(horizontal="center")
                cell.border    = _border()
                if col_idx == 4:
                    if g_val < 0:
                        cell.fill = _fill("FEE2E2")
                        cell.font = _font(color="7F1D1D", bold=True)
                    elif g_val > 0:
                        cell.fill = _fill("D4EDDA")
                        cell.font = _font(color="155724")

        # Role breakdown
        role_start = data_row_start + 26
        ws.cell(row=role_start, column=1, value="Role Breakdown").font = _font(bold=True, size=11)

        role_headers = ["Role"] + hours + ["Total"]
        for col_idx, h in enumerate(role_headers, start=1):
            cell           = ws.cell(row=role_start + 1, column=col_idx, value=h)
            cell.fill      = hdr_fill
            cell.font      = _font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center")
            cell.border    = _border()
            ws.column_dimensions[get_column_letter(col_idx)].width = 7
        ws.column_dimensions["A"].width = 22

        for r_idx, (task, hourly) in enumerate(
            dept_tasks[dept].items(), start=role_start + 2
        ):
            ws.cell(row=r_idx, column=1, value=task).border = _border()
            ws.cell(row=r_idx, column=1).font = _font(bold=True)
            for col_idx, val in enumerate(hourly, start=2):
                cell           = ws.cell(row=r_idx, column=col_idx, value=val if val > 0 else 0)
                cell.fill      = row_fill
                cell.alignment = Alignment(horizontal="center")
                cell.border    = _border()
            total_cell           = ws.cell(row=r_idx, column=len(hours) + 2, value=sum(hourly))
            total_cell.font      = _font(bold=True)
            total_cell.alignment = Alignment(horizontal="center")
            total_cell.border    = _border()

        ws.freeze_panes = "B2"

    if first:
        ws = wb.active
        ws.title = "No Data"
        ws.cell(row=1, column=1, value="No shift data available.")

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


if st.button("Generate Shift Plan", type="primary"):
    with st.spinner("Building shift plan Excel..."):
        try:
            excel_bytes = build_shift_excel()
            st.download_button(
                label     = "Download Shift Plan",
                data      = excel_bytes,
                file_name = f"ShiftPlan_{station}_{selected_day_label}_{month}.xlsx",
                mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            st.success("Shift plan ready — click Download above.")
        except Exception as e:
            st.error(f"Export failed: {e}")
            st.exception(e)
