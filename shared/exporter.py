# """
# exporter.py
# Builds the final multi-sheet Excel workbook.

# Sheet structure:
#   Sheet 1 : Summary  — all days, 1-hour resolution, filterable by Day
#   Sheet 2+: Per-day detail — user-chosen resolution

# Grand Total column = sum of all hourly values (total staff-hours for the day).
# """

# import numpy as np
# import pandas as pd
# from io import BytesIO
# from openpyxl import Workbook
# from openpyxl.styles import (
#     PatternFill, Font, Alignment, Border, Side
# )
# from openpyxl.utils import get_column_letter

# MINUTES_IN_DAY = 1440
# HOUR_LABELS    = [f"{h:02d}:00" for h in range(24)]

# DAY_NAMES = {
#     "1": "Monday",
#     "2": "Tuesday",
#     "3": "Wednesday",
#     "4": "Thursday",
#     "5": "Friday",
#     "6": "Saturday",
#     "7": "Sunday",
# }

# # ── Colour palette ────────────────────────────────────────────────────────────
# CLR_HEADER      = "1F3864"   # dark navy
# CLR_HEADER_FONT = "FFFFFF"
# CLR_STATIC      = "D9E1F2"   # light blue
# CLR_SINGLE      = "E2EFDA"   # light green
# CLR_MULTI       = "FFF2CC"   # light yellow
# CLR_GRANDTOTAL  = "2C3E50"   # dark
# CLR_GRANDTOTAL_FONT = "FFFFFF"
# CLR_SECTION_HDR = "BDD7EE"   # section label row
# CLR_ALT_ROW     = "F5F5F5"


# def _fill(hex_color: str) -> PatternFill:
#     return PatternFill("solid", fgColor=hex_color)


# def _font(bold=False, color="000000", size=10) -> Font:
#     return Font(bold=bold, color=color, size=size)


# def _border() -> Border:
#     thin = Side(style="thin", color="CCCCCC")
#     return Border(left=thin, right=thin, top=thin, bottom=thin)


# def _aggregate_hourly(counts: np.ndarray) -> list[int]:
#     """Aggregate 1-min array to 24 hourly peaks."""
#     result = []
#     for h in range(24):
#         start = h * 60
#         end   = start + 60
#         bucket = counts[start:end]
#         result.append(int(bucket.max()) if len(bucket) > 0 else 0)
#     return result


# def _aggregate_interval(counts: np.ndarray, interval_min: int) -> list[int]:
#     """Aggregate 1-min array to arbitrary interval peaks."""
#     result = []
#     for i in range(0, MINUTES_IN_DAY, interval_min):
#         bucket = counts[i: i + interval_min]
#         result.append(int(bucket.max()) if len(bucket) > 0 else 0)
#     return result


# # ── Data builder ──────────────────────────────────────────────────────────────

# def build_export_data(
#     all_day_timelines: dict,   # {day_num: {task: {counts, spillover}}}
#     static_timelines : dict,   # {task: {counts, spillover}}  (day-independent)
#     available_days   : list,   # ['1','2',...] days with flights
# ) -> dict:
#     """
#     Pre-compute hourly arrays for every task for every day.

#     Returns:
#     {
#       day_num: {
#         "static": { task_name: [24 hourly values] },
#         "single": { task_name: [24 hourly values] },
#         "multi" : { task_name: [24 hourly values] },   # empty for now
#       }
#     }
#     """
#     export = {}

#     for day in available_days:
#         day_tl = all_day_timelines.get(day, {})
#         export[day] = {
#             "static": {},
#             "single": {},
#             "multi" : {},
#         }

#         # Static tasks — same every day, but add overnight spillover from prev day
#         for task, tdata in static_timelines.items():
#             counts = tdata["counts"].copy()
#             # Add spillover from this day's static (prev-day spillover)
#             counts = counts + tdata.get("spillover", np.zeros(MINUTES_IN_DAY, dtype=int))
#             export[day]["static"][task] = _aggregate_hourly(counts)

