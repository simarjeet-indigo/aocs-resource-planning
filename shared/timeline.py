"""
timeline.py
1-minute resolution timeline engine.
 
Key concepts:
  - Day is represented as 1440-element numpy array (minutes 0-1439)
  - Overnight windows (cross midnight) are split:
      Day N   : window_start → 1439
      Day N+1 : 0 → window_end % 1440
  - Window notation: ref point (A or D) + offset in minutes
      A-15  → arr_min - 15
      D+20  → dept_min + 20
      D     → dept_min + 0
"""
 
import numpy as np
from dataclasses import dataclass, field
 
 
MINUTES_IN_DAY = 1440
 
 
@dataclass
class AllocationWindow:
    """Represents a single staff allocation window for one flight."""
    task_name   : str
    flight_num  : str
    flight_type : str          # BASE or TURN
    orientation : str          # ARR, BASE, TURN
    start_min   : int          # absolute minute (can exceed 1439 for overnight)
    end_min     : int          # absolute minute (can exceed 1439 for overnight)
    overnight   : bool = False # True if window crosses midnight
 
 
@dataclass
class DayTimeline:
    """
    Holds headcount arrays for one day for one task.
    spillover: headcount array contributed FROM previous day's overnight windows.
    """
    task_name  : str
    day_num    : str
    counts     : np.ndarray = field(default_factory=lambda: np.zeros(MINUTES_IN_DAY, dtype=int))
    spillover  : np.ndarray = field(default_factory=lambda: np.zeros(MINUTES_IN_DAY, dtype=int))
 
    @property
    def total(self) -> np.ndarray:
        """Combined counts including spillover from previous day."""
        return self.counts + self.spillover
 
 
# ── Window resolver ───────────────────────────────────────────────────────────
 
def resolve_window(row: dict, arr_min: float | None, dept_min: int) -> tuple[int, int] | None:
    """
    Resolve a rule table row into absolute (start_min, end_min).
 
    row keys: Duration_Ref, End_Ref,
              Duration_Start_Offset_Min, Duration_End_Offset_Min
 
    Returns None if required reference point is missing (e.g. ARR on a BASE
    flight that has no arr_min).
    """
    ref_map = {
        "A": arr_min,
        "D": dept_min,
    }
 
    start_ref = ref_map.get(str(row["Duration_Ref"]).strip().upper())
    end_ref   = ref_map.get(str(row["End_Ref"]).strip().upper())
 
    if start_ref is None or end_ref is None:
        return None
 
    try:
        start_offset = int(row["Duration_Start_Offset_Min"])
        end_offset   = int(row["Duration_End_Offset_Min"])
    except (ValueError, TypeError):
        return None
 
    start_min = int(start_ref) + start_offset
    end_min   = int(end_ref)   + end_offset
 
    if start_min > end_min:
        return None  # invalid window
 
    return start_min, end_min
 
 
# ── Timeline builder ──────────────────────────────────────────────────────────
 
