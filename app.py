"""
app.py — Entry point for the Manpower Planner.
Run with: streamlit run app.py
"""

import streamlit as st
import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from shared.session_state import init_session_state

from shared.ui import apply_global_styles



st.set_page_config(
    page_title="Resource Planner | AO&CS",
    page_icon="✈️",
    layout="wide",
)

init_session_state()
apply_global_styles()

st.title("✈️ Resource Planning Tool")
st.markdown("---")

st.markdown("""
Welcome to the **AO&CS Manpower Planning Tool**.

Use the sidebar to navigate through the planning steps:

| Step | Page | Description |
|------|------|-------------|
| 1 | 📁 Upload Schedule | Upload flight schedule, select station & day |
| 2 | 📋 Single Flight Rules | Configure and compute single-flight allocations (Ramp, Boarding Gate, etc.) |
| 3 | 👥 Multi Flight Rules | Configure check-in and multi-flight allocations *(coming soon)* |
| 4 | 📌 Static Tasks | Add fixed-time staffing tasks *(coming soon)* |
| 5 | 📤 Export | Download full Excel report for all days *(coming soon)* |

---
### Getting Started
1. Go to **Upload Schedule** and upload your flight schedule Excel/CSV
2. Select the **station** and **day of week** you want to plan for
3. Proceed through each allocation type
4. Export the final headcount report

---
> **Tip:** All rule parameters are configurable — no code changes needed for offsets, load factors, or processing times.
""")

st.info("👈 Start with **Upload Schedule** in the sidebar.")