#         # Single flight tasks
#         for task, tdata in day_tl.items():
#             counts = tdata["counts"].copy()
#             export[day]["single"][task] = _aggregate_hourly(counts)
            
#         multi_tl = all_day_timelines.get(day,{}).get("multi", {})
#         for task, tdata in multi_tl.items():
#             counts = tdata["counts"].copy()
#             export[day]["multi"][task] = _aggregate_hourly(counts)
            
        

#     return export


# # ── Summary sheet ─────────────────────────────────────────────────────────────

# def _write_summary_sheet(ws, export_data: dict, available_days: list):
#     """
#     Write the summary sheet — all days, 1-hour columns, filterable.

#     Layout:
#       Col A : Day
#       Col B : Allocation
#       Col C-Z: 00:00 to 23:00
#       Col AA : Grand Total
#     """
#     # ── Header row ────────────────────────────────────────────────────────────
#     headers = ["Day", "Allocation"] + HOUR_LABELS + ["Grand Total"]
#     for col_idx, h in enumerate(headers, start=1):
#         cell = ws.cell(row=1, column=col_idx, value=h)
#         cell.fill = _fill(CLR_HEADER)
#         cell.font = _font(bold=True, color=CLR_HEADER_FONT)
#         cell.alignment = Alignment(horizontal="center", vertical="center")
#         cell.border = _border()

#     # Freeze header row
#     ws.freeze_panes = "A2"

#     # Column widths
#     ws.column_dimensions["A"].width = 12
#     ws.column_dimensions["B"].width = 28
#     for col_idx in range(3, len(headers) + 1):
#         ws.column_dimensions[get_column_letter(col_idx)].width = 7

#     row_num = 2

#     for day in available_days:
#         day_name = DAY_NAMES.get(str(day), f"Day {day}")
#         day_data = export_data.get(day, {})

#         sections = [
#             ("── Static ──",  "static", CLR_STATIC),
#             ("── Single Flight ──", "single", CLR_SINGLE),
#             ("── Multi Flight ──",  "multi",  CLR_MULTI),
#         ]

#         day_grand_total = np.zeros(24, dtype=int)
#         section_rows    = []   # collect for grand total

#         for section_label, section_key, section_color in sections:
#             tasks = day_data.get(section_key, {})
#             if not tasks:
#                 continue

#             # Section header row
#             cell = ws.cell(row=row_num, column=1, value=day_name)
#             cell.font = _font(bold=True)
#             cell = ws.cell(row=row_num, column=2, value=section_label)
#             cell.fill = _fill(CLR_SECTION_HDR)
#             cell.font = _font(bold=True)
#             for col_idx in range(3, len(headers) + 1):
#                 ws.cell(row=row_num, column=col_idx).fill = _fill(CLR_SECTION_HDR)
#             row_num += 1

#             for task_name, hourly in tasks.items():
#                 grand_total = sum(hourly)
#                 day_grand_total += np.array(hourly)

#                 ws.cell(row=row_num, column=1, value=day_name)
#                 ws.cell(row=row_num, column=2, value=task_name)

#                 for col_idx, val in enumerate(hourly, start=3):
#                     cell = ws.cell(row=row_num, column=col_idx, value=val if val > 0 else 0)
#                     cell.fill = _fill(section_color)
#                     cell.alignment = Alignment(horizontal="center")
#                     cell.border = _border()

#                 gt_cell = ws.cell(row=row_num, column=len(headers), value=grand_total)
#                 gt_cell.fill   = _fill(section_color)
#                 gt_cell.font   = _font(bold=True)
#                 gt_cell.alignment = Alignment(horizontal="center")
#                 gt_cell.border = _border()

#                 ws.cell(row=row_num, column=1).border = _border()
#                 ws.cell(row=row_num, column=2).border = _border()

#                 row_num += 1

#         # Grand Total row for this day
#         cell = ws.cell(row=row_num, column=1, value=day_name)
#         cell.fill = _fill(CLR_GRANDTOTAL)
#         cell.font = _font(bold=True, color=CLR_GRANDTOTAL_FONT)

