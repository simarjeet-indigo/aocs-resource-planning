# """
# checkin.py
# Check-in counter calculation engine.
 
# Formula:
#     Counters = ceil((capacity × load_factor × phase_pct × proc_time_mins) / phase_dur_mins)
 
# Roster grid snapping:
#     minute < 20        → snap to :00
#     20 <= minute <= 49 → snap to :30
#     minute >= 50       → snap to :00 next hour
# """
 
# import numpy as np
# import pandas as pd
# from math import ceil
 
# MINUTES_IN_DAY = 1440
 
# # ── Default config ────────────────────────────────────────────────────────────
# DEFAULT_CHECKIN_CONFIG = {
#     "open_offset"  : 180,          # D-180
#     "close_offset" : 45,           # D-45
#     "traffic"      : [0.20, 0.50, 0.30],   # phase percentages
#     "proc_time_sec": 70,
#     "max_wait_min" : 8,
#     "load_factor"  : 0.85,         # default, overridden per equipment
# }
 
 
# # ── Roster grid snap ──────────────────────────────────────────────────────────
 
# def snap_to_roster_grid(total_minutes: int) -> int:
#     """
#     Snap a raw minute-of-day to the nearest roster grid point (:00 or :30).
 
#     Rules:
#         minute < 20        → snap down to :00
#         20 <= minute <= 49 → snap to :30
#         minute >= 50       → snap up to :00 next hour
 
#     Returns snapped minute-of-day (0–1439).
#     """
#     hour   = total_minutes // 60
#     minute = total_minutes % 60
 
#     if minute < 20:
#         snapped_minute = 0
#     elif 20 <= minute <= 49:
#         snapped_minute = 30
#     else:
#         snapped_minute = 0
#         hour += 1
 
#     snapped = hour * 60 + snapped_minute
#     return snapped % MINUTES_IN_DAY   # handles 23:30+ snap to 00:00 next day
 
 
# # ── Phase window calculator ───────────────────────────────────────────────────
 
# def calculate_phase_windows(
#     dept_min     : int,
#     open_offset  : int,   # e.g. 180  → D-180
#     close_offset : int,   # e.g. 45   → D-45
# ) -> list[dict]:
#     """
#     Split the check-in window into 3 equal phases.
 
#     Returns list of 3 dicts:
#         { phase, start_min, end_min, snapped_start, duration_mins }
#     """
#     window_open  = dept_min - open_offset
#     window_close = dept_min - close_offset
#     total_mins   = open_offset - close_offset       # e.g. 135
#     phase_dur    = total_mins / 3                   # e.g. 45.0
 
#     phases = []
#     for i in range(3):
#         raw_start  = window_open + i * phase_dur
#         raw_end    = window_open + (i + 1) * phase_dur
#         snapped_s  = snap_to_roster_grid(int(raw_start))
 
#         phases.append({
#             "phase"         : i + 1,
#             "start_min"     : int(raw_start),
#             "end_min"       : int(raw_end),
#             "snapped_start" : snapped_s,
#             "duration_mins" : phase_dur,
#         })
 
#     return phases
 
 
# # ── Counter calculator ────────────────────────────────────────────────────────
 
# def calculate_counters(
#     capacity      : int,
#     load_factor   : float,
#     phase_pct     : float,
#     proc_time_sec : float,
#     phase_dur_mins: float,
# ) -> int:
#     """
#     Counters = ceil((capacity × load_factor × phase_pct × proc_time_mins)
#                     / phase_dur_mins)
#     """
#     if phase_dur_mins <= 0:
#         return 0
 
#     proc_time_mins = proc_time_sec / 60.0
#     total_pax      = capacity * load_factor
#     phase_pax      = total_pax * phase_pct
#     workload_mins  = phase_pax * proc_time_mins
#     counters       = ceil(workload_mins / phase_dur_mins)
#     return max(1, counters)
 
 
# # ── Overnight helper ──────────────────────────────────────────────────────────
 
# def _fill_overnight(counts: np.ndarray, spillover: np.ndarray,
#                     start_min: int, end_min: int, value: int):
#     """
#     Fill counts/spillover arrays handling midnight crossing.
#     start_min and end_min can be negative or > 1440.
#     """
#     # Clamp to this day
#     day_start = max(0, start_min)
#     day_end   = min(MINUTES_IN_DAY - 1, end_min)
#     if day_start <= day_end:
#         counts[day_start: day_end + 1] += value
 
#     # Spillover to next day
#     if end_min >= MINUTES_IN_DAY:
#         spill_end = min(end_min - MINUTES_IN_DAY, MINUTES_IN_DAY - 1)
#         if spill_end >= 0:
#             spillover[0: spill_end + 1] += value
 
#     # Negative start (window opens before midnight of previous day)
#     # treat as 00:00 for this day — already handled by max(0, start_min)
 
 
# # ── Main timeline builder ─────────────────────────────────────────────────────
 
