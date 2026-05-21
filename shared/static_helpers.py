"""
static_helpers.py
Shared helpers for static task timeline building.
Used by both 3_Static_Tasks.py and 4_Export.py.
"""

import numpy as np
MINUTES_IN_DAY = 1440  # avoid circular/path import issues


def time_to_minutes(t: str):
    """Convert HH:MM string to minutes since midnight. Returns None if invalid."""
    try:
        t = str(t).strip()
        h, m = t.split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return None


def build_static_timelines(tasks: list[dict]) -> dict:
    """
    Build per-task timeline arrays from static task list.

    Each task dict:
        { Task Name, Description, Start Time, End Time, Headcount }

    Handles overnight splits automatically:
        23:00 → 02:00 becomes:
            counts[23*60 : 1440]   += headcount   (this day)
            spillover[0 : 2*60+1]  += headcount   (next day)

    Returns same structure as build_timelines():
        {
          task_name: {
            "counts"  : np.ndarray(1440),
            "spillover": np.ndarray(1440),
            "windows" : list[dict],
          }
        }
    """
    result = {}

    for task in tasks:
        name      = str(task.get("Task Name", "")).strip()
        start_str = str(task.get("Start Time", "")).strip()
        end_str   = str(task.get("End Time", "")).strip()

        try:
            headcount = int(task.get("Headcount", 1))
        except (ValueError, TypeError):
            headcount = 1

        if not name:
            continue

        start_min = time_to_minutes(start_str)
        end_min   = time_to_minutes(end_str)

        if start_min is None or end_min is None:
            continue

        if name not in result:
            result[name] = {
                "counts"  : np.zeros(MINUTES_IN_DAY, dtype=int),
                "spillover": np.zeros(MINUTES_IN_DAY, dtype=int),
                "windows" : [],
            }

        overnight = end_min < start_min

        if overnight:
            # This day: start_min → 23:59
            result[name]["counts"][start_min: MINUTES_IN_DAY] += headcount
            # Next day spillover: 00:00 → end_min
            result[name]["spillover"][0: end_min + 1] += headcount
        else:
            result[name]["counts"][start_min: end_min + 1] += headcount

        result[name]["windows"].append({
            "start"    : start_str,
            "end"      : end_str,
            "headcount": headcount,
            "overnight": overnight,
        })

    return result