#         cell = ws.cell(row=row_num, column=2, value="Grand Total")
#         cell.fill = _fill(CLR_GRANDTOTAL)
#         cell.font = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
#         cell.border = _border()

#         for col_idx, val in enumerate(day_grand_total.tolist(), start=3):
#             c = ws.cell(row=row_num, column=col_idx, value=val if val > 0 else 0)
#             c.fill      = _fill(CLR_GRANDTOTAL)
#             c.font      = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
#             c.alignment = Alignment(horizontal="center")
#             c.border    = _border()

#         overall_total = int(day_grand_total.sum())
#         gt = ws.cell(row=row_num, column=len(headers), value=overall_total)
#         gt.fill      = _fill(CLR_GRANDTOTAL)
#         gt.font      = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
#         gt.alignment = Alignment(horizontal="center")
#         gt.border    = _border()

#         row_num += 2   # blank row between days

#     # Auto-filter on header row
#     ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"


# # ── Detail sheet ──────────────────────────────────────────────────────────────

# def _write_detail_sheet(ws, day_name: str, day_data: dict, interval_min: int):
#     """
#     Write one day's detail sheet at the chosen interval resolution.
#     Format matches the grid output: interval bands + task rows + SUM.
#     """
#     n_buckets   = MINUTES_IN_DAY // interval_min
#     time_labels = [
#         f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
#         for i in range(n_buckets)
#     ]

#     # Collect all task arrays
#     all_tasks   = {}
#     section_map = {}   # task → section key

#     for section_key in ["static", "single", "multi"]:
#         for task, hourly in day_data.get(section_key, {}).items():
#             all_tasks[task]   = hourly   # already aggregated to hours
#             section_map[task] = section_key

#     if not all_tasks:
#         ws.cell(row=1, column=1, value="No data for this day.")
#         return

#     # Recompute at interval resolution from raw (hourly is already done)
#     # For detail sheet we use the hourly data re-sampled
#     # (raw minute data not stored here, so we repeat hourly values per interval)
#     interval_per_hour = 60 // interval_min if interval_min <= 60 else 1

#     def expand_hourly(hourly_vals):
#         """Expand 24 hourly values to n_buckets by repeating each hour's value."""
#         expanded = []
#         for val in hourly_vals:
#             expanded.extend([val] * interval_per_hour)
#         return expanded[:n_buckets]

#     # ── Header ────────────────────────────────────────────────────────────────
#     col_offset = 2
#     ws.cell(row=1, column=1, value="Planning Roster").font = _font(bold=True, size=12)
#     ws.cell(row=1, column=2, value="TIME").font = _font(bold=True)

#     for i, label in enumerate(time_labels):
#         cell = ws.cell(row=1, column=col_offset + i, value=label)
#         cell.fill      = _fill(CLR_HEADER)
#         cell.font      = _font(bold=True, color=CLR_HEADER_FONT)
#         cell.alignment = Alignment(horizontal="center")
#         cell.border    = _border()

#     gt_col = col_offset + n_buckets
#     ws.cell(row=1, column=gt_col, value="Grand Total").font = _font(bold=True, color=CLR_HEADER_FONT)
#     ws.cell(row=1, column=gt_col).fill = _fill(CLR_HEADER)
#     ws.cell(row=1, column=gt_col).alignment = Alignment(horizontal="center")

#     ws.freeze_panes = "B2"
#     ws.column_dimensions["A"].width = 30
#     for i in range(n_buckets + 1):
#         ws.column_dimensions[get_column_letter(col_offset + i)].width = 6

#     row_num = 2

#     sections = [
#         ("── Static Tasks ──",     "static", CLR_STATIC),
#         ("── Single Flight ──",    "single", CLR_SINGLE),
#         ("── Multi Flight ──",     "multi",  CLR_MULTI),
#     ]

#     grand_sum = np.zeros(n_buckets, dtype=int)

#     for section_label, section_key, section_color in sections:
#         tasks_in_section = {
#             t: v for t, v in all_tasks.items()
#             if section_map.get(t) == section_key
#         }
#         if not tasks_in_section:
#             continue

