"""
shared/ui.py
Global UI styling — navbar + CSS applied to every page.
Call apply_global_styles() at the top of every page.
"""

import streamlit as st
import base64
import os


def _get_logo_base64() -> str:
    logo_path = os.path.join(
        os.path.dirname(__file__), "..", "assets", "indigo_logo.png"
    )
    logo_path = os.path.normpath(logo_path)
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""


def apply_global_styles():
    """
    Inject global CSS and navbar into the current page.
    Call at the top of every page after set_page_config.
    """
    logo_b64 = _get_logo_base64()
    logo_html = (
        f'<img src="data:image/png;base64,{logo_b64}" '
        f'style="height:80px; object-fit:contain;" alt="IndiGo">'
        if logo_b64
        else '<div style="font-size:26px; font-weight:900; '
             'color:#003580; letter-spacing:2px;">6E</div>'
    )

    st.markdown(f"""
<style>

/* ── Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Global font ── */
html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif;
}}

/* ── Hide default Streamlit header and footer ── */
#MainMenu {{visibility: hidden;}}
footer    {{visibility: hidden;}}
header    {{visibility: hidden;}}

/* ── Sidebar background ── */
[data-testid="stSidebar"] {{
    background-color: #003580 !important;
    border-right: none !important;
}}

/* ── Sidebar all text white ── */
[data-testid="stSidebar"] * {{
    color: #FFFFFF !important;
}}






/* ── Sidebar nav links ── */
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
    background-color: transparent !important;
    border-radius: 8px !important;
    margin: 2px 8px !important;
    padding: 8px 12px !important;
    color: #FFFFFF !important;
    font-weight: 400 !important;
    transition: background-color 0.2s ease !important;
}}



[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{
    background-color: rgba(255,255,255,0.15) !important;
}}

[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
    background-color: #0066CC !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
}}

/* ── Sidebar icons ── */
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] svg {{
    fill: #FFFFFF !important;
    stroke: #FFFFFF !important;
}}

/* ── Sidebar text elements ── */
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label {{
    color: #FFFFFF !important;
}}

/* ── Sidebar widgets ── */
[data-testid="stSidebar"] .stSelectbox > div > div {{
    background-color: rgba(255,255,255,0.1) !important;
    color: #FFFFFF !important;
    border-color: rgba(255,255,255,0.3) !important;
}}

/* ── Navbar ── */
.navbar {{
    display         : flex;
    align-items     : center;
    justify-content : space-between;
    padding         : 10px 24px;
    background-color: #FFFFFF;
    border-bottom   : 3px solid #003580;
    margin-bottom   : 16px;
}}

.navbar-left {{
    display    : flex;
    align-items: center;
    gap        : 14px;
}}

.navbar-title-main {{
    font-size  : 19px;
    font-weight: 700;
    color      : #003580;
    line-height: 1.2;
}}

.navbar-title-sub {{
    font-size     : 11px;
    font-weight   : 400;
    color         : #666666;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}}

.navbar-badge {{
    background-color: #003580;
    color           : #FFFFFF;
    padding         : 4px 10px;
    border-radius   : 12px;
    font-size       : 11px;
    font-weight     : 600;
    letter-spacing  : 0.5px;
}}

/* ── Main content padding ── */
.main .block-container {{
    padding-top: 0.5rem !important;
}}

/* ── Metric cards ── */
[data-testid="stMetric"] {{
    background-color: #F8FAFF;
    border          : 1px solid #E0E8F5;
    border-radius   : 10px;
    padding         : 12px 16px;
}}

[data-testid="stMetricLabel"] {{
    color    : #666666 !important;
    font-size: 12px !important;
}}

[data-testid="stMetricValue"] {{
    color      : #003580 !important;
    font-weight: 700 !important;
}}

/* ── Buttons ── */
.stButton > button {{
    background-color: #003580 !important;
    color           : #FFFFFF !important;
    border          : none !important;
    border-radius   : 8px !important;
    font-weight     : 600 !important;
    padding         : 8px 20px !important;
    transition      : background-color 0.2s ease !important;
}}

.stButton > button:hover {{
    background-color: #0066CC !important;
    color           : #FFFFFF !important;
}}

/* ── Tabs ── */
[data-testid="stTabs"] [data-baseweb="tab"] {{
    color      : #003580 !important;
    font-weight: 500 !important;
}}

[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {{
    border-bottom-color: #003580 !important;
    font-weight        : 700 !important;
}}

/* ── Expander ── */
[data-testid="stExpander"] {{
    border       : 1px solid #E0E8F5 !important;
    border-radius: 8px !important;
}}

/* ── Divider ── */
hr {{
    border-color: #E0E8F5 !important;
}}

/* ── Dataframe ── */
[data-testid="stDataFrame"] {{
    border-radius: 8px !important;
    overflow     : hidden !important;
}}

/* ── Success/Info/Warning ── */
[data-testid="stAlert"] {{
    border-radius: 8px !important;
}}

</style>

<!-- Navbar -->
<div class="navbar">
    <div class="navbar-left">
        {logo_html}
        <div>
            <div class="navbar-title-main">Resource Planning</div>
            <div class="navbar-title-sub">AO&CS · Manpower Planning Tool</div>
        </div>
    </div>
    <div>
        <span class="navbar-badge">✈️ Tier 2 Stations</span>
    </div>
</div>
""", unsafe_allow_html=True)