def build_timelines(
    classified_flights : "pd.DataFrame",
    rules_df           : "pd.DataFrame",
    department_filter  : str = "Single",
) -> dict[str, dict]:
    """
    Build per-task timelines for all flights on a single day.
 
    Returns
    -------
    {
      "task_name": {
          "counts"   : np.ndarray(1440),   # this day's headcount per minute
          "spillover": np.ndarray(1440),   # next day's headcount from overnight
          "windows"  : list[AllocationWindow],
      }
    }
    """
    import pandas as pd
 
    # Filter rules by department
    rules = rules_df[
        rules_df["Department"].astype(str).str.strip().str.lower()
        == department_filter.lower()
    ].copy()
 
    if rules.empty or classified_flights.empty:
        return {}
 
    # Build orientation → flight_type matching
    # ARR  fires for BASE flights (arrival component)
    # BASE fires for BASE flights (departure component)
    # TURN fires for TURN flights
    ORIENTATION_FLIGHT_TYPE = {
        "ARR" : "BASE",
        "BASE": "BASE",
        "TURN": "TURN",
    }
 
    # Collect all unique task names
    task_names = rules["Task Name"].astype(str).str.strip().unique()
    result = {
        t: {
            "counts"  : np.zeros(MINUTES_IN_DAY, dtype=int),
            "spillover": np.zeros(MINUTES_IN_DAY, dtype=int),
            "windows" : [],
        }
        for t in task_names
    }
 
    for _, flight in classified_flights.iterrows():
        arr_min  = flight.get("arr_min")
        dept_min = flight.get("dept_min")
        f_type   = str(flight.get("flight_type", "")).upper()
        f_num    = str(flight.get("Flt Num", ""))
 
        if dept_min is None or pd.isna(dept_min):
            continue
        dept_min = int(dept_min)
 
        if arr_min is not None and not pd.isna(arr_min):
            arr_min = int(arr_min)
        else:
            arr_min = None
 
        for _, rule in rules.iterrows():
            task      = str(rule["Task Name"]).strip()
            orient    = str(rule["Orientation"]).strip().upper()
            expected  = ORIENTATION_FLIGHT_TYPE.get(orient)
 
            # Skip if this rule doesn't apply to this flight type
            if expected != f_type:
                continue
 
            window = resolve_window(rule, arr_min, dept_min)
            if window is None:
                continue
 
            start_min, end_min = window
            overnight = end_min >= MINUTES_IN_DAY or start_min < 0
 
            aw = AllocationWindow(
                task_name   = task,
                flight_num  = f_num,
                flight_type = f_type,
                orientation = orient,
                start_min   = start_min,
                end_min     = end_min,
                overnight   = overnight,
            )
            result[task]["windows"].append(aw)
 
            # Clamp and fill this day's array
            day_start = max(0, start_min)
            day_end   = min(MINUTES_IN_DAY - 1, end_min)
            if day_start <= day_end:
                result[task]["counts"][day_start : day_end + 1] += 1
 
            # Overnight spillover → next day
            if end_min >= MINUTES_IN_DAY:
                spill_end = min(end_min - MINUTES_IN_DAY, MINUTES_IN_DAY - 1)
                if spill_end >= 0:
                    result[task]["spillover"][0 : spill_end + 1] += 1
 
    return result
 
 
# ── Peak aggregator ───────────────────────────────────────────────────────────
 
def aggregate_peaks(counts: np.ndarray, interval_min: int) -> np.ndarray:
    """
    Downsample 1-min array to peak per interval.
    Returns array of length ceil(1440 / interval_min).
    """
    result = []
    for i in range(0, MINUTES_IN_DAY, interval_min):
        bucket = counts[i : i + interval_min]
        result.append(int(bucket.max()) if len(bucket) > 0 else 0)
    return np.array(result, dtype=int)
 
 
def get_peak_summary(counts: np.ndarray) -> dict:
    """Return peak headcount for each standard interval."""
    return {
        "1 Min"  : int(counts.max()),
        "5 Min"  : int(aggregate_peaks(counts, 5).max()),
        "15 Min" : int(aggregate_peaks(counts, 15).max()),
        "30 Min" : int(aggregate_peaks(counts, 30).max()),
        "1 Hour" : int(aggregate_peaks(counts, 60).max()),
    }
 
 
# ── Grid formatter (matches your output format) ───────────────────────────────
 
def build_output_grid(timelines: dict, interval_min: int = 1) -> "pd.DataFrame":
    """
    Build the output grid exactly matching the format:
 
        Row 0 : 1 Hour  peak per slot
        Row 1 : 30 Min  peak per slot
        Row 2 : 15 Min  peak per slot
        Row 3 : 5 Min   peak per slot
        Row 4 : Task    (minute timestamps)
        Row 5+: each task headcount per minute
        Last  : SUM row
 
    interval_min controls the column resolution (default 1 = every minute).
    """
    import pandas as pd
 
    if not timelines:
        return pd.DataFrame()
 
    # Time labels for columns
    time_labels = [
        f"{m // 60:02d}:{m % 60:02d}"
        for m in range(0, MINUTES_IN_DAY, interval_min)
    ]
    n_cols = len(time_labels)
 
    rows = {}
 
    # Aggregate each interval band
    for label, band in [("1 Hour", 60), ("30 Mins", 30), ("15 Mins", 15), ("5 Mins", 5)]:
        band_peaks = []
        # Sum across all tasks first, then aggregate
        combined = np.zeros(MINUTES_IN_DAY, dtype=int)
        for t_data in timelines.values():
            combined += t_data["counts"]
 
        for i in range(0, MINUTES_IN_DAY, interval_min):
            bucket = combined[i : i + band]
            band_peaks.append(int(bucket.max()) if len(bucket) > 0 else 0)
 
        rows[label] = band_peaks[:n_cols]
 
    # Task header row
    rows["Task"] = time_labels
 
    # Each task row
    task_arrays = {}
    for task_name, t_data in timelines.items():
        arr = t_data["counts"]
        if interval_min == 1:
            vals = arr.tolist()
        else:
            vals = aggregate_peaks(arr, interval_min).tolist()
        rows[task_name] = vals[:n_cols]
        task_arrays[task_name] = vals
 
    # SUM row
    sum_row = np.zeros(n_cols, dtype=int)
    for vals in task_arrays.values():
        sum_row += np.array(vals[:n_cols])
    rows["SUM"] = sum_row.tolist()
 
    df = pd.DataFrame(rows).T
    df.columns = time_labels
    return df
 
 
 