#         # Section header
#         cell = ws.cell(row=row_num, column=1, value=section_label)
#         cell.fill = _fill(CLR_SECTION_HDR)
#         cell.font = _font(bold=True)
#         for i in range(n_buckets + 1):
#             ws.cell(row=row_num, column=col_offset + i).fill = _fill(CLR_SECTION_HDR)
#         row_num += 1

#         section_sum = np.zeros(n_buckets, dtype=int)

#         for task_name, hourly in tasks_in_section.items():
#             vals = expand_hourly(hourly)
#             section_sum += np.array(vals)
#             grand_sum   += np.array(vals)

#             ws.cell(row=row_num, column=1, value=task_name).border = _border()
#             for i, val in enumerate(vals):
#                 c = ws.cell(row=row_num, column=col_offset + i, value=val if val > 0 else 0)
#                 c.fill      = _fill(section_color)
#                 c.alignment = Alignment(horizontal="center")
#                 c.border    = _border()

#             gt_val = sum(vals)
#             gc = ws.cell(row=row_num, column=gt_col, value=gt_val)
#             gc.fill      = _fill(section_color)
#             gc.font      = _font(bold=True)
#             gc.alignment = Alignment(horizontal="center")
#             gc.border    = _border()

#             row_num += 1

#         # Section SUM row
#         ws.cell(row=row_num, column=1, value=f"SUM — {section_label.strip('─ ')}").font = _font(bold=True)
#         for i, val in enumerate(section_sum.tolist()):
#             c = ws.cell(row=row_num, column=col_offset + i, value=val if val > 0 else 0)
#             c.fill      = _fill(CLR_SECTION_HDR)
#             c.font      = _font(bold=True)
#             c.alignment = Alignment(horizontal="center")
#             c.border    = _border()
#         ws.cell(row=row_num, column=gt_col, value=int(section_sum.sum())).font = _font(bold=True)
#         row_num += 2

#     # Grand Total row
#     ws.cell(row=row_num, column=1, value="Grand Total").font = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
#     ws.cell(row=row_num, column=1).fill = _fill(CLR_GRANDTOTAL)

#     for i, val in enumerate(grand_sum.tolist()):
#         c = ws.cell(row=row_num, column=col_offset + i, value=val if val > 0 else 0)
#         c.fill      = _fill(CLR_GRANDTOTAL)
#         c.font      = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
#         c.alignment = Alignment(horizontal="center")
#         c.border    = _border()

#     ws.cell(row=row_num, column=gt_col, value=int(grand_sum.sum())).font = _font(
#         bold=True, color=CLR_GRANDTOTAL_FONT
#     )
#     ws.cell(row=row_num, column=gt_col).fill = _fill(CLR_GRANDTOTAL)


# # ── Main export function ──────────────────────────────────────────────────────

# def build_excel(
#     all_day_timelines : dict,
#     static_timelines  : dict,
#     available_days    : list,
#     station           : str,
#     month             : str,
#     interval_min      : int = 60,
# ) -> bytes:
#     """
#     Build the full Excel workbook and return as bytes for Streamlit download.

#     Parameters
#     ----------
#     all_day_timelines : {day_num: {task_name: {counts, spillover}}}
#     static_timelines  : {task_name: {counts, spillover}}
#     available_days    : list of day_num strings with flights
#     station           : e.g. 'VTZ'
#     month             : e.g. 'Jun-26'
#     interval_min      : detail sheet column resolution
#     """
#     export_data = build_export_data(all_day_timelines, static_timelines, available_days)

#     wb = Workbook()

#     # ── Summary sheet ─────────────────────────────────────────────────────────
#     ws_summary = wb.active
#     ws_summary.title = "Summary"
#     ws_summary.sheet_view.showGridLines = False
#     _write_summary_sheet(ws_summary, export_data, available_days)

#     # ── Per-day detail sheets ─────────────────────────────────────────────────
#     for day in available_days:
#         day_name = DAY_NAMES.get(str(day), f"Day {day}")
#         ws = wb.create_sheet(title=day_name[:31])
#         ws.sheet_view.showGridLines = False
#         _write_detail_sheet(ws, day_name, export_data.get(day, {}), interval_min)

