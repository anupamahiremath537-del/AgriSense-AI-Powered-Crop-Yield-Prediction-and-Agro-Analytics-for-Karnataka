import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.chatbot import ask
from src.config import MODEL_PATH
from src.db import (
    clear_chat_history,
    crop_with_weather,
    fetch_annual_rainfall,
    fetch_chat_history,
    fetch_district_climate_profile,
    fetch_land_use_by_zone,
    fetch_market_profitability,
    fetch_prediction_logs,
    fetch_top_districts_for_crop,
    log_prediction,
    read_table,
    save_chat_message,
)
from src.auth_ui import render_auth_page
from src.user_db import sign_out_user
from src.translations import (
    t, crop_label, district_label, zone_label, soil_label,
    season_label, get_months, get_crop_options, get_district_options
)
from src.export_service import render_dashboard_export_bar
from src.karnataka_geomap import render_karnataka_map_page
from src.weather_service import render_live_weather_card

st.set_page_config(page_title="AgriSense Karnataka · ಅಗ್ರಿಸೆನ್ಸ್", page_icon="🌾", layout="wide")

# ---------------------------------------------------------------------------
# Continuous Authentication Gate: Display AgriLogin first
# ---------------------------------------------------------------------------
if not render_auth_page():
    st.stop()

PAL = ["#1E3A8A", "#2563EB", "#0284C7", "#0EA5E9", "#38BDF8", "#059669", "#7C3AED", "#F59E0B"]
AGRI_BLUES = ["#38BDF8", "#0EA5E9", "#2563EB", "#1D4ED8", "#1E3A8A", "#0A1128"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Indicative average cultivation cost benchmarks (Rs/ha) covering seed, fertilizer, irrigation, labor & harvest
DEFAULT_COST_PER_HA = {
    "Arecanut": 220000.0, "Tomato": 165000.0, "Sugarcane": 145000.0, "Coffee": 110000.0,
    "Cotton": 68000.0, "Paddy": 62000.0, "Cashew": 58000.0, "Groundnut": 52000.0,
    "Maize": 48000.0, "Redgram": 40000.0, "Sunflower": 40000.0, "Bengalgram": 38000.0,
    "Ragi": 38000.0, "Jowar": 32000.0,
}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Kannada:wght@400;600;700&family=Poppins:wght@400;600;700&display=swap');
html, body, [class*="css"] {font-family:'Poppins', 'Noto Sans Kannada', sans-serif;}
.stApp {background: linear-gradient(180deg, #F8FAFC 0%, #EDF2F7 100%);}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0A1128 0%, #101F42 55%, #1C2E5E 100%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
[data-testid="stSidebar"] * {color: #F8FAFC !important;}
/* Top-Right Language Switcher Pill Styling */
div.st-key-top_btn_lang_en button,
div.st-key-top_btn_lang_kn button {
    border-radius: 24px !important;
    padding: 6px 14px !important;
    font-size: 0.88rem !important;
    font-weight: 700 !important;
    min-height: 40px !important;
    height: 40px !important;
    text-align: center !important;
    justify-content: center !important;
    transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
}
div.st-key-top_btn_lang_en button[kind="primary"],
div.st-key-top_btn_lang_kn button[kind="primary"] {
    background: linear-gradient(135deg, #0A1128 0%, #1E3A8A 100%) !important;
    color: #FFFFFF !important;
    border: 1.5px solid #1E3A8A !important;
    box-shadow: 0 4px 14px rgba(30, 58, 138, 0.28) !important;
}
div.st-key-top_btn_lang_en button[kind="secondary"],
div.st-key-top_btn_lang_kn button[kind="secondary"] {
    background: #FFFFFF !important;
    color: #334155 !important;
    border: 1.5px solid #CBD5E1 !important;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05) !important;
}
div.st-key-top_btn_lang_en button[kind="secondary"]:hover,
div.st-key-top_btn_lang_kn button[kind="secondary"]:hover {
    border-color: #1E3A8A !important;
    color: #1E3A8A !important;
    background: #F1F5F9 !important;
    transform: translateY(-1px) !important;
}
.hero {
    background: linear-gradient(135deg, #0A1128 0%, #101F42 40%, #1E3A8A 75%, #2563EB 100%);
    background-size: 200% 200%;
    animation: g 10s ease infinite;
    padding: 30px 36px;
    border-radius: 20px;
    color: #F8FAFC;
    box-shadow: 0 10px 30px rgba(10, 17, 40, 0.25);
    border: 1px solid rgba(255, 255, 255, 0.12);
    margin-bottom: 18px;
}
@keyframes g {0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
.hero h1 {margin:0; font-size:2.4rem; color:#FFFFFF !important; font-weight:700;}
.hero p {margin:6px 0 0; font-size:1.05rem; color:#E2E8F0 !important; opacity:.95;}
.kpi {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 18px;
    text-align: center;
    box-shadow: 0 4px 20px rgba(15, 23, 42, 0.06);
    transition: .2s;
}
.kpi:hover {transform:translateY(-4px); box-shadow:0 10px 24px rgba(15, 23, 42, 0.12);}
.kpi .ic {font-size:2rem;}
.kpi .v {font-size:1.7rem; font-weight:700; color:#0F172A;}
.kpi .l {font-size:.85rem; color:#64748B; font-weight:500;}
.pick {
    background: linear-gradient(120deg, #EDF4FF 0%, #F8FAFC 100%);
    border-left: 8px solid #1E3A8A;
    border-top: 1px solid #DBEAFE;
    border-right: 1px solid #DBEAFE;
    border-bottom: 1px solid #DBEAFE;
    padding: 16px 20px;
    border-radius: 14px;
    font-size: 1.1rem;
    color: #0F172A;
    box-shadow: 0 4px 16px rgba(30, 58, 138, 0.08);
}
/* Highlighted Filter Sections Across All Pages */
div[class*="st-key-filter_box"] {
    background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFC 55%, #F0F7FF 100%) !important;
    border: 1.5px solid #93C5FD !important;
    border-left: 6px solid #2563EB !important;
    border-radius: 16px !important;
    box-shadow: 0 6px 22px rgba(37, 99, 235, 0.08), 0 1px 3px rgba(0, 0, 0, 0.04) !important;
    padding: 16px 20px 14px 20px !important;
    margin-bottom: 20px !important;
    transition: all 0.25s ease-in-out !important;
}
div[class*="st-key-filter_box"]:hover {
    border-color: #60A5FA !important;
    border-left-color: #1D4ED8 !important;
    box-shadow: 0 8px 28px rgba(37, 99, 235, 0.14) !important;
}
div[class*="st-key-filter_box"] label,
div[class*="st-key-filter_box"] label p {
    font-weight: 700 !important;
    color: #1E3A8A !important;
    font-size: 0.95rem !important;
    letter-spacing: 0.2px !important;
}
div[class*="st-key-filter_box"] div[data-testid="stSlider"] {
    padding-top: 4px !important;
}
div[class*="st-key-filter_box"] div[data-baseweb="select"] {
    border-radius: 10px !important;
    border-color: #93C5FD !important;
    box-shadow: 0 1px 4px rgba(37, 99, 235, 0.06) !important;
}
div[class*="st-key-filter_box"] div.stButton > button {
    border-radius: 10px !important;
    font-weight: 700 !important;
    border: 1.5px solid #93C5FD !important;
    background: #FFFFFF !important;
    color: #1E3A8A !important;
    box-shadow: 0 2px 6px rgba(37, 99, 235, 0.08) !important;
    transition: all 0.2s ease !important;
}
div[class*="st-key-filter_box"] div.stButton > button:hover {
    background: #2563EB !important;
    color: #FFFFFF !important;
    border-color: #2563EB !important;
}
h2, h3 {color:#0A1128 !important; font-weight:700;}
/* Styled button-like tabs across Crop Analytics, Weather & Soil, Markets, Predict & Recommend */
.stTabs [data-baseweb="tab-list"] {
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 10px !important;
    background: rgba(226, 232, 240, 0.55) !important;
    padding: 8px !important;
    border-radius: 14px !important;
    border: 1px solid #CBD5E1 !important;
    width: fit-content !important;
    max-width: 100% !important;
    margin-bottom: 14px !important;
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}
.stTabs [data-baseweb="tab"],
.stTabs button[data-baseweb="tab"] {
    background: #FFFFFF !important;
    color: #0F172A !important;
    border: 1.5px solid #93C5FD !important;
    border-radius: 10px !important;
    padding: 10px 18px !important;
    height: auto !important;
    min-height: 42px !important;
    margin: 0 !important;
    font-weight: 700 !important;
    font-size: 0.94rem !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06) !important;
    transition: all 0.2s ease !important;
    cursor: pointer !important;
}
.stTabs [data-baseweb="tab"] p,
.stTabs button[data-baseweb="tab"] p,
.stTabs [data-baseweb="tab"] span {
    color: inherit !important;
    font-weight: 700 !important;
    font-size: 0.94rem !important;
    margin: 0 !important;
}
.stTabs [data-baseweb="tab"]:hover,
.stTabs button[data-baseweb="tab"]:hover {
    background: #EFF6FF !important;
    border-color: #2563EB !important;
    color: #1E3A8A !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.16) !important;
}
.stTabs [aria-selected="true"],
.stTabs button[data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, #0A1128 0%, #1E3A8A 60%, #2563EB 100%) !important;
    color: #FFFFFF !important;
    border: 1.5px solid #1E3A8A !important;
    box-shadow: 0 4px 14px rgba(30, 58, 138, 0.35) !important;
}
.stTabs [aria-selected="true"] *,
.stTabs button[data-baseweb="tab"][aria-selected="true"] * {
    color: #FFFFFF !important;
}
[data-testid="stSidebar"] div.stButton > button {
    width: 100% !important;
    text-align: left !important;
    justify-content: flex-start !important;
    padding: 11px 16px !important;
    border-radius: 12px !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
    margin-bottom: 6px !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    background: rgba(255, 255, 255, 0.08) !important;
    color: #F8FAFC !important;
    transition: all 0.2s ease !important;
}
[data-testid="stSidebar"] div.stButton > button:hover {
    background: rgba(255, 255, 255, 0.18) !important;
    border-color: rgba(255, 255, 255, 0.6) !important;
    transform: translateX(4px);
    color: #FFFFFF !important;
}
[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
    background: #F8FAFC !important;
    border: 1px solid #FFFFFF !important;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3) !important;
}
[data-testid="stSidebar"] div.stButton > button[kind="primary"] * {
    color: #0A1128 !important;
    font-weight: 700 !important;
}
/* Floating round colored Ask AgriSense icon at bottom right */
.st-key-chat_fab_btn,
div.st-key-chat_fab_btn,
div[data-testid="stButton"].st-key-chat_fab_btn {
    position: fixed !important;
    bottom: 28px !important;
    right: 28px !important;
    z-index: 999999 !important;
    width: 64px !important;
    height: 64px !important;
    margin: 0 !important;
    padding: 0 !important;
}
.st-key-chat_fab_btn button,
div.st-key-chat_fab_btn button,
div[data-testid="stButton"].st-key-chat_fab_btn button,
.st-key-chat_fab_btn div button {
    width: 64px !important;
    height: 64px !important;
    min-width: 64px !important;
    min-height: 64px !important;
    max-width: 64px !important;
    max-height: 64px !important;
    border-radius: 50% !important;
    background: linear-gradient(135deg, #0A1128 0%, #1E3A8A 100%) !important;
    background-color: #1E3A8A !important;
    color: #F8FAFC !important;
    font-size: 28px !important;
    line-height: 1 !important;
    box-shadow: 0 6px 24px rgba(10, 17, 40, 0.5), 0 0 0 4px rgba(30, 58, 138, 0.25) !important;
    border: 3px solid #F8FAFC !important;
    cursor: pointer !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 0 !important;
    margin: 0 !important;
    transition: all 0.25s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
}
.st-key-chat_fab_btn button:hover,
div.st-key-chat_fab_btn button:hover {
    transform: scale(1.12) !important;
    box-shadow: 0 10px 30px rgba(10, 17, 40, 0.65), 0 0 0 6px rgba(37, 99, 235, 0.35) !important;
    background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%) !important;
}
.st-key-chat_fab_btn button:active,
div.st-key-chat_fab_btn button:active {
    transform: scale(0.92) !important;
}
.st-key-chat_fab_btn button *,
div.st-key-chat_fab_btn button * {
    color: #F8FAFC !important;
    font-size: 28px !important;
    line-height: 1 !important;
    margin: 0 !important;
    padding: 0 !important;
}
/* Mobile & Tablet Responsiveness */
.stApp, [data-testid="stAppViewContainer"] {
    overflow-x: hidden !important;
}
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"],
.js-plotly-plot {
    max-width: 100% !important;
}
@media (max-width: 768px) {
    .block-container {
        padding: 0.75rem 0.75rem 5.25rem 0.75rem !important;
    }
    .hero {
        padding: 18px 16px !important;
        border-radius: 14px !important;
        margin-bottom: 12px !important;
    }
    .hero h1 {
        font-size: 1.45rem !important;
        line-height: 1.25 !important;
    }
    .hero p {
        font-size: 0.88rem !important;
        line-height: 1.4 !important;
    }
    .kpi {
        padding: 12px 10px !important;
        border-radius: 12px !important;
        margin-bottom: 8px !important;
    }
    .kpi .ic {
        font-size: 1.5rem !important;
    }
    .kpi .v {
        font-size: 1.3rem !important;
    }
    .kpi .l {
        font-size: 0.8rem !important;
    }
    .pick {
        padding: 12px 14px !important;
        font-size: 0.95rem !important;
        border-left-width: 5px !important;
        border-radius: 12px !important;
    }
    div[class*="st-key-filter_box"] {
        padding: 12px 12px 10px 12px !important;
        border-radius: 12px !important;
        border-left-width: 4px !important;
        margin-bottom: 14px !important;
    }
    div[class*="st-key-filter_box"] label,
    div[class*="st-key-filter_box"] label p {
        font-size: 0.86rem !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        width: 100% !important;
        gap: 6px !important;
        padding: 6px !important;
        border-radius: 12px !important;
    }
    .stTabs [data-baseweb="tab"],
    .stTabs button[data-baseweb="tab"] {
        flex: 1 1 auto !important;
        padding: 8px 10px !important;
        min-height: 38px !important;
        font-size: 0.82rem !important;
        justify-content: center !important;
        text-align: center !important;
    }
    .stTabs [data-baseweb="tab"] p,
    .stTabs button[data-baseweb="tab"] p,
    .stTabs [data-baseweb="tab"] span {
        font-size: 0.82rem !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div.st-key-top_btn_lang_en) {
        flex-direction: row !important;
        gap: 8px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div.st-key-top_btn_lang_en) > div[data-testid="stColumn"] {
        flex: 1 1 50% !important;
        min-width: 0 !important;
        width: auto !important;
    }
    div.st-key-top_btn_lang_en button,
    div.st-key-top_btn_lang_kn button {
        padding: 4px 10px !important;
        font-size: 0.82rem !important;
        min-height: 36px !important;
        height: 36px !important;
    }
    .st-key-chat_fab_btn,
    div.st-key-chat_fab_btn,
    div[data-testid="stButton"].st-key-chat_fab_btn {
        bottom: 16px !important;
        right: 16px !important;
        width: 52px !important;
        height: 52px !important;
    }
    .st-key-chat_fab_btn button,
    div.st-key-chat_fab_btn button,
    div[data-testid="stButton"].st-key-chat_fab_btn button,
    .st-key-chat_fab_btn div button {
        width: 52px !important;
        height: 52px !important;
        min-width: 52px !important;
        min-height: 52px !important;
        max-width: 52px !important;
        max-height: 52px !important;
        font-size: 22px !important;
        border-width: 2.5px !important;
    }
    .st-key-chat_fab_btn button *,
    div.st-key-chat_fab_btn button * {
        font-size: 22px !important;
    }
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Language State & Top-Right Language Switcher
# ---------------------------------------------------------------------------
if "lang" not in st.session_state:
    st.session_state.lang = "en"
lang = st.session_state.lang

col_top_brand, col_top_lang = st.columns([3.8, 1.4])
with col_top_brand:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 8px; padding-top: 6px; margin-bottom: 4px;">
        <span style="font-size: 0.85rem; font-weight: 700; color: #475569; text-transform: uppercase; letter-spacing: 0.6px;">
            🏛️ ಕರ್ನಾಟಕ ಸರ್ಕಾರ · Department of Agriculture · Government of Karnataka
        </span>
    </div>
    """, unsafe_allow_html=True)
with col_top_lang:
    col_en, col_kn = st.columns(2)
    with col_en:
        if st.button("🇬🇧 English", key="top_btn_lang_en", use_container_width=True, type="primary" if lang == "en" else "secondary"):
            st.session_state.lang = "en"
            st.rerun()
    with col_kn:
        if st.button("🇮🇳 ಕನ್ನಡ", key="top_btn_lang_kn", use_container_width=True, type="primary" if lang == "kn" else "secondary"):
            st.session_state.lang = "kn"
            st.rerun()

st.markdown(f"""
<div class="hero">
    <h1>{t('hero_title', lang)}</h1>
    <p>{t('hero_sub', lang)}</p>
</div>
""", unsafe_allow_html=True)


@st.cache_data(ttl=3600)
def load():
    names = ["soil_profile", "land_use", "mandi_prices", "msp", "districts"]
    return (crop_with_weather(),) + tuple(read_table(n) for n in names)


@st.cache_data(ttl=3600)
def load_climate_monthly():
    return read_table("rainfall_monthly"), read_table("temperature_monthly")


@st.cache_data(ttl=3600)
def load_crop_costs() -> dict[str, float]:
    costs = dict(DEFAULT_COST_PER_HA)
    cdf = read_table("crops")
    if not cdf.empty and "crop" in cdf.columns and "est_cost_per_ha" in cdf.columns:
        for _, row in cdf.iterrows():
            costs[str(row["crop"])] = float(row["est_cost_per_ha"])
    return costs


crop_cost_map = load_crop_costs()


df, soil, land, price, msp, dist = load()
if df.empty:
    st.error("No data found. Run `python -m src.generate_data` (demo) or load real data (see README).")
    st.stop()
ly = int(df.start_year.max())


def kpi(col, icon, label, val, color):
    col.markdown(f'<div class="kpi" style="border-top:5px solid {color}"><div class="ic">{icon}</div>'
                 f'<div class="v">{val}</div><div class="l">{label}</div></div>', unsafe_allow_html=True)


def style(fig, h=400):
    fig.update_layout(template="plotly_white", height=h, margin=dict(l=10, r=10, t=55, b=10),
                      font=dict(family="Poppins, Noto Sans Kannada", color="#0F172A"),
                      title_font=dict(size=17, color="#0A1128"), legend_title_text="",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,0.92)")
    fig.update_xaxes(title_font_color="#0F172A", tickfont_color="#1E293B", gridcolor="rgba(148,163,184,0.28)")
    fig.update_yaxes(title_font_color="#0F172A", tickfont_color="#1E293B", gridcolor="rgba(148,163,184,0.28)")
    return fig


st.sidebar.markdown(f"## {t('hero_title', lang)}")
st.sidebar.markdown(f"<div style='margin-top: 14px; margin-bottom: 6px; font-size: 0.95rem; font-weight: 700; color: #FFFFFF;'>{'Navigate' if lang == 'en' else 'ಮೆನು'}</div>", unsafe_allow_html=True)

NAV_CONFIG = [
    ("overview", "🏠 Overview", "🏠 ಅವಲೋಕನ"),
    ("map", "🗺️ Karnataka Map", "🗺️ ಕರ್ನಾಟಕ ನಕ್ಷೆ"),
    ("crops", "🌾 Crop Analytics", "🌾 ಬೆಳೆ ವಿಶ್ಲೇಷಣೆ"),
    ("weather", "🌧️ Weather & Soil", "🌧️ ಹವಾಮಾನ ಮತ್ತು ಮಣ್ಣು"),
    ("markets", "💰 Markets", "💰 ಮಾರುಕಟ್ಟೆ ದರಗಳು"),
    ("predict", "🔮 Predict & Recommend", "🔮 ಬೆಳೆ ಇಳುವರಿ ಭವಿಷ್ಯ"),
]

if "page_id" not in st.session_state:
    st.session_state.page_id = "overview"

for pid, en_lbl, kn_lbl in NAV_CONFIG:
    active = (st.session_state.page_id == pid)
    label = kn_lbl if lang == "kn" else en_lbl
    if st.sidebar.button(label, key=f"nav_{pid}", use_container_width=True, type="primary" if active else "secondary"):
        st.session_state.page_id = pid
        st.rerun()

# ---------------------------------------------------------------------------
# Active Account & Sign Out (Positioned at Bottom of Sidebar)
# ---------------------------------------------------------------------------
st.sidebar.markdown("<div style='margin-top: 130px;'></div>", unsafe_allow_html=True)
st.sidebar.markdown("---")

user_info = st.session_state.get("current_user", {"username": "Farmer", "email": "farmer@karnataka.gov.in"})
u_name = user_info.get("username", "Farmer")
u_email = user_info.get("email", "")
act_acc_lbl = t("active_account", lang)

st.sidebar.markdown(f"""
<div style="background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.18); border-radius: 14px; padding: 12px 14px; margin-bottom: 10px;">
    <div style="font-size: 0.72rem; color: #93C5FD; text-transform: uppercase; letter-spacing: 0.5px; font-weight: 600;">{act_acc_lbl}</div>
    <div style="font-size: 1.05rem; font-weight: 700; color: #FFFFFF; margin-top: 2px;">👤 {u_name}</div>
    <div style="font-size: 0.8rem; color: #E2E8F0; opacity: 0.85; word-break: break-all;">📧 {u_email}</div>
</div>
""", unsafe_allow_html=True)

if st.sidebar.button(t("sign_out", lang), key="sidebar_signout", use_container_width=True):
    current_u = st.session_state.get("current_user") or {}
    sign_out_user(current_u.get("access_token"))
    st.session_state.authenticated = False
    st.session_state.current_user = None
    st.rerun()

page_id = st.session_state.page_id


# ---------------------------------------------------------------- Overview
if page_id == "overview":
    # 🌦️ Live Hyperlocal Weather & Monsoon Advisory Widget
    render_live_weather_card(default_district="Belagavi", lang=lang, key_prefix="ov_weather")

    export_container = st.container()

    # Highlighted Filter Section
    with st.container(key="filter_box_overview", border=True):
        ov_title = "🗓️ ರಾಜ್ಯ ಮಟ್ಟದ ವರ್ಷ ಫಿಲ್ಟರ್" if lang == "kn" else "🗓️ State-Wide Year Filter Control"
        ov_hint = "ಅಂಕಿಅಂಶಗಳನ್ನು ನವೀಕರಿಸಲು ವರ್ಷ ಬದಲಾಯಿಸಿ" if lang == "kn" else "Slide to change year and dynamically update all state KPIs & charts"
        ov_badge = "ಸಕ್ರಿಯ ಫಿಲ್ಟರ್" if lang == "kn" else "ACTIVE FILTER"
        st.html(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(147, 197, 253, 0.4); flex-wrap: wrap; gap: 6px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">🎛️</span>
                <span style="font-size: 0.92rem; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.5px;">{ov_title}</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 0.76rem; color: #64748B; font-weight: 500;">{ov_hint}</span>
                <span style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; letter-spacing: 0.5px; box-shadow: 0 2px 6px rgba(37,99,235,0.25);">⚡ {ov_badge}</span>
            </div>
        </div>
        """)
        yr = st.slider(t("year", lang), int(df.start_year.min()), ly, ly, key="ov_year_slider")

    with export_container:
        render_dashboard_export_bar("overview", df, dist, price, msp, soil, land, yr, lang=lang, extra_params={"year": yr})
        st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)

    f = df[df.start_year == yr]
    a, b, c, d = st.columns(4)
    kpi(a, "🌾", t("production_tonnes", lang), f"{f.production_t.sum():,.0f}", PAL[0])
    kpi(b, "📐", t("cultivated_area", lang), f"{f.area_ha.sum():,.0f}", PAL[1])
    kpi(c, "📍", t("districts_label", lang), f.district.nunique(), PAL[2])
    kpi(d, "🌱", t("crops_label", lang), f.crop.nunique(), PAL[3])
    st.write("")

    # Map Feature Promo Card
    c_map_banner, c_map_act = st.columns([3.2, 1.2])
    with c_map_banner:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #0A1128 0%, #1E3A8A 100%); padding: 18px 24px; border-radius: 16px; color: white; border: 1px solid rgba(255,255,255,0.15);">
            <div style="font-size: 0.75rem; text-transform: uppercase; color: #93C5FD; font-weight: 700; letter-spacing: 0.6px;">GIS Map Explorer</div>
            <div style="font-size: 1.35rem; font-weight: 700; color: #FFFFFF; margin-top: 2px;">{t('map_feature_title', lang)}</div>
            <div style="font-size: 0.92rem; color: #E2E8F0; margin-top: 4px;">{t('map_feature_desc', lang)}</div>
        </div>
        """, unsafe_allow_html=True)
    with c_map_act:
        st.write("")
        st.write("")
        if st.button(t("open_karnataka_map", lang), key="btn_goto_map_from_overview", type="primary", use_container_width=True):
            st.session_state.page_id = "map"
            st.rerun()

    st.write("")
    st.markdown(f"### {t('state_wide_patterns', lang)}")
    l, r = st.columns(2)
    top = df.groupby(["start_year", "crop"], as_index=False).area_ha.sum()
    keep = top.groupby("crop").area_ha.sum().nlargest(7).index
    top_plot = top[top.crop.isin(keep)].copy()
    if lang == "kn":
        top_plot["crop_display"] = top_plot["crop"].apply(lambda x: crop_label(x, "kn"))
    else:
        top_plot["crop_display"] = top_plot["crop"]
    l.plotly_chart(style(px.area(top_plot, x="start_year", y="area_ha", color="crop_display",
                                 title=t("top_crops_area", lang), color_discrete_sequence=PAL)), use_container_width=True)
    r.plotly_chart(style(px.treemap(f, path=["district", "crop"], values="area_ha", color="area_ha",
                                    color_continuous_scale=AGRI_BLUES, title=f"{t('cultivated_area_treemap', lang)} · {yr}")),
                   use_container_width=True)

    st.markdown(f"### {t('top_districts_title', lang)} ({yr})")
    top_dist = f.groupby("district", as_index=False).agg(
        production_t=("production_t", "sum"),
        area_ha=("area_ha", "sum")
    ).merge(dist, on="district")
    top_dist["yield_t_per_ha"] = (top_dist["production_t"] / top_dist["area_ha"].replace(0, float("nan"))).fillna(0).round(2)
    top_dist = top_dist.sort_values("production_t", ascending=False).head(10)
    top_dist_display = top_dist[["district", "zone", "production_t", "area_ha", "yield_t_per_ha"]].copy()
    if lang == "kn":
        top_dist_display["district"] = top_dist_display["district"].apply(lambda x: district_label(x, "kn"))
        top_dist_display["zone"] = top_dist_display["zone"].apply(lambda x: zone_label(x, "kn"))
        top_dist_display.columns = ["ಜಿಲ್ಲೆ (District)", "ವಲಯ (Zone)", "ಉತ್ಪಾದನೆ (ಟನ್‌ಗಳು)", "ವಿಸ್ತೀರ್ಣ (ಹೆಕ್ಟೇರ್)", "ಇಳುವರಿ (ಟನ್/ಹೆಕ್ಟೇರ್)"]
    else:
        top_dist_display.columns = ["District", "Zone", "Production (tonnes)", "Cultivated Area (ha)", "Avg Yield (t/ha)"]
    c2, c3, c4 = top_dist_display.columns[2], top_dist_display.columns[3], top_dist_display.columns[4]
    top_dist_display[c2] = top_dist_display[c2].map("{:,.0f}".format)
    top_dist_display[c3] = top_dist_display[c3].map("{:,.0f}".format)
    top_dist_display[c4] = top_dist_display[c4].map("{:.2f}".format)
    st.dataframe(top_dist_display, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------- Dedicated Karnataka Map Page
elif page_id == "map":
    rain_m, temp_m = load_climate_monthly()
    render_karnataka_map_page(df, dist, price, msp, soil, land, rain_m, temp_m, ly, lang=lang)

# ---------------------------------------------------------------- Crop analytics
elif page_id == "crops":
    export_container = st.container()

    # Highlighted Filter Section
    with st.container(key="filter_box_crops", border=True):
        crops_title = "🌾 ಬೆಳೆ ವಿಶ್ಲೇಷಣೆ ಫಿಲ್ಟರ್‌ಗಳು (ಬೆಳೆ & ವರ್ಷ)" if lang == "kn" else "🌾 Crop Analytics Filter Controls (Crop & Year)"
        crops_hint = "ವಿಶ್ಲೇಷಣೆಗಾಗಿ ಬೆಳೆ ಮತ್ತು ವರ್ಷವನ್ನು ಆರಿಸಿ" if lang == "kn" else "Filter by crop and year to inspect production trends, heatmaps & rankings"
        crops_badge = "ಸಕ್ರಿಯ ಫಿಲ್ಟರ್‌ಗಳು" if lang == "kn" else "ACTIVE FILTERS"
        st.html(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(147, 197, 253, 0.4); flex-wrap: wrap; gap: 6px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">🎛️</span>
                <span style="font-size: 0.92rem; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.5px;">{crops_title}</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 0.76rem; color: #64748B; font-weight: 500;">{crops_hint}</span>
                <span style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; letter-spacing: 0.5px; box-shadow: 0 2px 6px rgba(37,99,235,0.25);">⚡ {crops_badge}</span>
            </div>
        </div>
        """)
        crop_opts, crop_map = get_crop_options(df.crop.unique(), lang=lang, include_all=False)
        c_sel_crop, c_sel_yr = st.columns([2.5, 1.5])
        with c_sel_crop:
            crop_sel_display = st.selectbox(t("filter_crop", lang), crop_opts, key="crops_crop_sel")
            crop = crop_map[crop_sel_display]
        with c_sel_yr:
            yr_crop = st.slider(t("year", lang), int(df.start_year.min()), ly, ly, key="crops_year_slider")

    cd = df[df.crop == crop]
    with export_container:
        render_dashboard_export_bar("crops", df, dist, price, msp, soil, land, yr_crop, lang=lang, extra_params={"crop": crop, "year": yr_crop})
        st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)
    
    t1_lbl = "📈 ಪ್ರವೃತ್ತಿಗಳು (Trends)" if lang == "kn" else "📈 Trends"
    t2_lbl = "🔥 ಜಿಲ್ಲಾ ಶಾಖ ನಕ್ಷೆ (Heatmap)" if lang == "kn" else "🔥 District heatmap"
    t3_lbl = "🏆 ಶ್ರೇಯಾಂಕ (Rankings)" if lang == "kn" else "🏆 Rankings"
    t1, t2, t3 = st.tabs([t1_lbl, t2_lbl, t3_lbl])
    
    with t1:
        dist_opts, dist_map = get_district_options(cd.district.unique(), lang=lang, include_all=False)
        ds_display = st.multiselect(
            "ಜಿಲ್ಲೆಗಳು (ಖಾಲಿ ಬಿಟ್ಟರೆ ರಾಜ್ಯ ಸರಾಸರಿ)" if lang == "kn" else "Districts (blank = state average)",
            dist_opts,
            key="crops_multi_dist_sel"
        )
        ds = [dist_map[d] for d in ds_display]
        if ds:
            fig = px.line(cd[cd.district.isin(ds)], x="start_year", y="yield_t_per_ha", color="district", markers=True,
                          title=f"{crop_sel_display}: {t('avg_yield', lang)}", color_discrete_sequence=PAL)
        else:
            s = cd.groupby("start_year", as_index=False).agg(a=("area_ha", "sum"), p=("production_t", "sum"))
            s["yield"] = s.p / s.a
            fig = px.line(s, x="start_year", y="yield", markers=True, title=f"{crop_sel_display}: {t('avg_yield', lang)} (Karnataka)",
                          color_discrete_sequence=[PAL[0]])
        st.plotly_chart(style(fig), use_container_width=True)
    with t2:
        pv = cd.pivot_table(index="district", columns="start_year", values="yield_t_per_ha")
        if lang == "kn":
            pv.index = [district_label(d, "kn") for d in pv.index]
        st.plotly_chart(style(px.imshow(pv, aspect="auto", color_continuous_scale=AGRI_BLUES,
                                        title=f"{crop_sel_display}: yield heatmap (district × year)"), 600), use_container_width=True)
    with t3:
        cy = fetch_top_districts_for_crop(crop, yr_crop, crop_df=df, limit=10).copy()
        if lang == "kn":
            cy["district"] = cy["district"].apply(lambda x: district_label(x, "kn"))
        st.plotly_chart(style(px.bar(cy, x="production_t", y="district", orientation="h", color="yield_t_per_ha",
                                     color_continuous_scale=AGRI_BLUES, title=f"Top districts · {crop_sel_display} · {yr_crop}")
                              .update_yaxes(autorange="reversed")), use_container_width=True)
    dl_txt = f"⬇️ {crop_sel_display} ದತ್ತಾಂಶ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ (CSV)" if lang == "kn" else f"⬇️ Download {crop} data (CSV)"
    st.download_button(dl_txt, cd.to_csv(index=False), f"{crop}.csv")

# ---------------------------------------------------------------- Weather & soil
elif page_id == "weather":
    dist_opts, dist_map = get_district_options(dist.district.unique(), lang=lang, include_all=False)
    
    export_container = st.container()

    # Highlighted Filter Section
    with st.container(key="filter_box_weather", border=True):
        w_title = "🌧️ ಹವಾಮಾನ ಮತ್ತು ಮಣ್ಣು ಫಿಲ್ಟರ್‌ಗಳು (ಜಿಲ್ಲೆ & ವರ್ಷ)" if lang == "kn" else "🌧️ Climate & Soil Filter Controls (District & Year)"
        w_hint = "ಜಿಲ್ಲೆ ಮತ್ತು ವರ್ಷ ಆಯ್ಕೆಮಾಡಿ" if lang == "kn" else "Select district and historical year to inspect climate & soil health profiles"
        w_badge = "ಸಕ್ರಿಯ ಫಿಲ್ಟರ್‌ಗಳು" if lang == "kn" else "ACTIVE FILTERS"
        st.html(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(147, 197, 253, 0.4); flex-wrap: wrap; gap: 6px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">🎛️</span>
                <span style="font-size: 0.92rem; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.5px;">{w_title}</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 0.76rem; color: #64748B; font-weight: 500;">{w_hint}</span>
                <span style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; letter-spacing: 0.5px; box-shadow: 0 2px 6px rgba(37,99,235,0.25);">⚡ {w_badge}</span>
            </div>
        </div>
        """)
        c_w_dist, c_w_yr = st.columns([2.5, 1.5])
        with c_w_dist:
            dsel_display = st.selectbox("ಜಿಲ್ಲೆ" if lang == "kn" else "District", dist_opts, key="weather_dist_sel")
            dsel = dist_map[dsel_display]
        with c_w_yr:
            yr_weather = st.slider(t("year", lang), int(df.start_year.min()), ly, ly, key="weather_year_slider")

    with export_container:
        # 🌦️ Live Hyperlocal Weather & Monsoon Advisory Widget
        render_live_weather_card(default_district=dsel, lang=lang, key_prefix="weather_page")
        render_dashboard_export_bar("weather", df, dist, price, msp, soil, land, yr_weather, lang=lang, extra_params={"district": dsel, "year": yr_weather})
        st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)

    w_t1 = "🌦️ ಹವಾಮಾನ (Climate)" if lang == "kn" else "🌦️ Climate"
    w_t2 = "🌍 ಮಣ್ಣಿನ ಆರೋಗ್ಯ (Soil Health)" if lang == "kn" else "🌍 Soil health"
    w_t3 = "💧 ನೀರಾವರಿ (Irrigation)" if lang == "kn" else "💧 Irrigation"
    t1, t2, t3 = st.tabs([w_t1, w_t2, w_t3])
    with t1:
        yrs = (max(2000, yr_weather - 10), yr_weather)
        prof = fetch_district_climate_profile(dsel, yrs[0], yrs[1])
        month_labels = get_months(lang)
        m_idx = (prof["month"].astype(int) - 1).clip(0, 11)
        x_months = [month_labels[i] for i in m_idx]
        fig = go.Figure([go.Bar(x=x_months, y=prof["rainfall_mm"].values, name=t("rainfall_mm", lang), marker_color=PAL[3]),
                         go.Scatter(x=x_months, y=prof["avg_temp_c"].values, name=t("temp_c", lang), yaxis="y2", line=dict(color=PAL[2], width=4))])
        fig.update_layout(title=f"{dsel_display}: climate profile ({yrs[0]}-{yrs[1]})", yaxis2=dict(overlaying="y", side="right", title="°C"), yaxis_title="mm")
        st.plotly_chart(style(fig), use_container_width=True)
        an = fetch_annual_rainfall()
        st.plotly_chart(style(px.bar(an, x="start_year", y="rainfall_mm", title="Karnataka average annual rainfall (mm)",
                                     color="rainfall_mm", color_continuous_scale=AGRI_BLUES)), use_container_width=True)
        crop_opts, crop_map = get_crop_options(df.crop.unique(), lang=lang, include_all=False)
        ck_display = st.selectbox("ಮಳೆ ಮತ್ತು ಇಳುವರಿ ಹೋಲಿಕೆ (ಬೆಳೆ)" if lang == "kn" else "Rain vs yield for crop", crop_opts, key="weather_crop_rel_sel")
        ck = crop_map[ck_display]
        sc = df[df.crop == ck].dropna(subset=["annual_rain_mm"]).copy()
        if lang == "kn":
            sc["district"] = sc["district"].apply(lambda x: district_label(x, "kn"))
        st.plotly_chart(style(px.scatter(sc, x="annual_rain_mm", y="yield_t_per_ha", color="district", opacity=.6,
                                         title=f"{ck_display}: yield vs annual rainfall")), use_container_width=True)
    with t2:
        mm = soil.melt(id_vars="district", value_vars=["nitrogen_kg_ha", "phosphorus_kg_ha", "potassium_kg_ha"], var_name="nutrient")
        if lang == "kn":
            mm["district"] = mm["district"].apply(lambda x: district_label(x, "kn"))
            mm["nutrient"] = mm["nutrient"].map({
                "nitrogen_kg_ha": "ಸಾರಜನಕ (N)",
                "phosphorus_kg_ha": "ರಂಜಕ (P)",
                "potassium_kg_ha": "ಪೊಟ್ಯಾಷ್ (K)"
            })
        st.plotly_chart(style(px.bar(mm, x="district", y="value", color="nutrient", barmode="group",
                                     title="Available N-P-K by district (kg/ha)", color_discrete_sequence=PAL), 450), use_container_width=True)
        st.dataframe(soil, use_container_width=True, hide_index=True)
    with t3:
        li = fetch_land_use_by_zone(land_df=land, dist_df=dist).copy()
        if lang == "kn":
            li["zone"] = li["zone"].apply(lambda x: zone_label(x, "kn"))
        st.plotly_chart(style(px.line(li, x="start_year", y="irrigation_pct", color="zone", markers=True,
                                      title="Irrigated share of net sown area (%) by zone", color_discrete_sequence=PAL)), use_container_width=True)

# ---------------------------------------------------------------- Markets
elif page_id == "markets":
    all_crops = sorted(price.crop.unique())
    default_crops = [c for c in ["Paddy", "Ragi", "Maize"] if c in all_crops]

    export_container = st.container()

    # Highlighted Filter Section
    with st.container(key="filter_box_markets", border=True):
        mkt_title = "💰 ಮಾರುಕಟ್ಟೆ ಫಿಲ್ಟರ್ ನಿಯಂತ್ರಣಗಳು (ಬೆಳೆಗಳು & ವರ್ಷ)" if lang == "kn" else "💰 Markets Filter Controls (Crops & Year)"
        mkt_hint = "ಬೆಳೆಗಳು ಮತ್ತು ವರ್ಷ ಆಯ್ಕೆಮಾಡಿ" if lang == "kn" else "Select crops and year to update market price trends & profitability"
        mkt_badge = "ಸಕ್ರಿಯ ಫಿಲ್ಟರ್‌ಗಳು" if lang == "kn" else "ACTIVE FILTERS"
        st.html(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(147, 197, 253, 0.4); flex-wrap: wrap; gap: 6px;">
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 1.15rem;">🎛️</span>
                <span style="font-size: 0.92rem; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.5px;">{mkt_title}</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <span style="font-size: 0.76rem; color: #64748B; font-weight: 500;">{mkt_hint}</span>
                <span style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; letter-spacing: 0.5px; box-shadow: 0 2px 6px rgba(37,99,235,0.25);">⚡ {mkt_badge}</span>
            </div>
        </div>
        """)
        c_mkt_cs, c_mkt_yr = st.columns([2.5, 1.5])
        with c_mkt_cs:
            cs = st.multiselect("Crops" if lang == "en" else "ಬೆಳೆಗಳು", all_crops, default=default_crops, key="markets_cs_multisel")
            if not cs:
                cs = default_crops
        with c_mkt_yr:
            yr_mkt = st.slider(t("year", lang), int(price.start_year.min()), ly, ly, key="markets_year_slider")

    with export_container:
        render_dashboard_export_bar("markets", df, dist, price, msp, soil, land, yr_mkt, lang=lang, extra_params={"crops": cs, "year": yr_mkt})
        st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)

    m_t1 = "📉 ಬೆಲೆ ಪ್ರವೃತ್ತಿಗಳು ಮತ್ತು ಬೆಂಬಲ ಬೆಲೆ (MSP)" if lang == "kn" else "📉 Price trends & MSP"
    m_t2 = "💵 ಪ್ರತಿ ಹೆಕ್ಟೇರ್ ಆದಾಯ (Profitability)" if lang == "kn" else "💵 Profitability per hectare"
    t1, t2 = st.tabs([m_t1, m_t2])
    with t1:
        pa = price[price.crop.isin(cs)].groupby(["start_year", "crop"], as_index=False).modal_price_rs_qtl.mean().copy()
        if lang == "kn":
            pa["crop"] = pa["crop"].apply(lambda x: crop_label(x, "kn"))
        st.plotly_chart(style(px.line(pa, x="start_year", y="modal_price_rs_qtl", color="crop", markers=True,
                                      title=f"Average market price (₹/quintal) · {yr_mkt}", color_discrete_sequence=PAL)), use_container_width=True)
        mc_opts = sorted(set(cs).intersection(set(msp.crop.unique()))) or sorted(msp.crop.unique())
        mc = st.selectbox("ಮಾರುಕಟ್ಟೆ ದರ vs ಬೆಂಬಲ ಬೆಲೆ (MSP)" if lang == "kn" else "Market price vs MSP", mc_opts, key="mkt_single_crop_sel")
        mp = price[price.crop == mc].groupby("start_year", as_index=False).modal_price_rs_qtl.mean().merge(msp[msp.crop == mc], on="start_year")
        fig = go.Figure([go.Scatter(x=mp.start_year, y=mp.modal_price_rs_qtl, name="Market", line=dict(color=PAL[0], width=4)),
                         go.Scatter(x=mp.start_year, y=mp.msp_rs_qtl, name="MSP", line=dict(color=PAL[2], width=4, dash="dash"))])
        fig.update_layout(title=f"{crop_label(mc, lang)}: market price vs MSP (₹/quintal)")
        st.plotly_chart(style(fig), use_container_width=True)
    with t2:
        y = fetch_market_profitability(yr_mkt, crop_df=df, price_df=price).copy()
        if lang == "kn":
            y["crop"] = y["crop"].apply(lambda x: crop_label(x, "kn"))
        st.plotly_chart(style(px.bar(y, x="crop", y="revenue_per_ha", color="revenue_per_ha", color_continuous_scale=AGRI_BLUES,
                                     title=f"Gross revenue per hectare (₹) · {yr_mkt}")), use_container_width=True)
        st.caption("ಒಟ್ಟು ಆದಾಯ = ಇಳುವರಿ × ಬೆಲೆ (ಕೃಷಿ ವೆಚ್ಚಗಳ ಕಡಿತಕ್ಕೆ ಮುಂಚೆ)." if lang == "kn" else "Gross revenue = yield × price, before costs of cultivation.")

# ---------------------------------------------------------------- Predict
elif page_id == "predict":
    if not MODEL_PATH.exists():
        st.warning("Model not trained yet. Run: python -m src.train_model")
        st.stop()
    m = joblib.load(MODEL_PATH)
    st.caption(f"Model quality on unseen data: R² = {m['metrics']['r2']:.2f} · MAE = {m['metrics']['mae']:.2f} t/ha · {m['metrics']['rows']:,} rows")

    p_tab1 = "🔮 ಇಳುವರಿ ಮತ್ತು ಲಾಭ ಅಂದಾಜು (Yield & Profit)" if lang == "kn" else "🔮 Yield & Profit predictor"
    p_tab2 = "🌟 ಅತ್ಯುತ್ತಮ ಲಾಭದಾಯಕ ಬೆಳೆ (Best crop finder)" if lang == "kn" else "🌟 Best crop finder"
    t1, t2 = st.tabs([p_tab1, p_tab2])
    sea = df.groupby("crop").season.agg(lambda s: s.mode()[0])
    latest_prices = price[price.start_year == ly].groupby("crop").modal_price_rs_qtl.mean()
    latest_msp = msp[msp.start_year == msp.start_year.max()].groupby("crop").msp_rs_qtl.mean()
    with t1:
        export_container = st.container()

        # Highlighted Input Controls Section
        with st.container(key="filter_box_predict", border=True):
            p_title = "🔮 ಬೆಳೆ ಇಳುವರಿ ಮತ್ತು ಲಾಭ ಅಂದಾಜು ನಿಯಂತ್ರಣಗಳು" if lang == "kn" else "🔮 AI Yield & Profit Prediction Controls"
            p_hint = "ಜಿಲ್ಲೆ, ಬೆಳೆ, ಕ್ಷೇತ್ರ, ಹವಾಮಾನ, ಬೆಲೆ ಮತ್ತು ಖರ್ಚು ಹೊಂದಿಸಿ" if lang == "kn" else "Configure district, crop, area, climate, expected price & cultivation cost"
            p_badge = "ಇನ್‌ಪುಟ್ ನಿಯಂತ್ರಣಗಳು" if lang == "kn" else "INPUT CONTROLS"
            st.html(f"""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(147, 197, 253, 0.4); flex-wrap: wrap; gap: 6px;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 1.15rem;">🎛️</span>
                    <span style="font-size: 0.92rem; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.5px;">{p_title}</span>
                </div>
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 0.76rem; color: #64748B; font-weight: 500;">{p_hint}</span>
                    <span style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; letter-spacing: 0.5px; box-shadow: 0 2px 6px rgba(37,99,235,0.25);">⚡ {p_badge}</span>
                </div>
            </div>
            """)
            c1, c2, c3 = st.columns(3)
            dist_disp, dist_map_dict = get_district_options(sorted(dist.district), lang, include_all=False)
            d_sel = c1.selectbox(t("district", lang), dist_disp, key="pred_dist_sel")
            d = dist_map_dict[d_sel]

            raw_crops = sorted(df[df.district == d].crop.unique())
            crop_disp, crop_map_dict = get_crop_options(raw_crops, lang, include_all=False)
            cr_sel = c2.selectbox(t("crop", lang), crop_disp, key="pred_crop_sel")
            cr = crop_map_dict[cr_sel]

            yr_pred = c3.number_input(t("year", lang), 2000, 2040, ly + 1, key="pred_yr_input")
            w = m["weather"][d]
            c4, c5, c6 = st.columns(3)
            area = c4.number_input(t("cultivated_area", lang), min_value=1.0, value=10.0, step=1.0, key="pred_area_input")
            rn = c5.slider(f"{t('rainfall', lang)} (mm)", 200, 4500, int(round(w["annual_rain_mm"])), key=f"pred_rn_slider_{d}")
            tp = c6.slider(f"{t('temp', lang)} (°C)", 18.0, 32.0, float(round(w["avg_temp_c"], 1)), key=f"pred_tp_slider_{d}")

            default_price = float(round(latest_prices.get(cr, 3000.0)))
            default_cost = float(crop_cost_map.get(cr, 50000.0))
            msp_val = latest_msp.get(cr)
            price_help = (
                f"Latest {ly} mandi average: ₹{default_price:,.0f}/qtl"
                + (f" · MSP: ₹{msp_val:,.0f}/qtl" if pd.notna(msp_val) else "")
            )
            c7, c8 = st.columns(2)
            price_lbl = "ನಿರೀಕ್ಷಿತ ಮಾರಾಟ ದರ (₹/ಕ್ವಿಂಟಾಲ್)" if lang == "kn" else "Expected selling price (₹/quintal)"
            cost_lbl = "ಕೃಷಿ ವೆಚ್ಚ (₹/ಹೆಕ್ಟೇರ್)" if lang == "kn" else "Estimated cultivation cost (₹/ha)"
            cost_help = (
                "ಬೀಜ, ಗೊಬ್ಬರ, ನೀರಾವರಿ, ಕೂಲಿ ಮತ್ತು ಕೊಯ್ಲು ವೆಚ್ಚ ಸೇರಿದ ಅಂದಾಜು (ನಿಮ್ಮ ನಿಜವಾದ ವೆಚ್ಚಕ್ಕೆ ತಕ್ಕಂತೆ ಬದಲಾಯಿಸಬಹುದು)."
                if lang == "kn"
                else "Indicative benchmark covering seeds, fertilizer, irrigation, labor & harvest. Edit to match your actual farm expense."
            )
            exp_price = c7.number_input(price_lbl, min_value=100.0, value=default_price, step=100.0, help=price_help, key=f"pred_price_{cr}")
            cost_per_ha = c8.number_input(cost_lbl, min_value=0.0, value=default_cost, step=1000.0, help=cost_help, key=f"pred_cost_{cr}")

            btn_pred_lbl = "🚀 ಇಳುವರಿ ಮತ್ತು ಲಾಭ ಅಂದಾಜಿಸಿ (Predict Yield & Profit)" if lang == "kn" else "🚀 Predict Yield & Profit"
            btn_clicked = st.button(btn_pred_lbl, type="primary", key="btn_run_pred")

        X = pd.DataFrame([dict(district=d, crop=cr, season=sea[cr], start_year=yr_pred, area_ha=area, annual_rain_mm=rn, avg_temp_c=tp)])
        cur_sig = (d, cr, int(yr_pred), int(rn), float(tp))
        if btn_clicked or st.session_state.get("last_pred_sig") != cur_sig or st.session_state.get("last_predicted_yield") is None:
            yv = float(m["model"].predict(X)[0])
            st.session_state["last_predicted_yield"] = yv
            st.session_state["last_pred_sig"] = cur_sig

        current_pred_val = float(st.session_state.get("last_predicted_yield", 0.0))
        total_tonnes = current_pred_val * area
        total_quintals = total_tonnes * 10.0
        rev_per_ha = current_pred_val * 10.0 * exp_price
        gross_revenue = rev_per_ha * area
        total_cost = cost_per_ha * area
        profit_per_ha = rev_per_ha - cost_per_ha
        net_profit = gross_revenue - total_cost
        roi_pct = ((net_profit / total_cost) * 100.0) if total_cost > 0 else 0.0
        breakeven_price = (cost_per_ha / (current_pred_val * 10.0)) if current_pred_val > 0 else 0.0
        breakeven_yield = (cost_per_ha / (exp_price * 10.0)) if exp_price > 0 else 0.0

        if btn_clicked:
            saved_ok = log_prediction(
                user=st.session_state.get("current_user"),
                district=d,
                crop=cr,
                target_year=int(yr_pred),
                area_ha=float(area),
                rainfall_mm=float(rn),
                avg_temp_c=float(tp),
                predicted_yield_t_per_ha=current_pred_val,
                expected_price_rs_qtl=float(exp_price),
                cultivation_cost_per_ha=float(cost_per_ha),
                gross_revenue_rs=gross_revenue,
                net_profit_rs=net_profit,
                roi_pct=roi_pct,
            )
            if saved_ok:
                st.toast("Saved prediction to Supabase history", icon="☁️")

        if lang == "kn":
            status_txt = "ನಿವ್ವಳ ಲಾಭ" if net_profit >= 0 else "ಅಂದಾಜು ನಷ್ಟ"
            st.markdown(
                f'<div class="pick">🌾 <b>{district_label(d, "kn")} · {crop_label(cr, "kn")}</b> — '
                f'ಅಂದಾಜು ಇಳುವರಿ: <b>{current_pred_val:.2f} ಟನ್/ಹೆಕ್ಟೇರ್</b> ({total_tonnes:,.1f} ಟನ್) · '
                f'ಒಟ್ಟು ಆದಾಯ: <b>₹{gross_revenue:,.0f}</b> · '
                f'{status_txt}: <b>₹{net_profit:,.0f}</b> (₹{profit_per_ha:,.0f}/ಹೆಕ್ಟೇರ್ · ROI {roi_pct:+.1f}%)</div>',
                unsafe_allow_html=True,
            )
        else:
            status_txt = "Estimated Net Profit" if net_profit >= 0 else "Estimated Net Loss"
            st.markdown(
                f'<div class="pick">🌾 <b>{d} · {cr}</b> — '
                f'Predicted yield: <b>{current_pred_val:.2f} t/ha</b> (<b>{total_tonnes:,.1f} tonnes</b> from {area:,.1f} ha) · '
                f'Gross revenue: <b>₹{gross_revenue:,.0f}</b> · '
                f'{status_txt}: <b>₹{net_profit:,.0f}</b> (₹{profit_per_ha:,.0f}/ha · ROI {roi_pct:+.1f}%)</div>',
                unsafe_allow_html=True,
            )

        k1, k2, k3, k4 = st.columns(4)
        kpi(k1, "🌱", "ಅಂದಾಜು ಇಳುವರಿ" if lang == "kn" else "Predicted Yield", f"{current_pred_val:.2f} t/ha", PAL[0])
        kpi(k2, "💰", "ಒಟ್ಟು ಆದಾಯ" if lang == "kn" else "Gross Revenue", f"₹{gross_revenue:,.0f}", PAL[1])
        kpi(k3, "🧾", "ಒಟ್ಟು ಕೃಷಿ ವೆಚ್ಚ" if lang == "kn" else "Cultivation Cost", f"₹{total_cost:,.0f}", PAL[7])
        kpi(k4, "📈" if net_profit >= 0 else "📉",
            ("ನಿವ್ವಳ ಲಾಭ" if net_profit >= 0 else "ಅಂದಾಜು ನಷ್ಟ") if lang == "kn" else ("Est. Net Profit" if net_profit >= 0 else "Est. Net Loss"),
            f"₹{net_profit:,.0f}", PAL[5] if net_profit >= 0 else "#DC2626")

        ch_col, tbl_col = st.columns([1.25, 1.0])
        with ch_col:
            fin_df = pd.DataFrame({
                "Metric": [
                    ("ಒಟ್ಟು ಆದಾಯ" if lang == "kn" else "Gross Revenue"),
                    ("ಕೃಷಿ ವೆಚ್ಚ" if lang == "kn" else "Cultivation Cost"),
                    (("ನಿವ್ವಳ ಲಾಭ" if net_profit >= 0 else "ಅಂದಾಜು ನಷ್ಟ") if lang == "kn" else ("Net Profit" if net_profit >= 0 else "Net Loss")),
                ],
                "Amount (₹)": [gross_revenue, total_cost, net_profit],
                "Label": [f"₹{gross_revenue:,.0f}", f"₹{total_cost:,.0f}", f"₹{net_profit:,.0f}"],
            })
            fin_colors = ["#2563EB", "#F59E0B", "#059669" if net_profit >= 0 else "#DC2626"]
            fin_fig = style(
                px.bar(fin_df, x="Metric", y="Amount (₹)", color="Metric", color_discrete_sequence=fin_colors,
                       text="Label",
                       title=("ಆದಾಯ vs ವೆಚ್ಚ vs ಲಾಭ (₹)" if lang == "kn" else f"Revenue, Cost & Profit Breakdown ({area:,.1f} ha)"))
                .update_traces(marker_line_color="#0F172A", marker_line_width=0.8, textposition="outside", cliponaxis=False)
                .update_layout(showlegend=False),
                h=340,
            )
            st.plotly_chart(fin_fig, use_container_width=True)
        with tbl_col:
            summary_rows = [
                ("Total Harvest", f"{total_tonnes:,.1f} tonnes ({total_quintals:,.0f} qtl)"),
                ("Selling Price", f"₹{exp_price:,.0f}/qtl" + (f" (MSP: ₹{msp_val:,.0f})" if pd.notna(msp_val) else "")),
                ("Gross Revenue / ha", f"₹{rev_per_ha:,.0f}/ha"),
                ("Cultivation Cost / ha", f"₹{cost_per_ha:,.0f}/ha"),
                ("Net Profit / ha", f"₹{profit_per_ha:,.0f}/ha"),
                ("Return on Cost (ROI)", f"{roi_pct:+.1f}%"),
                ("Break-even Price", f"₹{breakeven_price:,.0f}/qtl"),
                ("Break-even Yield", f"{breakeven_yield:.2f} t/ha"),
            ]
            st.dataframe(pd.DataFrame(summary_rows, columns=["Metric", "Estimate"]), use_container_width=True, hide_index=True)

        hist_df = fetch_prediction_logs(st.session_state.get("current_user"), limit=10)
        if not hist_df.empty:
            hist_lbl = "📜 ಉಳಿಸಿದ ಇಳುವರಿ ಮತ್ತು ಲಾಭದ ಅಂದಾಜುಗಳು (Supabase)" if lang == "kn" else "📜 Recent Saved Predictions (Supabase)"
            with st.expander(hist_lbl, expanded=False):
                hist_disp = hist_df.copy()
                hist_disp["created_at"] = pd.to_datetime(hist_disp["created_at"]).dt.strftime("%Y-%m-%d %H:%M")
                hist_disp = hist_disp.rename(columns={
                    "created_at": "Saved At",
                    "district": "District",
                    "crop": "Crop",
                    "target_year": "Year",
                    "area_ha": "Area (ha)",
                    "predicted_yield_t_per_ha": "Yield (t/ha)",
                    "expected_price_rs_qtl": "Price (₹/qtl)",
                    "cultivation_cost_per_ha": "Cost (₹/ha)",
                    "gross_revenue_rs": "Gross Rev (₹)",
                    "net_profit_rs": "Net Profit (₹)",
                    "roi_pct": "ROI %",
                })
                st.dataframe(hist_disp, use_container_width=True, hide_index=True)

        with export_container:
            render_dashboard_export_bar(
                "predict", df, dist, price, msp, soil, land, yr_pred, lang=lang,
                extra_params={
                    "district": d, "crop": cr, "year": yr_pred, "area": area, "rainfall": rn, "temp": tp,
                    "predicted_yield": current_pred_val, "expected_price": exp_price,
                    "cost_per_ha": cost_per_ha, "gross_revenue": gross_revenue, "net_profit": net_profit,
                }
            )
            st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)
    with t2:
        with st.container(key="filter_box_predict_t2", border=True):
            p2_title = "🌟 ಜಿಲ್ಲಾ ಅತ್ಯುತ್ತಮ ಲಾಭದಾಯಕ ಬೆಳೆ ಶೋಧಕ" if lang == "kn" else "🌟 District Best Crop & Profit Finder"
            p2_badge = "ಫಿಲ್ಟರ್" if lang == "kn" else "FILTER"
            st.html(f"""
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid rgba(147, 197, 253, 0.4); flex-wrap: wrap; gap: 6px;">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 1.15rem;">🎛️</span>
                    <span style="font-size: 0.92rem; font-weight: 800; color: #1E3A8A; text-transform: uppercase; letter-spacing: 0.5px;">{p2_title}</span>
                </div>
                <span style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 3px 10px; border-radius: 12px; letter-spacing: 0.5px; box-shadow: 0 2px 6px rgba(37,99,235,0.25);">⚡ {p2_badge}</span>
            </div>
            """)
            b1, b2, b3 = st.columns(3)
            dist_disp2, dist_map_dict2 = get_district_options(sorted(dist.district), lang, include_all=False)
            d_sel2 = b1.selectbox(t("district", lang), dist_disp2, key="bd_sel")
            d = dist_map_dict2[d_sel2]
            bd_area = b2.number_input(t("cultivated_area", lang), min_value=1.0, value=1.0, step=1.0, key="bd_area")
            rank_opts = ["Est. Net Profit (₹/ha)", "Gross Revenue (₹/ha)"]
            rank_by = b3.selectbox("ಶ್ರೇಣೀಕರಣ ಆಧಾರ" if lang == "kn" else "Rank crops by", rank_opts, key="bd_rank_by")
        w = m["weather"][d]
        rows = []
        for cr_item in df[df.district == d].crop.unique():
            X = pd.DataFrame([dict(district=d, crop=cr_item, season=sea[cr_item], start_year=ly + 1, area_ha=bd_area,
                                   annual_rain_mm=w["annual_rain_mm"], avg_temp_c=w["avg_temp_c"])])
            yv = float(m["model"].predict(X)[0])
            p_qtl = float(latest_prices.get(cr_item, float("nan")))
            rev_ha = yv * 10.0 * p_qtl
            c_ha = float(crop_cost_map.get(cr_item, 50000.0))
            prof_ha = rev_ha - c_ha
            rows.append((cr_item, yv, p_qtl, rev_ha, c_ha, prof_ha, prof_ha * bd_area))
        sort_col = "profit_per_ha" if rank_by == "Est. Net Profit (₹/ha)" else "revenue_per_ha"
        r = pd.DataFrame(
            rows,
            columns=["crop", "yield_t_per_ha", "price_rs_qtl", "revenue_per_ha", "est_cost_per_ha", "profit_per_ha", "total_profit"],
        ).dropna().sort_values(sort_col, ascending=False)
        top_row = r.iloc[0]
        top_crop_lbl = crop_label(top_row.crop, lang)
        if lang == "kn":
            st.markdown(
                f'<div class="pick">🌟 <b>{district_label(d, "kn")}</b> ಜಿಲ್ಲೆಗೆ ಉತ್ತಮ ಬೆಳೆ: <b>{top_crop_lbl}</b> — '
                f'ಅಂದಾಜು ಇಳುವರಿ <b>{top_row.yield_t_per_ha:.2f} ಟನ್/ಹೆಕ್ಟೇರ್</b> · '
                f'ಒಟ್ಟು ಆದಾಯ <b>₹{top_row.revenue_per_ha:,.0f}/ಹೆಕ್ಟೇರ್</b> · '
                f'ಅಂದಾಜು ಲಾಭ <b>₹{top_row.profit_per_ha:,.0f}/ಹೆಕ್ಟೇರ್</b> (ಒಟ್ಟು ₹{top_row.total_profit:,.0f})</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="pick">🌟 Best crop for <b>{d}</b>: <b>{top_row.crop}</b> — '
                f'Est. yield <b>{top_row.yield_t_per_ha:.2f} t/ha</b> · '
                f'Gross revenue <b>₹{top_row.revenue_per_ha:,.0f}/ha</b> · '
                f'Est. net profit <b>₹{top_row.profit_per_ha:,.0f}/ha</b> (<b>₹{top_row.total_profit:,.0f}</b> for {bd_area:,.1f} ha)</div>',
                unsafe_allow_html=True,
            )
        r_plot = r.copy()
        if lang == "kn":
            r_plot["crop"] = r_plot["crop"].apply(lambda x: crop_label(x, "kn"))
        chart_title = (
            f"ಅಂದಾಜು ನಿವ್ವಳ ಲಾಭ (₹/ಹೆಕ್ಟೇರ್) · {district_label(d, 'kn')}" if lang == "kn" and sort_col == "profit_per_ha"
            else (f"ಒಟ್ಟು ಆದಾಯ (₹/ಹೆಕ್ಟೇರ್) · {district_label(d, 'kn')}" if lang == "kn"
                  else (f"Estimated Net Profit per hectare (₹/ha) · {d}" if sort_col == "profit_per_ha"
                        else f"Gross Revenue per hectare (₹/ha) · {d}"))
        )
        fig_best = style(
            px.bar(r_plot, x="crop", y=sort_col, color="crop", color_discrete_sequence=PAL,
                   hover_data={"yield_t_per_ha": ":.2f", "price_rs_qtl": ":,.0f", "revenue_per_ha": ":,.0f", "est_cost_per_ha": ":,.0f", "profit_per_ha": ":,.0f"},
                   title=chart_title)
            .update_traces(marker_line_color="#0F172A", marker_line_width=0.8)
            .update_layout(showlegend=False)
        )
        st.plotly_chart(fig_best, use_container_width=True)
        disp_tbl = r_plot.rename(columns={
            "crop": "Crop",
            "yield_t_per_ha": "Predicted Yield (t/ha)",
            "price_rs_qtl": f"{ly} Price (₹/qtl)",
            "revenue_per_ha": "Gross Revenue (₹/ha)",
            "est_cost_per_ha": "Est. Cost (₹/ha)",
            "profit_per_ha": "Est. Net Profit (₹/ha)",
            "total_profit": f"Total Profit ({bd_area:,.1f} ha, ₹)",
        }).copy()
        disp_tbl["Predicted Yield (t/ha)"] = disp_tbl["Predicted Yield (t/ha)"].map(lambda v: f"{v:.2f}")
        for col_rs in [f"{ly} Price (₹/qtl)", "Gross Revenue (₹/ha)", "Est. Cost (₹/ha)", "Est. Net Profit (₹/ha)", f"Total Profit ({bd_area:,.1f} ha, ₹)"]:
            disp_tbl[col_rs] = disp_tbl[col_rs].map(lambda v: f"₹{v:,.0f}")
        st.dataframe(disp_tbl, use_container_width=True, hide_index=True)
        st.caption(
            "ಸೂಚನೆ: ವೆಚ್ಚಗಳು ಅಂದಾಜು ಮಾನದಂಡಗಳಾಗಿವೆ; ನಿಖರ ಲಾಭಕ್ಕಾಗಿ 'Yield & Profit' ಟ್ಯಾಬ್‌ನಲ್ಲಿ ನಿಮ್ಮ ಖರ್ಚನ್ನು ನಮೂದಿಸಿ."
            if lang == "kn"
            else "Note: Cultivation costs above use indicative per-hectare benchmarks; switch to the 'Yield & Profit predictor' tab to enter your exact local price and cultivation cost."
        )

# ---------------------------------------------------------------- Floating Ask AgriSense Dialog & Round Button
def dismiss_chat_dialog():
    st.session_state.show_chat_modal = False


chat_dlg_title = "💬 ಅಗ್ರಿಸೆನ್ಸ್ AI ಕೃಷಿ ಸಹಾಯಕ (Ask AgriSense)" if lang == "kn" else "💬 Ask AgriSense · AI Farm Assistant"

@st.dialog(chat_dlg_title, width="large", on_dismiss=dismiss_chat_dialog)
def show_chat_dialog():
    c_title, c_clear = st.columns([1.7, 0.3])
    with c_title:
        st.caption("ಕರ್ನಾಟಕದ ಬೆಳೆ ಇಳುವರಿ, ಮಳೆ, ಮಣ್ಣು ಮತ್ತು ಮಾರುಕಟ್ಟೆ ದರಗಳ ಕುರಿತು ಯಾವುದೇ ಪ್ರಶ್ನೆ ಕೇಳಿ." if lang == "kn" else "Ask questions about Karnataka crop yields, rainfall, soil profiles, and market prices.")
    with c_clear:
        if st.button("🗑️ " + ("ತೆರವುಗೊಳಿಸಿ" if lang == "kn" else "Clear"), key="btn_clear_chat", help="Clear conversation history"):
            clear_chat_history(st.session_state.get("current_user"))
            st.session_state.chat = []
            st.rerun()

    lf = df[df.start_year == ly]
    summary = (f"Year {ly}. Top crops by production (tonnes):\n" + lf.groupby("crop").production_t.sum().nlargest(10).round(0).to_string()
               + "\nTop districts by area (ha):\n" + lf.groupby("district").area_ha.sum().nlargest(8).round(0).to_string()
               + f"\nData range {df.start_year.min()}-{ly}. Data source: {', '.join(df.source.astype(str).unique())}.")

    cur_user = st.session_state.get("current_user")
    cur_uid = str(cur_user.get("id", "")) if isinstance(cur_user, dict) else ""
    if "chat" not in st.session_state or st.session_state.get("_chat_loaded_uid") != cur_uid:
        st.session_state.chat = fetch_chat_history(cur_user)
        st.session_state["_chat_loaded_uid"] = cur_uid

    chat_box = st.container(height=380)
    with chat_box:
        if not st.session_state.chat:
            if lang == "kn":
                st.info("👋 **ನಮಸ್ಕಾರ!** ನಾನು ಅಗ್ರಿಸೆನ್ಸ್, ನಿಮ್ಮ ಕರ್ನಾಟಕ ಸ್ಮಾರ್ಟ್ ಕೃಷಿ ಸಹಾಯಕ.\n\nನೀವು ಈ ಕೆಳಗಿನಂತೆ ಯಾವುದೇ ಪ್ರಶ್ನೆ ಕೇಳಬಹುದು:\n- *ಯಾವ ಜಿಲ್ಲೆಯಲ್ಲಿ ರಾಗಿ ಇಳುವರಿ ಅತ್ಯಧಿಕವಾಗಿದೆ?*\n- *ಬೆಳಗಾವಿಯ ಪ್ರಮುಖ ಬೆಳೆಗಳು ಯಾವುವು?*\n- *ಇತ್ತೀಚಿನ ವರ್ಷಗಳಲ್ಲಿ ಮಳೆಯು ಮೆಕ್ಕೆಜೋಳದ ಮೇಲೆ ಹೇಗೆ ಪರಿಣಾಮ ಬೀರಿತು?*")
            else:
                st.info("👋 **Hello!** I am AgriSense, your Karnataka smart farming assistant.\n\nAsk me anything like:\n- *Which district has the highest ragi yield?*\n- *What are the top crops in Belagavi?*\n- *How did rainfall affect maize in recent years?*")
        for role, msg in st.session_state.chat:
            st.chat_message(role).write(msg)

    ph_input = "ಕರ್ನಾಟಕ ಕೃಷಿ ಕುರಿತು ಪ್ರಶ್ನೆ ಕೇಳಿ..." if lang == "kn" else "Ask a question about Karnataka agriculture..."
    if q := st.chat_input(ph_input):
        st.session_state.chat.append(("user", q))
        save_chat_message(cur_user, "user", q, lang=lang)
        with chat_box:
            st.chat_message("user").write(q)
            with st.spinner("ಯೋಚಿಸುತ್ತಿದೆ..." if lang == "kn" else "Thinking..."):
                if lang == "kn":
                    q_prompt = f"Please answer in simple, polite Kannada for a Karnataka farmer: {q}"
                else:
                    q_prompt = q
                ans = ask(q_prompt, summary)
            st.chat_message("assistant").write(ans)
        st.session_state.chat.append(("assistant", ans))
        save_chat_message(cur_user, "assistant", ans, lang=lang)


# Small round colored floating button at bottom right corner
if st.button("💬", key="chat_fab_btn", help="Ask AgriSense", type="primary"):
    st.session_state.show_chat_modal = True

if st.session_state.get("show_chat_modal", False):
    show_chat_dialog()