# def build_checkin_timeline(
#     classified_flights : pd.DataFrame,
#     equipment_capacity : dict,           # from equipment_capacity.json
#     checkin_config     : dict,           # global settings
#     equip_overrides    : dict,           # {equip_code: {load_factor, proc_time_sec, max_wait_min}}
# ) -> dict:
#     """
#     Build check-in counter timeline for all flights.
 
#     Returns same structure as build_timelines():
#     {
#       "Check-in": {
#         "counts"   : np.ndarray(1440),
#         "spillover": np.ndarray(1440),
#         "windows"  : list[dict],
#       }
#     }
#     """
#     result = {
#         "Check-in": {
#             "counts"  : np.zeros(MINUTES_IN_DAY, dtype=int),
#             "spillover": np.zeros(MINUTES_IN_DAY, dtype=int),
#             "windows" : [],
#         }
#     }
 
#     open_offset  = int(checkin_config.get("open_offset",  180))
#     close_offset = int(checkin_config.get("close_offset", 45))
#     traffic      = checkin_config.get("traffic", [0.20, 0.50, 0.30])
 
#     for _, flight in classified_flights.iterrows():
#         dept_min = flight.get("dept_min")
#         equip    = str(flight.get("Equip", "")).strip().upper()
#         f_num    = str(flight.get("Flt Num", ""))
 
#         if dept_min is None or pd.isna(dept_min):
#             continue
#         dept_min = int(dept_min)
 
#         # Get capacity
#         capacity = equipment_capacity.get(equip)
#         if capacity is None:
#             continue   # unknown equipment — skip
 
#         # Per-equipment overrides or defaults
#         eq_cfg        = equip_overrides.get(equip, {})
#         load_factor   = float(eq_cfg.get("load_factor",    checkin_config.get("load_factor", 0.85)))
#         proc_time_sec = float(eq_cfg.get("proc_time_sec",  checkin_config.get("proc_time_sec", 70)))
 
#         # Calculate phases
#         phases = calculate_phase_windows(dept_min, open_offset, close_offset)
#         phase_dur_mins = phases[0]["duration_mins"]   # all phases equal duration
 
#         for i, phase in enumerate(phases):
#             pct      = traffic[i] if i < len(traffic) else 0
#             counters = calculate_counters(
#                 capacity, load_factor, pct, proc_time_sec, phase_dur_mins
#             )
 
#             start = phase["snapped_start"]
#             end   = phase["end_min"]
 
#             # Handle snapped_start > end (rare edge case after snapping)
#             if start > end:
#                 start = phase["start_min"]
 
#             _fill_overnight(
#                 result["Check-in"]["counts"],
#                 result["Check-in"]["spillover"],
#                 start, end, counters
#             )
 
#             result["Check-in"]["windows"].append({
#                 "flight"       : f_num,
#                 "equip"        : equip,
#                 "phase"        : phase["phase"],
#                 "start_min"    : start,
#                 "end_min"      : end,
#                 "counters"     : counters,
#                 "load_factor"  : load_factor,
#                 "proc_time_sec": proc_time_sec,
#             })
 
#     return result




"""
checkin.py
Check-in counter calculation engine.
 
Formula (per 5-min bucket):
    counters = ceil((capacity * load_factor * phase_pct * proc_time_sec)
                    / (phase_dur_sec))
 
Key design decisions:
    - 5-min bucket approach matches manual calculation method
    - Roster grid snapping applies ONLY to export, NOT to calculation
    - Per-equipment load factor and processing time overrides supported
"""
 
import numpy as np
import pandas as pd
from math import ceil
 
MINUTES_IN_DAY  = 1440
BUCKET_SIZE_MIN = 1   ## smothening change 
 
 
def snap_to_roster_grid(total_minutes: int) -> int:
    """
    Snap a raw minute-of-day to nearest roster grid (:00 or :30).
    Used ONLY for export/shift scheduling output — never for calculation.
 
    Rules:
        minute < 20        → snap down to :00
        20 <= minute <= 49 → snap to :30
        minute >= 50       → snap up to :00 next hour
    """
    hour   = total_minutes // 60
    minute = total_minutes % 60
 
    if minute < 20:
        snapped_minute = 0
    elif 20 <= minute <= 49:
        snapped_minute = 30
    else:
        snapped_minute = 0
        hour += 1
 
    return (hour * 60 + snapped_minute) % MINUTES_IN_DAY
 
 
def calculate_counters(
    capacity      : int,
    load_factor   : float,
    phase_pct     : float,
    proc_time_sec : float,
    phase_dur_min : float,
) -> int:
    """
    counters = ceil((phase_pax * proc_time_sec) / phase_dur_sec)
 
    phase_pax     = capacity * load_factor * phase_pct
    phase_dur_sec = phase_dur_min * 60
    """
    if phase_dur_min <= 0:
        return 0
    phase_pax     = capacity * load_factor * phase_pct
    phase_dur_sec = phase_dur_min * 60
    return max(1, ceil((phase_pax * proc_time_sec) / phase_dur_sec))
 
 