#     # ── Save to bytes ─────────────────────────────────────────────────────────
#     buffer = BytesIO()
#     wb.save(buffer)
#     buffer.seek(0)
#     return buffer.getvalue()





"""
exporter.py
Builds the final multi-sheet Excel workbook.

Sheet structure:
  Sheet 1 : Summary  — all days, 1-hour resolution, filterable by Day
  Sheet 2+: Per-day detail — user-chosen resolution

Grand Total column = sum of all hourly values (total staff-hours for the day).

all_day_timelines structure expected:
  {
    day_num: {
      "single": { task_name: {counts, spillover} },
      "multi" : { task_name: {counts, spillover} },
    }
  }
"""

import numpy as np
import pandas as pd
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

MINUTES_IN_DAY = 1440
HOUR_LABELS    = [f"{h:02d}:00" for h in range(24)]

DAY_NAMES = {
    "1": "Monday",
    "2": "Tuesday",
    "3": "Wednesday",
    "4": "Thursday",
    "5": "Friday",
    "6": "Saturday",
    "7": "Sunday",
}

# ── Colour palette ─────────────────────────────────────────────────────────────
CLR_HEADER          = "1F3864"
CLR_HEADER_FONT     = "FFFFFF"
CLR_STATIC          = "D9E1F2"
CLR_SINGLE          = "E2EFDA"
CLR_MULTI           = "FFF2CC"
CLR_GRANDTOTAL      = "2C3E50"
CLR_GRANDTOTAL_FONT = "FFFFFF"
CLR_SECTION_HDR     = "BDD7EE"


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _font(bold=False, color="000000", size=10) -> Font:
    return Font(bold=bold, color=color, size=size)


def _border() -> Border:
    thin = Side(style="thin", color="CCCCCC")
    return Border(left=thin, right=thin, top=thin, bottom=thin)


def _aggregate_hourly(counts: np.ndarray) -> list[int]:
    """Aggregate 1-min array to 24 hourly peaks."""
    result = []
    for h in range(24):
        bucket = counts[h * 60: h * 60 + 60]
        result.append(int(bucket.max()) if len(bucket) > 0 else 0)
    return result


def _aggregate_interval(counts: np.ndarray, interval_min: int) -> list[int]:
    result = []
    for i in range(0, MINUTES_IN_DAY, interval_min):
        bucket = counts[i: i + interval_min]
        result.append(int(bucket.max()) if len(bucket) > 0 else 0)
    return result


# ── Data builder ───────────────────────────────────────────────────────────────

# def build_export_data(
#     all_day_timelines: dict,
#     static_timelines : dict,
#     available_days   : list,
# ) -> dict:
#     """
#     Pre-compute hourly arrays for every task for every day.

#     all_day_timelines expected format:
#       { day_num: { "single": {task: {counts,...}}, "multi": {task: {counts,...}} } }

#     Returns:
#       { day_num: { "static": {task: [24]}, "single": {task: [24]}, "multi": {task: [24]} } }
#     """
#     export = {}

#     for day in available_days:
#         day_tl = all_day_timelines.get(day, {})
#         export[day] = {"static": {}, "single": {}, "multi": {}}

#         # Static tasks — same every day
#         for task, tdata in static_timelines.items():
#             counts = tdata["counts"].copy()
#             counts = counts + tdata.get("spillover", np.zeros(MINUTES_IN_DAY, dtype=int))
#             export[day]["static"][task] = _aggregate_hourly(counts)

#         # Single flight tasks
#         for task, tdata in day_tl.get("single", {}).items():
#             export[day]["single"][task] = _aggregate_hourly(tdata["counts"])

#         # Multi flight tasks (check-in etc.)
#         for task, tdata in day_tl.get("multi", {}).items():
#             export[day]["multi"][task] = _aggregate_hourly(tdata["counts"])

#     return export


# new export function 