def smooth_timeline(counts: np.ndarray, window_min: int) -> np.ndarray:
    """
    Smooth a 1-min resolution headcount array using rolling maximum.
 
    For each minute t, the smoothed value = max(counts[t : t + window_min])
 
    This ensures if you need X staff at any point in the next `window_min`
    minutes, you deploy X right now and hold it — making it a realistic
    deployable schedule.
 
    Works for any allocation type — Single, Multi, Static.
    Currently applied to Multi Flight (Check-in) only.
 
    Parameters
    ----------
    counts     : 1-min resolution headcount array (length 1440)
    window_min : smoothing window in minutes (e.g. 30)
 
    Returns
    -------
    smoothed np.ndarray of same length
    """
    n        = len(counts)
    smoothed = np.zeros(n, dtype=int)
 
    for t in range(n):
        end              = min(t + window_min, n)
        smoothed[t]      = int(counts[t: end].max())
 
    return smoothed
 
 
 
 
 
def rolling_average(counts: np.ndarray, window_min: int,
                    avg_type: str = "centered") -> np.ndarray:
    """
    Rolling average smoothing — cost efficient deployment curve.
    Reusable for Single, Multi, Static allocations.
 
    avg_type:
        centered   : N/2 mins before and after current minute
        lookahead  : current minute to t+N
    """
    n        = len(counts)
    smoothed = np.zeros(n, dtype=int)
    half     = window_min // 2
 
    for t in range(n):
        if avg_type == "centered":
            start = max(0, t - half)
            end   = min(n, t + half + 1)
        else:
            start = t
            end   = min(n, t + window_min)
 
        window = counts[start:end]
        if len(window) > 0:
            smoothed[t] = int(np.ceil(np.mean(window)))
 
    return smoothed
 
 
def rolling_maximum(counts: np.ndarray, window_min: int) -> np.ndarray:
    """
    Rolling maximum smoothing — safety first deployment curve.
    Reusable for Single, Multi, Static allocations.
    """
    n        = len(counts)
    smoothed = np.zeros(n, dtype=int)
 
    for t in range(n):
        end         = min(t + window_min, n)
        smoothed[t] = int(counts[t:end].max())
 
    return smoothed



def apply_cap(counts: np.ndarray,
              min_counters: int,
              max_counters: int) -> np.ndarray:
    """
    Apply min/max counter constraints to a headcount array.
    Only clips non-zero values — zero minutes stay zero.
    Reusable for Single, Static allocations in future.
 
    Parameters
    ----------
    counts       : 1-min resolution headcount array
    min_counters : minimum counters when check-in is open
    max_counters : maximum physical counters available at station
    """
    result = counts.copy()
    # Only apply floor where check-in is actually open (counts > 0)
    active = result > 0
    result[active] = np.clip(result[active], min_counters, max_counters)
    return result





def bucket_minimum(counts: np.ndarray, bucket_size: int) -> np.ndarray:
    """
    Bucket Minimum smoothing.
    Splits timeline into fixed buckets and takes the MINIMUM value
    of each bucket — most cost efficient but risks under-staffing
    during spikes within the bucket.
 
    Warning: Use with caution for safety-critical operations.
    Reusable for Single/Static allocations in future.
 
    Parameters
    ----------
    counts      : 1-min resolution headcount array
    bucket_size : bucket size in minutes (e.g. 5, 15, 30)
    """
    n      = len(counts)
    result = np.zeros(n, dtype=int)
 
    for i in range(0, n, bucket_size):
        bucket     = counts[i: i + bucket_size]
        # Only apply minimum to active buckets (where any value > 0)
        if bucket.max() > 0:
            bucket_min = int(bucket[bucket > 0].min())
            result[i: i + bucket_size] = bucket_min
 
    return result
 
 
 