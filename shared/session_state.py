"""
session_state.py
Centralized session state keys and initializer.
All pages read/write through these keys only.
"""

import streamlit as st
import pandas as pd
import json
import os

# ── Key constants ────────────────────────────────────────────────────────────
KEY_RAW_FLIGHTS       = "raw_flights"          # DataFrame: parsed upload
KEY_FILTERED_FLIGHTS  = "filtered_flights"     # DataFrame: station+day filtered & classified
KEY_SELECTED_STATION  = "selected_station"     # str
KEY_SELECTED_DAY      = "selected_day"         # int 1-7
KEY_RULES             = "rules_df"             # DataFrame: rule config table
KEY_STATIC_TASKS      = "static_tasks"         # list of dicts
KEY_TIMELINES         = "timelines"            # dict: {task_name: {day: np.array}}
KEY_EQUIPMENT_CAP     = "equipment_capacity"   # dict

KEY_CHECKIN_BUCKET_SIZE = "checkin_bucket_size"


# Add these keys at the top with the others
KEY_CHECKIN_VIEW_MODE      = "checkin_view_mode"
KEY_CHECKIN_WINDOW         = "checkin_window_min"
KEY_CHECKIN_APPLY_CAP      = "checkin_apply_cap"
KEY_CHECKIN_MIN_COUNTERS   = "checkin_min_counters"
KEY_CHECKIN_MAX_COUNTERS   = "checkin_max_counters"
KEY_AOG_THRESHOLD = "aog_threshold"

KEY_DEPT_GROUP_MAP = "dept_group_map"
KEY_STATIC_DEPT_MAP = "static_dep_map"


def init_session_state():
    """Call once at the top of every page."""

    if KEY_RAW_FLIGHTS not in st.session_state:
        st.session_state[KEY_RAW_FLIGHTS] = None

    if KEY_FILTERED_FLIGHTS not in st.session_state:
        st.session_state[KEY_FILTERED_FLIGHTS] = None

    if KEY_SELECTED_STATION not in st.session_state:
        st.session_state[KEY_SELECTED_STATION] = None

    if KEY_SELECTED_DAY not in st.session_state:
        st.session_state[KEY_SELECTED_DAY] = 1

    if KEY_RULES not in st.session_state:
        _load_default_rules()

    if KEY_STATIC_TASKS not in st.session_state:
        st.session_state[KEY_STATIC_TASKS] = []

    if KEY_TIMELINES not in st.session_state:
        st.session_state[KEY_TIMELINES] = {}

    if KEY_EQUIPMENT_CAP not in st.session_state:
        _load_equipment_capacity()
        
    #########
    if KEY_CHECKIN_VIEW_MODE not in st.session_state:
        st.session_state[KEY_CHECKIN_VIEW_MODE] = "Raw"
 
    if KEY_CHECKIN_WINDOW not in st.session_state:
        st.session_state[KEY_CHECKIN_WINDOW] = 30
 
    if KEY_CHECKIN_APPLY_CAP not in st.session_state:
        st.session_state[KEY_CHECKIN_APPLY_CAP] = False
 
    if KEY_CHECKIN_MIN_COUNTERS not in st.session_state:
        st.session_state[KEY_CHECKIN_MIN_COUNTERS] = 1
 
    if KEY_CHECKIN_MAX_COUNTERS not in st.session_state:
        st.session_state[KEY_CHECKIN_MAX_COUNTERS] = 50
        
    if KEY_CHECKIN_BUCKET_SIZE not in st.session_state:
        st.session_state[KEY_CHECKIN_BUCKET_SIZE] = 15
    if KEY_AOG_THRESHOLD not in st.session_state:
        st.session_state[KEY_AOG_THRESHOLD] = 90
    if KEY_DEPT_GROUP_MAP not in st.session_state:
        st.session_state[KEY_DEPT_GROUP_MAP] = {}
    if KEY_STATIC_DEPT_MAP not in st.session_state:
        st.session_state[KEY_STATIC_DEPT_MAP] = {}


def _load_default_rules():
    path = os.path.join(os.path.dirname(__file__), "..", "data", "default_rules.csv")
    path = os.path.normpath(path)
    if os.path.exists(path):
        st.session_state[KEY_RULES] = pd.read_csv(path)
    else:
        st.session_state[KEY_RULES] = pd.DataFrame(columns=[
            "Department", "Task Name", "Description",
            "Orientation", "Duration_Ref", "End_Ref",
            "Duration_Start_Offset_Min", "Duration_End_Offset_Min", "Remarks"
        ])


def _load_equipment_capacity():
    path = os.path.join(os.path.dirname(__file__), "..", "data", "equipment_capacity.json")
    path = os.path.normpath(path)
    if os.path.exists(path):
        with open(path) as f:
            st.session_state[KEY_EQUIPMENT_CAP] = json.load(f)
    else:
        st.session_state[KEY_EQUIPMENT_CAP] = {}