def build_export_data(
    all_day_timelines: dict,
    static_timelines : dict,
    available_days   : list,
    rules_df         : "pd.DataFrame" = None,
    static_tasks     : list = None,
) -> dict:
    """
    Pre-compute hourly arrays grouped by Department (CS / Ramp / Security).
 
    Returns:
    {
      day_num: {
        "CS"      : { task_name: [24 hourly values] },
        "Ramp"    : { task_name: [24 hourly values] },
        "Security": { task_name: [24 hourly values] },
      }
    }
    """
    import pandas as pd
 
    # Build task → department mapping from rules
    task_dept_map = {}
 
    # Single flight rules
    if rules_df is not None and not rules_df.empty:
        for _, row in rules_df.iterrows():
            task = str(row.get("Task Name", "")).strip()
            dept = str(row.get("Department_Group", "CS")).strip()
            if task:
                task_dept_map[task] = dept
 
    # Static tasks
    if static_tasks:
        for task in static_tasks:
            name = str(task.get("Task Name", "")).strip()
            dept = str(task.get("Department", "CS")).strip()
            if name:
                task_dept_map[name] = dept
 
    # Check-in always CS
    task_dept_map["Check-in"] = "CS"
 
    export = {}
 
    for day in available_days:
        day_tl = all_day_timelines.get(day, {})
        export[day] = {"CS": {}, "Ramp": {}, "Security": {}}
 
        # Static tasks
        for task, tdata in static_timelines.items():
            counts = tdata["counts"].copy()
            counts = counts + tdata.get(
                "spillover", np.zeros(MINUTES_IN_DAY, dtype=int)
            )
            dept = task_dept_map.get(task, "CS")
            export[day][dept][task] = _aggregate_hourly(counts)
 
        # Single flight tasks
        for task, tdata in day_tl.get("single", {}).items():
            dept = task_dept_map.get(task, "CS")
            export[day][dept][task] = _aggregate_hourly(tdata["counts"])
 
        # Multi flight (Check-in → always CS)
        for task, tdata in day_tl.get("multi", {}).items():
            export[day]["CS"][task] = _aggregate_hourly(tdata["counts"])
 
    return export


# ── Summary sheet ──────────────────────────────────────────────────────────────