def _get_phase(bucket_min: int, dept_min: int,
               open_offset: int, close_offset: int,
               n_phases: int = 3):
    """
    Return which phase index (0,1,2) a bucket belongs to.
    Returns None if bucket is outside check-in window.
    """
    window_open  = dept_min - open_offset
    window_close = dept_min - close_offset
 
    if bucket_min < window_open or bucket_min >= window_close:
        return None
 
    phase_dur = (open_offset - close_offset) / n_phases
    elapsed   = bucket_min - window_open
    phase     = int(elapsed // phase_dur)
    return min(phase, n_phases - 1)
 
 
def build_checkin_timeline(
    classified_flights : pd.DataFrame,
    equipment_capacity : dict,
    checkin_config     : dict,
    equip_overrides    : dict,
) -> dict:
    """
    Build check-in counter timeline using 5-min bucket approach.
 
    For each 5-min bucket:
        1. Check which flights have check-in open
        2. Determine which phase that bucket falls in per flight
        3. Sum counters across all active flights
 
    Overnight windows (check-in opens before midnight) handled automatically.
 
    Returns:
    {
      "Check-in": {
        "counts"   : np.ndarray(1440),
        "spillover": np.ndarray(1440),
        "windows"  : list[dict],
      }
    }
    """
    result = {
        "Check-in": {
            "counts"  : np.zeros(MINUTES_IN_DAY, dtype=int),
            "spillover": np.zeros(MINUTES_IN_DAY, dtype=int),
            "windows" : [],
        }
    }
 
    open_offset  = int(checkin_config.get("open_offset",  180))
    close_offset = int(checkin_config.get("close_offset", 45))
    traffic      = checkin_config.get("traffic", [0.20, 0.50, 0.30])
    n_phases     = len(traffic)
    phase_dur    = (open_offset - close_offset) / n_phases
 
    # ── Pre-compute per-flight counters ────────────────────────────────────────
    flight_configs = []
 
    for _, flight in classified_flights.iterrows():
        dept_min = flight.get("dept_min")
        equip    = str(flight.get("Equip", "")).strip().upper()
        f_num    = str(flight.get("Flt Num", ""))
 
        if dept_min is None or pd.isna(dept_min):
            continue
 
        dept_min = int(dept_min)
        capacity = equipment_capacity.get(equip)
        if capacity is None:
            continue
 
        eq_cfg        = equip_overrides.get(equip, {})
        load_factor   = float(eq_cfg.get("load_factor",
                            checkin_config.get("load_factor", 0.85)))
        proc_time_sec = float(eq_cfg.get("proc_time_sec",
                            checkin_config.get("proc_time_sec", 70)))
 
        # Pre-compute counters for each phase
        phase_counters = [
            calculate_counters(capacity, load_factor, pct,
                               proc_time_sec, phase_dur)
            for pct in traffic
        ]
 
        flight_configs.append({
            "flt_num"       : f_num,
            "equip"         : equip,
            "dept_min"      : dept_min,
            "capacity"      : capacity,
            "load_factor"   : load_factor,
            "proc_time_sec" : proc_time_sec,
            "phase_counters": phase_counters,
        })
 
        # Store window breakdown for UI display
        for i, (pct, ctrs) in enumerate(zip(traffic, phase_counters)):
            phase_start = int(dept_min - open_offset + i * phase_dur)
            phase_end   = int(dept_min - open_offset + (i + 1) * phase_dur)
            result["Check-in"]["windows"].append({
                "flight"       : f_num,
                "equip"        : equip,
                "phase"        : i + 1,
                "start_min"    : phase_start,
                "end_min"      : phase_end,
                "counters"     : ctrs,
                "load_factor"  : load_factor,
                "proc_time_sec": proc_time_sec,
                "phase_pct"    : pct,
                "expected_pax" : int(capacity * load_factor * pct),
            })
 
    if not flight_configs:
        return result
 
    # ── 5-min bucket loop ──────────────────────────────────────────────────────
    for bucket in range(0, MINUTES_IN_DAY, BUCKET_SIZE_MIN):
        total = 0
 
        for fc in flight_configs:
            phase = _get_phase(
                bucket, fc["dept_min"],
                open_offset, close_offset, n_phases
            )
            if phase is not None:
                total += fc["phase_counters"][phase]
 
        if total == 0:
            continue
 
        end_bucket = bucket + BUCKET_SIZE_MIN
 
        if end_bucket <= MINUTES_IN_DAY:
            # Normal case
            result["Check-in"]["counts"][bucket: end_bucket] += total
        else:
            # Overnight — split across today and tomorrow
            result["Check-in"]["counts"][bucket: MINUTES_IN_DAY] += total
            result["Check-in"]["spillover"][0: end_bucket - MINUTES_IN_DAY] += total
 
    return result
 