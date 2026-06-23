"""
flight_classifier.py
Parses and classifies flights from the uploaded schedule.

Classification rules:
  - Arr Time from Prev Sta == "Base" (case-insensitive)  → BASE
  - AOG time > 90 minutes                                 → BASE
  - AOG time <= 90 minutes                                → TURN

AOG time = Dept Time - Arr Time from Prev Sta  (same calendar day assumed)

Overnight awareness:
  Windows that cross midnight are flagged so the timeline engine
  can split them across Day N and Day N+1.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


AOG_THRESHOLD_MIN = 90

# Day-of-week frequency mapping: '1'=Monday ... '7'=Sunday
FREQ_DAY_MAP = {
    "1": "Monday",
    "2": "Tuesday",
    "3": "Wednesday",
    "4": "Thursday",
    "5": "Friday",
    "6": "Saturday",
    "7": "Sunday",
}
DAY_NUM_MAP = {v: k for k, v in FREQ_DAY_MAP.items()}  # reverse


# ── Time helpers ──────────────────────────────────────────────────────────────

def _parse_time_to_minutes(val) -> int | None:
    """
    Convert a time value to minutes-since-midnight.
    Accepts: 'HH:MM', 'HH:MM:SS', datetime.time, float (Excel serial).
    Returns None if unparseable.
    """
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None

    if isinstance(val, str):
        val = val.strip()
        if val.lower() in ("base", ""):
            return None
        for fmt in ("%H:%M:%S", "%H:%M"):
            try:
                t = datetime.strptime(val, fmt)
                return t.hour * 60 + t.minute
            except ValueError:
                continue
        return None

    # pandas Timestamp or datetime
    if hasattr(val, "hour"):
        return val.hour * 60 + val.minute

    # Excel numeric time (fraction of day)
    if isinstance(val, (int, float)):
        total_minutes = round(float(val) * 24 * 60)
        return total_minutes % 1440

    return None


def _is_base_literal(val) -> bool:
    """Return True if the arr_time field literally says 'Base'."""
    if isinstance(val, str) and val.strip().lower() == "base":
        return True
    return False


def _compute_aog(arr_min: int, dept_min: int) -> int:
    """
    AOG = dept_min - arr_min.
    Handles overnight: if result is negative, add 1440.
    """
    diff = dept_min - arr_min
    if diff < 0:
        diff += 1440
    return diff


# ── Frequency parser ──────────────────────────────────────────────────────────

def parse_frequency(freq_val) -> list[str]:
    """
    Parse frequency field like '1234567' or '1.3.5.7' into list of day codes.
    Returns list of single-char strings e.g. ['1','2','3','4','5','6','7'].
    """
    if freq_val is None:
        return []
    s = str(freq_val).replace(".", "").replace(" ", "").replace(",", "")
    return [c for c in s if c in FREQ_DAY_MAP]


def flight_runs_on_day(freq_val, day_num: str) -> bool:
    """Return True if this flight operates on the given day_num ('1'-'7')."""
    return day_num in parse_frequency(freq_val)


# ── Main classifier ───────────────────────────────────────────────────────────

def classify_flights(df: pd.DataFrame, station: str, day_num: str, aog_threshold:int = 90) -> pd.DataFrame:
    """
    Filter and classify flights for a given station and day.

    Parameters
    ----------
    df       : raw uploaded DataFrame
    station  : IATA station code e.g. 'VTZ'
    day_num  : '1' (Mon) … '7' (Sun)

    Returns
    -------
    DataFrame with added columns:
        arr_min       int   arrival minutes since midnight (NaN if base literal)
        dept_min      int   departure minutes since midnight
        aog_min       int   aircraft-on-ground duration in minutes
        flight_type   str   'BASE' or 'TURN'
        day_num       str   the day this record belongs to ('1'-'7')
    """

    # ── 1. Normalise column names (strip whitespace) ──────────────────────────
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    # ── 2. Filter by station ──────────────────────────────────────────────────
    station_col = _find_col(df, ["Dept Sta", "DeptSta", "dept_sta", "Dept_Sta"])
    if station_col is None:
        raise ValueError("Cannot find 'Dept Sta' column in uploaded file.")
    df = df[df[station_col].astype(str).str.strip().str.upper() == station.upper()].copy()

    # ── 3. Filter by day of week ──────────────────────────────────────────────
    freq_col = _find_col(df, ["Frequency", "frequency", "Freq"])
    if freq_col is None:
        raise ValueError("Cannot find 'Frequency' column in uploaded file.")
    df = df[df[freq_col].apply(lambda x: flight_runs_on_day(x, day_num))].copy()

    if df.empty:
        return df

    # ── 4. Parse times ────────────────────────────────────────────────────────
    arr_col  = _find_col(df, ["Arr Time From Prev Sta", "ArrTimeFromPrevSta",
                               "Arr Time from Prev Sta", "arr_time"])
    dept_col = _find_col(df, ["Dept Time", "DeptTime", "dept_time"])

    if arr_col is None or dept_col is None:
        raise ValueError("Cannot find arrival or departure time columns.")

    df["_is_base_literal"] = df[arr_col].apply(_is_base_literal)
    df["arr_min"]  = df[arr_col].apply(
        lambda v: None if _is_base_literal(v) else _parse_time_to_minutes(v)
    )
    df["dept_min"] = df[dept_col].apply(_parse_time_to_minutes)

    # ── 5. Compute AOG and classify ───────────────────────────────────────────
    def _classify_row(row):
        if row["_is_base_literal"]:
            return None, "BASE"
        arr  = row["arr_min"]
        dept = row["dept_min"]
        if arr is None or dept is None:
            return None, "UNKNOWN"
        aog = _compute_aog(int(arr), int(dept))
        flight_type = "BASE" if aog > aog_threshold else "TURN"
        return aog, flight_type

    results = df.apply(_classify_row, axis=1, result_type="expand")
    df["aog_min"]     = results[0]
    df["flight_type"] = results[1]
    df["day_num"]     = day_num

    # ── 6. Drop helper column ─────────────────────────────────────────────────
    df.drop(columns=["_is_base_literal"], inplace=True)

    # ── 7. Reset index ────────────────────────────────────────────────────────
    df.reset_index(drop=True, inplace=True)

    return df


# ── Utility ───────────────────────────────────────────────────────────────────

def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """Return the first matching column name (case-insensitive)."""
    cols_lower = {c.lower(): c for c in df.columns}
    for candidate in candidates:
        if candidate.lower() in cols_lower:
            return cols_lower[candidate.lower()]
    return None


def get_stations(df: pd.DataFrame) -> list[str]:
    """Extract unique station codes from the Dept Sta column."""
    df.columns = [str(c).strip() for c in df.columns]
    col = _find_col(df, ["Dept Sta", "DeptSta", "dept_sta"])
    if col is None:
        return []
    return sorted(df[col].dropna().astype(str).str.strip().str.upper().unique().tolist())


def get_available_days(df: pd.DataFrame, station: str) -> list[str]:
    """
    Return day numbers ('1'-'7') that have at least one flight
    for the given station.
    """
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    station_col = _find_col(df, ["Dept Sta", "DeptSta"])
    freq_col    = _find_col(df, ["Frequency", "frequency"])
    if station_col is None or freq_col is None:
        return list(FREQ_DAY_MAP.keys())

    filtered = df[df[station_col].astype(str).str.strip().str.upper() == station.upper()]
    days = set()
    for freq in filtered[freq_col].dropna():
        days.update(parse_frequency(freq))
    return sorted(days)