def _write_summary_sheet(ws, export_data: dict, available_days: list):
    headers = ["Day", "Allocation"] + HOUR_LABELS + ["Grand Total"]

    # Header row
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.fill      = _fill(CLR_HEADER)
        cell.font      = _font(bold=True, color=CLR_HEADER_FONT)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border    = _border()

    ws.freeze_panes = "A2"
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 28
    for col_idx in range(3, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 7

    row_num = 2

    for day in available_days:
        day_name = DAY_NAMES.get(str(day), f"Day {day}")
        day_data = export_data.get(day, {})

        sections = [
            ("── CS ──",        "CS", CLR_STATIC),
            ("── Ramp ──", "Ramp", CLR_SINGLE),
            ("── Security ──",  "Security",  CLR_MULTI),
        ]

        day_grand_total = np.zeros(24, dtype=int)

        for section_label, section_key, section_color in sections:
            tasks = day_data.get(section_key, {})
            if not tasks:
                continue

            # Section header row
            cell = ws.cell(row=row_num, column=1, value=day_name)
            cell.font = _font(bold=True)
            cell = ws.cell(row=row_num, column=2, value=section_label)
            cell.fill = _fill(CLR_SECTION_HDR)
            cell.font = _font(bold=True)
            for col_idx in range(3, len(headers) + 1):
                ws.cell(row=row_num, column=col_idx).fill = _fill(CLR_SECTION_HDR)
            row_num += 1

            for task_name, hourly in tasks.items():
                grand_total      = sum(hourly)
                day_grand_total += np.array(hourly)

                ws.cell(row=row_num, column=1, value=day_name).border = _border()
                ws.cell(row=row_num, column=2, value=task_name).border = _border()

                for col_idx, val in enumerate(hourly, start=3):
                    cell           = ws.cell(row=row_num, column=col_idx, value=val if val > 0 else 0)
                    cell.fill      = _fill(section_color)
                    cell.alignment = Alignment(horizontal="center")
                    cell.border    = _border()

                gt_cell           = ws.cell(row=row_num, column=len(headers), value=grand_total)
                gt_cell.fill      = _fill(section_color)
                gt_cell.font      = _font(bold=True)
                gt_cell.alignment = Alignment(horizontal="center")
                gt_cell.border    = _border()

                row_num += 1

        # Grand Total row for this day
        ws.cell(row=row_num, column=1, value=day_name).fill = _fill(CLR_GRANDTOTAL)
        ws.cell(row=row_num, column=1).font  = _font(bold=True, color=CLR_GRANDTOTAL_FONT)

        ws.cell(row=row_num, column=2, value="Grand Total").fill   = _fill(CLR_GRANDTOTAL)
        ws.cell(row=row_num, column=2).font   = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
        ws.cell(row=row_num, column=2).border = _border()

        for col_idx, val in enumerate(day_grand_total.tolist(), start=3):
            c           = ws.cell(row=row_num, column=col_idx, value=val if val > 0 else 0)
            c.fill      = _fill(CLR_GRANDTOTAL)
            c.font      = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
            c.alignment = Alignment(horizontal="center")
            c.border    = _border()

        gt = ws.cell(row=row_num, column=len(headers), value=int(day_grand_total.sum()))
        gt.fill      = _fill(CLR_GRANDTOTAL)
        gt.font      = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
        gt.alignment = Alignment(horizontal="center")
        gt.border    = _border()

        row_num += 2  # blank row between days

    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"


# ── Detail sheet ───────────────────────────────────────────────────────────────

def _write_detail_sheet(ws, day_name: str, day_data: dict, interval_min: int):
    n_buckets   = MINUTES_IN_DAY // interval_min
    time_labels = [
        f"{(i * interval_min) // 60:02d}:{(i * interval_min) % 60:02d}"
        for i in range(n_buckets)
    ]

    all_tasks   = {}
    section_map = {}

    for section_key in ["static", "single", "multi"]:
        for task, hourly in day_data.get(section_key, {}).items():
            all_tasks[task]    = hourly
            section_map[task]  = section_key

    if not all_tasks:
        ws.cell(row=1, column=1, value="No data for this day.")
        return

    interval_per_hour = 60 // interval_min if interval_min <= 60 else 1

    def expand_hourly(hourly_vals):
        expanded = []
        for val in hourly_vals:
            expanded.extend([val] * interval_per_hour)
        return expanded[:n_buckets]

    col_offset = 2
    ws.cell(row=1, column=1, value="Planning Roster").font = _font(bold=True, size=12)
    ws.cell(row=1, column=2, value="TIME").font = _font(bold=True)

    for i, label in enumerate(time_labels):
        cell           = ws.cell(row=1, column=col_offset + i, value=label)
        cell.fill      = _fill(CLR_HEADER)
        cell.font      = _font(bold=True, color=CLR_HEADER_FONT)
        cell.alignment = Alignment(horizontal="center")
        cell.border    = _border()

    gt_col = col_offset + n_buckets
    ws.cell(row=1, column=gt_col, value="Grand Total").fill      = _fill(CLR_HEADER)
    ws.cell(row=1, column=gt_col).font      = _font(bold=True, color=CLR_HEADER_FONT)
    ws.cell(row=1, column=gt_col).alignment = Alignment(horizontal="center")

    ws.freeze_panes = "B2"
    ws.column_dimensions["A"].width = 30
    for i in range(n_buckets + 1):
        ws.column_dimensions[get_column_letter(col_offset + i)].width = 6

    row_num   = 2
    grand_sum = np.zeros(n_buckets, dtype=int)

    sections = [
        ("── CS ──",  "CS", CLR_STATIC),
        ("── Ramp ──", "Ramp", CLR_SINGLE),
        ("── Security ──",  "Security",  CLR_MULTI),
    ]

    for section_label, section_key, section_color in sections:
        tasks_in_section = {
            t: v for t, v in all_tasks.items()
            if section_map.get(t) == section_key
        }
        if not tasks_in_section:
            continue

        # Section header
        cell      = ws.cell(row=row_num, column=1, value=section_label)
        cell.fill = _fill(CLR_SECTION_HDR)
        cell.font = _font(bold=True)
        for i in range(n_buckets + 1):
            ws.cell(row=row_num, column=col_offset + i).fill = _fill(CLR_SECTION_HDR)
        row_num += 1

        section_sum = np.zeros(n_buckets, dtype=int)

        for task_name, hourly in tasks_in_section.items():
            vals         = expand_hourly(hourly)
            section_sum += np.array(vals)
            grand_sum   += np.array(vals)

            ws.cell(row=row_num, column=1, value=task_name).border = _border()

            for i, val in enumerate(vals):
                c           = ws.cell(row=row_num, column=col_offset + i, value=val if val > 0 else 0)
                c.fill      = _fill(section_color)
                c.alignment = Alignment(horizontal="center")
                c.border    = _border()

            gc           = ws.cell(row=row_num, column=gt_col, value=sum(vals))
            gc.fill      = _fill(section_color)
            gc.font      = _font(bold=True)
            gc.alignment = Alignment(horizontal="center")
            gc.border    = _border()

            row_num += 1

        # Section SUM row
        ws.cell(row=row_num, column=1, value=f"SUM — {section_label.strip('─ ')}").font = _font(bold=True)
        for i, val in enumerate(section_sum.tolist()):
            c           = ws.cell(row=row_num, column=col_offset + i, value=val if val > 0 else 0)
            c.fill      = _fill(CLR_SECTION_HDR)
            c.font      = _font(bold=True)
            c.alignment = Alignment(horizontal="center")
            c.border    = _border()
        ws.cell(row=row_num, column=gt_col, value=int(section_sum.sum())).font = _font(bold=True)
        row_num += 2

    # Grand Total row
    ws.cell(row=row_num, column=1, value="Grand Total").fill = _fill(CLR_GRANDTOTAL)
    ws.cell(row=row_num, column=1).font = _font(bold=True, color=CLR_GRANDTOTAL_FONT)

    for i, val in enumerate(grand_sum.tolist()):
        c           = ws.cell(row=row_num, column=col_offset + i, value=val if val > 0 else 0)
        c.fill      = _fill(CLR_GRANDTOTAL)
        c.font      = _font(bold=True, color=CLR_GRANDTOTAL_FONT)
        c.alignment = Alignment(horizontal="center")
        c.border    = _border()

    ws.cell(row=row_num, column=gt_col, value=int(grand_sum.sum())).fill = _fill(CLR_GRANDTOTAL)
    ws.cell(row=row_num, column=gt_col).font = _font(bold=True, color=CLR_GRANDTOTAL_FONT)


# ── Main export function ───────────────────────────────────────────────────────

# def build_excel(
#     all_day_timelines : dict,
#     static_timelines  : dict,
#     available_days    : list,
#     station           : str,
#     month             : str,
#     interval_min      : int = 60,
# ) -> bytes:
#     export_data = build_export_data(all_day_timelines, static_timelines, available_days)

def build_excel(
    all_day_timelines : dict,
    static_timelines  : dict,
    available_days    : list,
    station           : str,
    month             : str,
    interval_min      : int = 60,
    rules_df          = None,
    static_tasks      : list = None,
) -> bytes:
    export_data = build_export_data(
        all_day_timelines, static_timelines,
        available_days, rules_df, static_tasks
    )
 

    wb         = Workbook()
    ws_summary = wb.active
    ws_summary.title = "Summary"
    ws_summary.sheet_view.showGridLines = False
    _write_summary_sheet(ws_summary, export_data, available_days)

    for day in available_days:
        day_name = DAY_NAMES.get(str(day), f"Day {day}")
        ws       = wb.create_sheet(title=day_name[:31])
        ws.sheet_view.showGridLines = False
        _write_detail_sheet(ws, day_name, export_data.get(day, {}), interval_min)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
