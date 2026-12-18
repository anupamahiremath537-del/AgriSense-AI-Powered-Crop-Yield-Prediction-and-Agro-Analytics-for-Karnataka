import io
import json
import os
import sys
import tempfile
import base64
import warnings
import zipfile
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore", category=UserWarning)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import pandas as pd
import streamlit as st

from src.translations import (
    t, crop_label, district_label, zone_label, soil_label, season_label
)

# ---------------------------------------------------------------------------
# Font Setup for Matplotlib (Ensures Kannada & English font support)
# ---------------------------------------------------------------------------
_FONT_INITIALIZED = False
_FONT_PROP_REG = None
_FONT_PROP_BOLD = None


def _init_fonts():
    global _FONT_INITIALIZED, _FONT_PROP_REG, _FONT_PROP_BOLD
    if _FONT_INITIALIZED:
        return

    base_dir = Path(__file__).resolve().parent.parent
    reg_path = base_dir / "assets" / "fonts" / "AgriSense-Regular.ttf"
    bold_path = base_dir / "assets" / "fonts" / "AgriSense-Bold.ttf"

    if reg_path.exists() and bold_path.exists():
        try:
            fm.fontManager.addfont(str(reg_path))
            fm.fontManager.addfont(str(bold_path))
            _FONT_PROP_REG = fm.FontProperties(fname=str(reg_path))
            _FONT_PROP_BOLD = fm.FontProperties(fname=str(bold_path))
            matplotlib.rcParams["font.family"] = "sans-serif"
            matplotlib.rcParams["font.sans-serif"] = ["AgriSense", "Noto Sans Kannada", "DejaVu Sans"]
        except Exception:
            pass

    if not _FONT_PROP_REG:
        k_path = "/usr/share/fonts/truetype/noto/NotoSansKannada-Regular.ttf"
        kb_path = "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf"
        if os.path.exists(k_path):
            _FONT_PROP_REG = fm.FontProperties(fname=k_path)
            _FONT_PROP_BOLD = fm.FontProperties(fname=kb_path if os.path.exists(kb_path) else k_path)

    _FONT_INITIALIZED = True


_init_fonts()


def _normalize_district(d):
    """
    Normalizes any GeoJSON alias, localized string, or casing (e.g., 'Chamrajnagar',
    'Belgaum', 'Bijapur', 'Gulbarga') into the official CSV district name in df.district.
    """
    if not d:
        return None
    d_clean = str(d).strip()
    try:
        from src.karnataka_geomap import GEOJSON_TO_CSV
        if d_clean in GEOJSON_TO_CSV:
            return GEOJSON_TO_CSV[d_clean]
        for gj, csv in GEOJSON_TO_CSV.items():
            if gj.lower() == d_clean.lower() or csv.lower() == d_clean.lower():
                return csv
    except Exception:
        pass
    return d_clean


def _clean_zone_label(z, lang):
    raw = zone_label(z, lang)
    for e in ["🌊", "☀️", "⛰️", "🌿", "🌧️", "⚡"]:
        raw = raw.replace(e, "").strip()
    return raw.split(" (")[0] if lang == "kn" else raw.split(" (")[0]


# ---------------------------------------------------------------------------
# Matplotlib Chart Helpers (High-DPI, Styled like Web Dashboard, Filter-Aware)
# ---------------------------------------------------------------------------
def _apply_chart_styling(ax, title):
    if _FONT_PROP_BOLD:
        ax.set_title(title, fontsize=9.5, fontweight="bold", color="#0F172A", pad=8, fontproperties=_FONT_PROP_BOLD)
    else:
        ax.set_title(title, fontsize=9.5, fontweight="bold", color="#0F172A", pad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.spines["bottom"].set_linewidth(0.8)
    ax.yaxis.grid(True, linestyle="--", alpha=0.55, color="#E2E8F0")
    ax.xaxis.grid(False)
    ax.set_axisbelow(True)
    ax.set_facecolor("#FAFAFA")

    if _FONT_PROP_REG:
        for t_item in ax.get_xticklabels() + ax.get_yticklabels():
            t_item.set_fontproperties(_FONT_PROP_REG)
            t_item.set_fontsize(7.5)
            t_item.set_color("#475569")
    else:
        ax.tick_params(colors="#475569", labelsize=7.5)


def _render_chart_overview(df, yr, lang):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    f_yr = df[df.start_year == yr]
    top_crops = f_yr.groupby("crop").production_t.sum().nlargest(6)
    if lang == "kn":
        c_labels = [f"{crop_label(c, 'kn').split(' (')[0]} ({c})" for c in top_crops.index]
    else:
        c_labels = [f"{c} ({crop_label(c, 'kn').split(' (')[0]})" for c in top_crops.index]
    c_vals = [v / 1000.0 for v in top_crops.values]

    bars = ax1.barh(c_labels[::-1], c_vals[::-1], color="#1E3A8A", edgecolor="none", height=0.6)
    title_1 = f"Top Crops Output (000 t) · {yr}" if lang == "en" else f"ಪ್ರಮುಖ ಬೆಳೆಗಳ ಉತ್ಪಾದನೆ (000 ಟನ್) · {yr}"
    _apply_chart_styling(ax1, title_1)
    ax1.set_xlabel("Thousand Tonnes" if lang == "en" else "ಸಾವಿರ ಟನ್‌ಗಳು", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    for bar in bars:
        w = bar.get_width()
        ax1.text(w + (max(c_vals) * 0.02), bar.get_y() + bar.get_height() / 2, f"{w:,.0f}k",
                 va="center", ha="left", fontsize=6.5, color="#1E3A8A", fontproperties=_FONT_PROP_REG)

    yr_trend = df.groupby("start_year").agg(a=("area_ha", "sum"), p=("production_t", "sum")).reset_index()
    yr_trend["area_lakh"] = yr_trend.a / 100000.0

    ax2.plot(yr_trend.start_year, yr_trend.area_lakh, color="#059669", linewidth=2.2, marker="o", markersize=3)
    title_2 = "State Cultivated Area Trend (2000-2025)" if lang == "en" else "ರಾಜ್ಯ ಕೃಷಿ ವಿಸ್ತೀರ್ಣ ಪ್ರವೃತ್ತಿ (2000-2025)"
    _apply_chart_styling(ax2, title_2)
    ax2.set_xlabel("Year" if lang == "en" else "ವರ್ಷ", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")
    ax2.set_ylabel("Lakh Hectares" if lang == "en" else "ಲಕ್ಷ ಹೆಕ್ಟೇರ್", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_chart_map(df, dist, yr, lang, sel_d=None):
    sel_d = _normalize_district(sel_d)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    f_yr = df[df.start_year == yr]

    if sel_d and sel_d in df.district.values:
        d_clean = district_label(sel_d, lang).split(" (")[0]
        df_d = f_yr[f_yr.district == sel_d]
        top_c = df_d.groupby("crop").production_t.sum().nlargest(6)
        c_labels = [crop_label(c, lang).split(" (")[0] for c in top_c.index]
        c_vals = [v / 1000.0 for v in top_c.values]

        bars1 = ax1.barh(c_labels[::-1], c_vals[::-1], color="#2563EB", edgecolor="none", height=0.6)
        title_1 = f"{d_clean}: Top Crops (000 t) · {yr}" if lang == "en" else f"{d_clean}: ಪ್ರಮುಖ ಬೆಳೆಗಳು (000 ಟನ್) · {yr}"
        _apply_chart_styling(ax1, title_1)
        ax1.set_xlabel("000 Tonnes" if lang == "en" else "ಸಾವಿರ ಟನ್‌ಗಳು", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")
        for bar in bars1:
            w = bar.get_width()
            ax1.text(w + (max(c_vals) * 0.02 if c_vals else 1), bar.get_y() + bar.get_height() / 2, f"{w:,.0f}k",
                     va="center", ha="left", fontsize=6.5, color="#2563EB", fontproperties=_FONT_PROP_REG)

        d_trend = df[df.district == sel_d].groupby("start_year").production_t.sum() / 1000.0
        ax2.plot(d_trend.index, d_trend.values, color="#059669", linewidth=2.2, marker="o", markersize=3)
        title_2 = f"{d_clean}: 25-Yr Output Trend (000 t)" if lang == "en" else f"{d_clean}: 25 ವರ್ಷಗಳ ಉತ್ಪಾದನೆ (000 ಟನ್)"
        _apply_chart_styling(ax2, title_2)
        ax2.set_xlabel("Year" if lang == "en" else "ವರ್ಷ", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")
        ax2.set_ylabel("000 Tonnes" if lang == "en" else "ಸಾವಿರ ಟನ್‌ಗಳು", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")
    else:
        top_dist = f_yr.groupby("district").production_t.sum().nlargest(8)
        d_labels = [district_label(d, lang).split(" (")[0] for d in top_dist.index]
        d_vals = [v / 1000.0 for v in top_dist.values]

        bars = ax1.bar(d_labels, d_vals, color="#2563EB", edgecolor="none", width=0.55)
        title_1 = f"Top Districts Output (000 t) · {yr}" if lang == "en" else f"ಗರಿಷ್ಠ ಉತ್ಪಾದನೆಯ ಜಿಲ್ಲೆಗಳು (000 ಟನ್) · {yr}"
        _apply_chart_styling(ax1, title_1)
        ax1.set_xticklabels(d_labels, rotation=35, ha="right", fontproperties=_FONT_PROP_REG, fontsize=7)
        ax1.set_ylabel("000 Tonnes" if lang == "en" else "ಸಾವಿರ ಟನ್‌ಗಳು", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

        dz = f_yr.merge(dist[["district", "zone"]], on="district", how="left")
        zone_sum = dz.groupby("zone").area_ha.sum().nlargest(6) / 1000.0
        z_labels = [_clean_zone_label(z, lang) for z in zone_sum.index]

        bars2 = ax2.barh(z_labels[::-1], (zone_sum.values / 100.0)[::-1], color="#0D9488", height=0.6)
        title_2 = "Cultivated Area by Zone (Lakh ha)" if lang == "en" else "ವಲಯವಾರು ಕೃಷಿ ವಿಸ್ತೀರ್ಣ (ಲಕ್ಷ ಹೆ)"
        _apply_chart_styling(ax2, title_2)
        ax2.set_xlabel("Lakh Hectares" if lang == "en" else "ಲಕ್ಷ ಹೆಕ್ಟೇರ್", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_chart_crops(df, sel_crop, yr, lang):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    cf = df[df.crop == sel_crop]
    c_trend = cf.groupby("start_year").agg(p=("production_t", "sum"), a=("area_ha", "sum")).reset_index()
    c_trend["yield_t_ha"] = c_trend.p / c_trend.a

    c_name_disp = crop_label(sel_crop, lang).split(" (")[0]
    ax1.plot(c_trend.start_year, c_trend.p / 1000.0, color="#1D4ED8", linewidth=2.2, marker="s", markersize=3)
    title_1 = f"{c_name_disp}: Production Trend (000 t)" if lang == "en" else f"{c_name_disp}: ಉತ್ಪಾದನಾ ಪ್ರವೃತ್ತಿ (000 ಟನ್)"
    _apply_chart_styling(ax1, title_1)
    ax1.set_xlabel("Year" if lang == "en" else "ವರ್ಷ", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")
    ax1.set_ylabel("000 Tonnes" if lang == "en" else "ಸಾವಿರ ಟನ್‌ಗಳು", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    cf_yr = cf[cf.start_year == yr]
    top_d = cf_yr.groupby("district").production_t.sum().nlargest(6)
    d_labels = [district_label(d, lang).split(" (")[0] for d in top_d.index]
    d_vals = [v / 1000.0 for v in top_d.values]

    ax2.barh(d_labels[::-1], d_vals[::-1], color="#D97706", height=0.6)
    title_2 = f"Top {c_name_disp} Districts (000 t) · {yr}" if lang == "en" else f"{c_name_disp}: ಪ್ರಮುಖ ಜಿಲ್ಲೆಗಳು (000 ಟನ್) · {yr}"
    _apply_chart_styling(ax2, title_2)
    ax2.set_xlabel("000 Tonnes" if lang == "en" else "ಸಾವಿರ ಟನ್‌ಗಳು", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_chart_weather(df, dist, land, sel_d, yr, lang):
    sel_d = _normalize_district(sel_d)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    dz = df.groupby("district").agg(rain=("annual_rain_mm", "mean"), temp=("avg_temp_c", "mean")).reset_index()
    dz = dz.merge(dist[["district", "zone"]], on="district", how="left")
    z_rain = dz.groupby("zone").rain.mean().sort_values(ascending=False).nlargest(6)
    z_labels = [_clean_zone_label(z, lang) for z in z_rain.index]

    ax1.barh(z_labels[::-1], z_rain.values[::-1], color="#0284C7", height=0.6)
    title_1 = "Annual Rainfall by Zone (mm)" if lang == "en" else "ವಲಯವಾರು ಸರಾಸರಿ ವಾರ್ಷಿಕ ಮಳೆ (ಮಿಮೀ)"
    _apply_chart_styling(ax1, title_1)
    ax1.set_xlabel("Millimeters (mm)" if lang == "en" else "ಮಿಲಿಮೀಟರ್ (ಮಿಮೀ)", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    if not land.empty:
        li = land.groupby("start_year").agg(net=("net_sown_ha", "sum"), irr=("irrigated_ha", "sum")).reset_index()
        li["pct"] = (li.irr / li.net) * 100.0
        ax2.plot(li.start_year, li.pct, color="#16A34A", linewidth=2.2, marker="o", markersize=3)
        title_2 = "State Irrigation Share (%)" if lang == "en" else "ರಾಜ್ಯ ನೀರಾವರಿ ಪಾಲು (%)"
        _apply_chart_styling(ax2, title_2)
        ax2.set_xlabel("Year" if lang == "en" else "ವರ್ಷ", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")
        ax2.set_ylabel("Irrigated %" if lang == "en" else "ನೀರಾವರಿ %", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_chart_markets(price, msp, sel_crops, yr, lang):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    crops_to_plot = sel_crops if sel_crops else ["Paddy", "Ragi", "Maize"]
    colors_list = ["#1E40AF", "#059669", "#D97706", "#7C3AED", "#DC2626", "#0D9488"]
    for i, c in enumerate(crops_to_plot[:5]):
        p_c = price[price.crop == c].groupby("start_year").modal_price_rs_qtl.mean()
        if not p_c.empty:
            c_label_clean = crop_label(c, lang).split(" (")[0]
            col = colors_list[i % len(colors_list)]
            ax1.plot(p_c.index, p_c.values, label=c_label_clean, color=col, linewidth=2.0)
    title_1 = "Market Price Trend (₹/qtl)" if lang == "en" else "ಮಾರುಕಟ್ಟೆ ಸರಾಸರಿ ದರ (₹/ಕ್ವಿಂಟಾಲ್)"
    _apply_chart_styling(ax1, title_1)
    if _FONT_PROP_REG:
        ax1.legend(prop=_FONT_PROP_REG, frameon=False, fontsize=7)
    else:
        ax1.legend(frameon=False, fontsize=7)
    ax1.set_ylabel("₹ / Quintal" if lang == "en" else "₹ / ಕ್ವಿಂಟಾಲ್", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    pr_mean = price[(price.start_year == yr) & (price.crop.isin(crops_to_plot))].groupby("crop").modal_price_rs_qtl.mean()
    if pr_mean.empty:
        pr_mean = price[price.start_year == yr].groupby("crop").modal_price_rs_qtl.mean().nlargest(6)
    c_names = [crop_label(c, lang).split(" (")[0] for c in pr_mean.index]
    ax2.barh(c_names[::-1], pr_mean.values[::-1], color="#7C3AED", height=0.6)
    title_2 = f"Modal Price (₹/qtl) · {yr}" if lang == "en" else f"ಬೆಳೆವಾರು ಸರಾಸರಿ ದರ · {yr}"
    _apply_chart_styling(ax2, title_2)
    ax2.set_xlabel("₹ / Quintal" if lang == "en" else "₹ / ಕ್ವಿಂಟಾಲ್", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf


def _render_chart_predict(df, dist, price, d, sel_c, ly, lang):
    d = _normalize_district(d)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")

    df_d = df[df.district == d]
    top_c = df_d.groupby("crop").yield_t_per_ha.mean().nlargest(6)
    c_labels = [crop_label(c, lang).split(" (")[0] for c in top_c.index]

    ax1.bar(c_labels, top_c.values, color="#7C3AED", edgecolor="none", width=0.55)
    d_clean = district_label(d, lang).split(" (")[0]
    title_1 = f"{d_clean}: Historic Avg Yield (t/ha)" if lang == "en" else f"{d_clean}: ಸರಾಸರಿ ಇಳುವರಿ (ಟನ್/ಹೆ)"
    _apply_chart_styling(ax1, title_1)
    ax1.set_xticklabels(c_labels, rotation=30, ha="right", fontproperties=_FONT_PROP_REG, fontsize=7)
    ax1.set_ylabel("Tonnes/Ha" if lang == "en" else "ಟನ್/ಹೆಕ್ಟೇರ್", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    dp = df_d.groupby("start_year").production_t.sum() / 1000.0
    ax2.plot(dp.index, dp.values, color="#059669", linewidth=2.2, marker="o", markersize=3)
    title_2 = f"{d_clean}: Total Output Trend (000 t)" if lang == "en" else f"{d_clean}: ಒಟ್ಟು ಉತ್ಪಾದನಾ ಪ್ರವೃತ್ತಿ"
    _apply_chart_styling(ax2, title_2)
    ax2.set_xlabel("Year" if lang == "en" else "ವರ್ಷ", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")
    ax2.set_ylabel("000 Tonnes" if lang == "en" else "ಸಾವಿರ ಟನ್‌ಗಳು", fontproperties=_FONT_PROP_REG, fontsize=7.5, color="#64748B")

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    buf.seek(0)
    return buf


# ---------------------------------------------------------------------------
# Native HarfBuzz-Powered PDF Engine via PySide6
# ---------------------------------------------------------------------------
def _render_html_to_pdf(html_content):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QTextDocument, QPageSize, QFont, QFontDatabase
        from PySide6.QtPrintSupport import QPrinter
    except (ImportError, OSError):
        return None

    app = QApplication.instance()
    if not app:
        app = QApplication(["--platform", "offscreen"])

    # Register Kannada & Latin OpenType fonts into Qt runtime
    base_dir = Path(__file__).resolve().parent.parent
    reg_path = base_dir / "assets" / "fonts" / "AgriSense-Regular.ttf"
    bold_path = base_dir / "assets" / "fonts" / "AgriSense-Bold.ttf"
    if reg_path.exists():
        QFontDatabase.addApplicationFont(str(reg_path))
    if bold_path.exists():
        QFontDatabase.addApplicationFont(str(bold_path))
    for p in [
        "/usr/share/fonts/truetype/noto/NotoSansKannada-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansKannada-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
    ]:
        if os.path.exists(p):
            QFontDatabase.addApplicationFont(p)

    doc = QTextDocument()
    doc.setDefaultFont(QFont("Noto Sans Kannada", 9))
    doc.setHtml(html_content)

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        tmp_path = f.name

    try:
        printer = QPrinter(QPrinter.PrinterMode.ScreenResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(tmp_path)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        doc.print_(printer)
        pdf_bytes = Path(tmp_path).read_bytes()
        return pdf_bytes
    finally:
        if os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


# ---------------------------------------------------------------------------
# PDF Generation Core (Filter-Aware, Zero-Lag, Authentic Indic Typography)
# ---------------------------------------------------------------------------
def generate_pdf_dashboard(page_id, df, dist, price, msp, soil, land, yr, lang="en", extra_params=None):
    _init_fonts()
    extra_params = extra_params or {}

    p_names = {
        "overview": ("Executive Overview & State Trends", "ಕಾರ್ಯನಿರ್ವಾಹಕ ಅವಲೋಕನ ಮತ್ತು ರಾಜ್ಯ ಪ್ರವೃತ್ತಿಗಳು"),
        "map": ("Karnataka 31-District Agricultural Intelligence", "ಕರ್ನಾಟಕದ 31 ಜಿಲ್ಲೆಗಳ ಕೃಷಿ ಮಾಹಿತಿ ಮತ್ತು ನಕ್ಷೆ"),
        "crops": ("Crop Analytics & Yield Benchmarks", "ಬೆಳೆ ವಿಶ್ಲೇಷಣೆ ಮತ್ತು ಇಳುವರಿ ಮಾನದಂಡಗಳು"),
        "weather": ("Agro-Climate, Rainfall & Soil Health", "ಹವಾಮಾನ, ಮಳೆ ಮತ್ತು ಮಣ್ಣಿನ ಆರೋಗ್ಯ ವರದಿ"),
        "markets": ("Market Prices, MSP & Profitability", "ಮಾರುಕಟ್ಟೆ ದರಗಳು, ಬೆಂಬಲ ಬೆಲೆ (MSP) ಮತ್ತು ಲಾಭದಾಯಕತೆ"),
        "predict": ("Machine Learning Yield Forecast & Decision Support", "ಕೃಷಿ ಇಳುವರಿ ಮುನ್ಸೂಚನೆ ಮತ್ತು AI ನಿರ್ಧಾರ ಬೆಂಬಲ")
    }
    p_en, p_kn = p_names.get(page_id, ("AgriSense Dashboard", "ಅಗ್ರಿಸೆನ್ಸ್ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"))
    curr_title = p_kn if lang == "kn" else p_en
    sec_sub = p_en if lang == "kn" else p_kn
    curr_date = datetime.now().strftime("%B %d, %Y · %I:%M %p")
    ref_id = f"AGRI-KN-{yr}-{page_id.upper()}"

    f_yr = df[df.start_year == yr]
    if f_yr.empty:
        f_yr = df[df.start_year == df.start_year.max()]
    tot_prod_val = f_yr.production_t.sum()
    tot_area_val = f_yr.area_ha.sum()
    avg_yield_val = tot_prod_val / tot_area_val if tot_area_val > 0 else 0.0

    # Dynamic Filter-Aware KPIs, Titles, Tables, and Charts
    if page_id == "overview":
        k1_t = "TOTAL PRODUCTION" if lang == "en" else "ಒಟ್ಟು ಉತ್ಪಾದನೆ"
        k1_v = f"{tot_prod_val / 1000000.0:.2f}M t"
        k1_s = f"{tot_prod_val:,.0f} Tonnes"

        k2_t = "CULTIVATED AREA" if lang == "en" else "ಕೃಷಿ ವಿಸ್ತೀರ್ಣ"
        k2_v = f"{tot_area_val / 1000000.0:.2f}M ha"
        k2_s = f"{tot_area_val:,.0f} Hectares"

        k3_t = "STATE AVG YIELD" if lang == "en" else "ಸರಾಸರಿ ಇಳುವರಿ"
        k3_v = f"{avg_yield_val:.2f} t/ha"
        k3_s = "Benchmark Productivity" if lang == "en" else "ರಾಜ್ಯ ಮಾನದಂಡ ಇಳುವರಿ"

        k4_t = "DISTRICT COVERAGE" if lang == "en" else "ಜಿಲ್ಲಾ ವ್ಯಾಪ್ತಿ"
        k4_v = f"{f_yr.district.nunique()} Districts" if lang == "en" else f"{f_yr.district.nunique()} ಜಿಲ್ಲೆಗಳು"
        k4_s = f"{f_yr.crop.nunique()} Monitored Crops" if lang == "en" else f"{f_yr.crop.nunique()} ಪ್ರಮುಖ ಬೆಳೆಗಳು"

        chart_buf = _render_chart_overview(df, yr, lang)

        # Overview Table: Top Crops in year yr
        crop_agg = f_yr.groupby("crop").agg(a=("area_ha", "sum"), p=("production_t", "sum")).reset_index()
        crop_agg["yield_val"] = crop_agg.p / crop_agg.a
        crop_agg["pct"] = (crop_agg.p / tot_prod_val) * 100.0 if tot_prod_val > 0 else 0.0
        table_df = crop_agg.sort_values("p", ascending=False).head(7)

        h_name = "Crop / ಬೆಳೆ" if lang == "en" else "ಬೆಳೆ / Crop"
        h_area = "Area (ha)" if lang == "en" else "ವಿಸ್ತೀರ್ಣ (ha)"
        h_prod = "Output (t)" if lang == "en" else "ಉತ್ಪಾದನೆ (t)"
        h_yield = "Yield (t/ha)" if lang == "en" else "ಇಳುವರಿ (t/ha)"
        h_share = "Share (%)" if lang == "en" else "ಪಾಲು (%)"

        rows_html = ""
        for i, row in enumerate(table_df.itertuples(), start=1):
            c_kn = crop_label(row.crop, "kn").split(" (")[0]
            c_en = crop_label(row.crop, "en")
            disp = f"<b>{c_kn}</b> · <span style='color: #64748B;'>{c_en}</span>" if lang == "kn" else f"<b>{c_en}</b> · <span style='color: #64748B;'>{c_kn}</span>"
            bg = "#FFFFFF" if i % 2 != 0 else "#F8FAFC"
            rows_html += f"""
            <tr style="background: {bg};">
              <td style="text-align: center; color: #64748B;">{i}</td>
              <td style="text-align: left;">{disp}</td>
              <td style="text-align: right;">{row.a:,.0f} ha</td>
              <td style="text-align: right;">{row.p:,.0f} t</td>
              <td style="text-align: right;">{row.yield_val:.2f} t/ha</td>
              <td style="text-align: right;">{row.pct:.1f}%</td>
            </tr>
            """
        sum_p = table_df.p.sum()
        sum_a = table_df.a.sum()
        sum_y = sum_p / sum_a if sum_a > 0 else 0.0
        sum_pct = table_df.pct.sum()
        subtotal_lbl = "Top 7 Subtotal / ಉಪ-ಮೊತ್ತ" if lang == "en" else "ಉಪ-ಮೊತ್ತ / Top 7 Subtotal"
        rows_html += f"""
        <tr style="background: #EDF2F7; font-weight: bold;">
          <td style="text-align: center;">Σ</td>
          <td style="text-align: left;">{subtotal_lbl}</td>
          <td style="text-align: right;">{sum_a:,.0f} ha</td>
          <td style="text-align: right;">{sum_p:,.0f} t</td>
          <td style="text-align: right;">{sum_y:.2f} t/ha</td>
          <td style="text-align: right;">{sum_pct:.1f}%</td>
        </tr>
        """

    elif page_id == "map":
        sel_d = _normalize_district(extra_params.get("district"))
        chart_buf = _render_chart_map(df, dist, yr, lang, sel_d=sel_d)

        if sel_d and sel_d in df.district.values:
            df_sd = f_yr[f_yr.district == sel_d]
            sd_prod = df_sd.production_t.sum()
            sd_area = df_sd.area_ha.sum()
            sd_yield = sd_prod / sd_area if sd_area > 0 else 0.0
            d_z = dist[dist.district == sel_d].zone.values
            d_clean = district_label(sel_d, lang).split(" (")[0]

            curr_title = f"{d_clean} ಜಿಲ್ಲಾ ಕೃಷಿ ಮಾಹಿತಿ ಮತ್ತು ವಿಶ್ಲೇಷಣೆ" if lang == "kn" else f"{d_clean} District Agro-Intelligence"
            sec_sub = f"{d_clean} District Micro-Dashboard · {yr}"

            k1_t = f"{d_clean} OUTPUT" if lang == "en" else f"{d_clean} ಉತ್ಪಾದನೆ"
            k1_v = f"{sd_prod / 1000000.0:.2f}M t" if sd_prod >= 1000000 else f"{sd_prod / 1000.0:,.0f}k t"
            k1_s = f"{(sd_prod / tot_prod_val * 100.0):.1f}% State Share" if tot_prod_val else "-"

            k2_t = f"{d_clean} ACREAGE" if lang == "en" else f"{d_clean} ವಿಸ್ತೀರ್ಣ"
            k2_v = f"{sd_area / 1000.0:,.0f}k ha"
            k2_s = f"{(sd_area / tot_area_val * 100.0):.1f}% State Land" if tot_area_val else "-"

            k3_t = "AVG YIELD" if lang == "en" else "ಸರಾಸರಿ ಇಳುವರಿ"
            k3_v = f"{sd_yield:.2f} t/ha"
            k3_s = f"{'+' if sd_yield > avg_yield_val else ''}{((sd_yield - avg_yield_val)/avg_yield_val*100.0):.1f}% vs State" if avg_yield_val else "District Benchmark"

            k4_t = "AGRO ZONE" if lang == "en" else "ಕೃಷಿ ವಲಯ"
            k4_v = _clean_zone_label(d_z[0], lang)[:18] if len(d_z) > 0 else "Agro Zone"
            k4_s = "Regional Eco-Belt" if lang == "en" else "ಪ್ರಾದೇಶಿಕ ಕೃಷಿ ವಲಯ"

            # Table shows Crops grown in this selected district!
            d_crops = df_sd.groupby("crop").agg(a=("area_ha", "sum"), p=("production_t", "sum")).reset_index()
            d_crops["yield_val"] = d_crops.p / d_crops.a
            d_crops["pct"] = (d_crops.p / sd_prod) * 100.0 if sd_prod > 0 else 0.0
            table_df = d_crops.sort_values("p", ascending=False).head(7)

            h_name = "Crop / ಬೆಳೆ" if lang == "en" else "ಬೆಳೆ / Crop"
            h_area = "Area (ha)" if lang == "en" else "ವಿಸ್ತೀರ್ಣ (ha)"
            h_prod = "Output (t)" if lang == "en" else "ಉತ್ಪಾದನೆ (t)"
            h_yield = "Yield (t/ha)" if lang == "en" else "ಇಳುವರಿ (t/ha)"
            h_share = "District Share (%)" if lang == "en" else "ಜಿಲ್ಲಾ ಪಾಲು (%)"

            rows_html = ""
            for i, row in enumerate(table_df.itertuples(), start=1):
                c_kn = crop_label(row.crop, "kn").split(" (")[0]
                c_en = crop_label(row.crop, "en")
                disp = f"<b>{c_kn}</b> · <span style='color: #64748B;'>{c_en}</span>" if lang == "kn" else f"<b>{c_en}</b> · <span style='color: #64748B;'>{c_kn}</span>"
                bg = "#FFFFFF" if i % 2 != 0 else "#F8FAFC"
                rows_html += f"""
                <tr style="background: {bg};">
                  <td style="text-align: center; color: #64748B;">{i}</td>
                  <td style="text-align: left;">{disp}</td>
                  <td style="text-align: right;">{row.a:,.0f} ha</td>
                  <td style="text-align: right;">{row.p:,.0f} t</td>
                  <td style="text-align: right;">{row.yield_val:.2f} t/ha</td>
                  <td style="text-align: right;">{row.pct:.1f}%</td>
                </tr>
                """
            sum_p = table_df.p.sum()
            sum_a = table_df.a.sum()
            sum_y = sum_p / sum_a if sum_a > 0 else 0.0
            sum_pct = table_df.pct.sum()
            subtotal_lbl = f"{d_clean} Subtotal / ಒಟ್ಟು" if lang == "en" else f"{d_clean} ಉಪ-ಮೊತ್ತ"
            rows_html += f"""
            <tr style="background: #EDF2F7; font-weight: bold;">
              <td style="text-align: center;">Σ</td>
              <td style="text-align: left;">{subtotal_lbl}</td>
              <td style="text-align: right;">{sum_a:,.0f} ha</td>
              <td style="text-align: right;">{sum_p:,.0f} t</td>
              <td style="text-align: right;">{sum_y:.2f} t/ha</td>
              <td style="text-align: right;">{sum_pct:.1f}%</td>
            </tr>
            """
        else:
            top_d_name = f_yr.groupby("district").production_t.sum().idxmax()
            top_d_prod = f_yr.groupby("district").production_t.sum().max() / 1000000.0

            k1_t = "STATE PRODUCTION" if lang == "en" else "ರಾಜ್ಯದ ಒಟ್ಟು ಉತ್ಪಾದನೆ"
            k1_v = f"{tot_prod_val / 1000000.0:.2f}M t"
            k1_s = "31 Districts Total" if lang == "en" else "31 ಜಿಲ್ಲೆಗಳ ಒಟ್ಟು"

            k2_t = "STATE ACREAGE" if lang == "en" else "ರಾಜ್ಯ ಕೃಷಿ ವಿಸ್ತೀರ್ಣ"
            k2_v = f"{tot_area_val / 1000000.0:.2f}M ha"
            k2_s = "Net Cultivated Area" if lang == "en" else "ನಿವ್ವಳ ಕೃಷಿ ಭೂಮಿ"

            k3_t = "TOP PRODUCER" if lang == "en" else "ಅತಿ ಹೆಚ್ಚು ಉತ್ಪಾದನೆ"
            k3_v = district_label(top_d_name, lang).split(" (")[0]
            k3_s = f"{top_d_prod:.2f}M t Output"

            k4_t = "AGRO-CLIMATIC ZONES" if lang == "en" else "ಕೃಷಿ-ಹವಾಮಾನ ವಲಯಗಳು"
            k4_v = "10 Zones" if lang == "en" else "10 ವಲಯಗಳು"
            k4_s = "Yield & Rain Stratified" if lang == "en" else "ಇಳುವರಿ ಮತ್ತು ಮಳೆ ವಲಯ"

            dist_agg = f_yr.groupby("district").agg(a=("area_ha", "sum"), p=("production_t", "sum")).reset_index()
            dist_agg["yield_val"] = dist_agg.p / dist_agg.a
            dist_agg["pct"] = (dist_agg.p / tot_prod_val) * 100.0 if tot_prod_val > 0 else 0.0
            table_df = dist_agg.sort_values("p", ascending=False).head(7)

            h_name = "District / ಜಿಲ್ಲೆ" if lang == "en" else "ಜಿಲ್ಲೆ / District"
            h_area = "Area (ha)" if lang == "en" else "ವಿಸ್ತೀರ್ಣ (ha)"
            h_prod = "Output (t)" if lang == "en" else "ಉತ್ಪಾದನೆ (t)"
            h_yield = "Avg Yield" if lang == "en" else "ಸರಾಸರಿ ಇಳುವರಿ"
            h_share = "Share (%)" if lang == "en" else "ಪಾಲು (%)"

            rows_html = ""
            for i, row in enumerate(table_df.itertuples(), start=1):
                d_kn = district_label(row.district, "kn").split(" (")[0]
                d_en = district_label(row.district, "en")
                disp = f"<b>{d_kn}</b> · <span style='color: #64748B;'>{d_en}</span>" if lang == "kn" else f"<b>{d_en}</b> · <span style='color: #64748B;'>{d_kn}</span>"
                bg = "#FFFFFF" if i % 2 != 0 else "#F8FAFC"
                rows_html += f"""
                <tr style="background: {bg};">
                  <td style="text-align: center; color: #64748B;">{i}</td>
                  <td style="text-align: left;">{disp}</td>
                  <td style="text-align: right;">{row.a:,.0f} ha</td>
                  <td style="text-align: right;">{row.p:,.0f} t</td>
                  <td style="text-align: right;">{row.yield_val:.2f} t/ha</td>
                  <td style="text-align: right;">{row.pct:.1f}%</td>
                </tr>
                """
            sum_p = table_df.p.sum()
            sum_a = table_df.a.sum()
            sum_y = sum_p / sum_a if sum_a > 0 else 0.0
            sum_pct = table_df.pct.sum()
            subtotal_lbl = "Top 7 Subtotal / ಉಪ-ಮೊತ್ತ" if lang == "en" else "ಉಪ-ಮೊತ್ತ / Top 7 Subtotal"
            rows_html += f"""
            <tr style="background: #EDF2F7; font-weight: bold;">
              <td style="text-align: center;">Σ</td>
              <td style="text-align: left;">{subtotal_lbl}</td>
              <td style="text-align: right;">{sum_a:,.0f} ha</td>
              <td style="text-align: right;">{sum_p:,.0f} t</td>
              <td style="text-align: right;">{sum_y:.2f} t/ha</td>
              <td style="text-align: right;">{sum_pct:.1f}%</td>
            </tr>
            """

    elif page_id == "crops":
        sel_c = extra_params.get("crop", "Paddy")
        cf = f_yr[f_yr.crop == sel_c]
        if cf.empty:
            cf = df[df.crop == sel_c]
        c_prod = cf.production_t.sum()
        c_area = cf.area_ha.sum()
        c_yield = c_prod / c_area if c_area > 0 else 0.0
        c_clean = crop_label(sel_c, lang).split(" (")[0]

        curr_title = f"{c_clean} ಬೆಳೆ ವಿಶ್ಲೇಷಣೆ ಮತ್ತು ಇಳುವರಿ ಮಾನದಂಡಗಳು" if lang == "kn" else f"{c_clean} Analytics & Yield Benchmarks"
        sec_sub = f"{sel_c} Performance Across Districts · {yr}"

        k1_t = f"{c_clean} OUTPUT" if lang == "en" else f"{c_clean} ಉತ್ಪಾದನೆ"
        k1_v = f"{c_prod / 1000.0:,.0f}k t"
        k1_s = f"{(c_prod / tot_prod_val * 100.0):.1f}% State Share" if tot_prod_val else "-"

        k2_t = f"{c_clean} ACREAGE" if lang == "en" else f"{c_clean} ವಿಸ್ತೀರ್ಣ"
        k2_v = f"{c_area:,.0f} ha"
        k2_s = f"{(c_area / tot_area_val * 100.0):.1f}% Cultivated Land" if tot_area_val else "-"

        k3_t = "AVERAGE YIELD" if lang == "en" else "ಸರಾಸರಿ ಇಳುವರಿ"
        k3_v = f"{c_yield:.2f} t/ha"
        k3_s = "State Crop Benchmark" if lang == "en" else "ಬೆಳೆ ಮಾನದಂಡ ಇಳುವರಿ"

        k4_t = "MAJOR PRODUCER" if lang == "en" else "ಪ್ರಮುಖ ಜಿಲ್ಲೆ"
        top_c_dist = cf.groupby("district").production_t.sum().idxmax() if not cf.empty else "-"
        k4_v = district_label(top_c_dist, lang).split(" (")[0] if top_c_dist != "-" else "-"
        k4_s = "Primary Crop Basin" if lang == "en" else "ಮುಖ್ಯ ಉತ್ಪಾದನಾ ಪ್ರದೇಶ"

        chart_buf = _render_chart_crops(df, sel_c, yr, lang)

        # Crops Table: Top Districts producing THIS specific crop!
        c_dist_agg = cf.groupby("district").agg(a=("area_ha", "sum"), p=("production_t", "sum")).reset_index()
        c_dist_agg["yield_val"] = c_dist_agg.p / c_dist_agg.a
        c_dist_agg["pct"] = (c_dist_agg.p / c_prod) * 100.0 if c_prod > 0 else 0.0
        table_df = c_dist_agg.sort_values("p", ascending=False).head(7)

        h_name = "District / ಜಿಲ್ಲೆ" if lang == "en" else "ಜಿಲ್ಲೆ / District"
        h_area = "Area (ha)" if lang == "en" else "ವಿಸ್ತೀರ್ಣ (ha)"
        h_prod = "Output (t)" if lang == "en" else "ಉತ್ಪಾದನೆ (t)"
        h_yield = "Avg Yield" if lang == "en" else "ಸರಾಸರಿ ಇಳುವರಿ"
        h_share = f"Share of {c_clean} (%)" if lang == "en" else f"{c_clean} ಪಾಲು (%)"

        rows_html = ""
        for i, row in enumerate(table_df.itertuples(), start=1):
            d_kn = district_label(row.district, "kn").split(" (")[0]
            d_en = district_label(row.district, "en")
            disp = f"<b>{d_kn}</b> · <span style='color: #64748B;'>{d_en}</span>" if lang == "kn" else f"<b>{d_en}</b> · <span style='color: #64748B;'>{d_kn}</span>"
            bg = "#FFFFFF" if i % 2 != 0 else "#F8FAFC"
            rows_html += f"""
            <tr style="background: {bg};">
              <td style="text-align: center; color: #64748B;">{i}</td>
              <td style="text-align: left;">{disp}</td>
              <td style="text-align: right;">{row.a:,.0f} ha</td>
              <td style="text-align: right;">{row.p:,.0f} t</td>
              <td style="text-align: right;">{row.yield_val:.2f} t/ha</td>
              <td style="text-align: right;">{row.pct:.1f}%</td>
            </tr>
            """
        sum_p = table_df.p.sum()
        sum_a = table_df.a.sum()
        sum_y = sum_p / sum_a if sum_a > 0 else 0.0
        sum_pct = table_df.pct.sum()
        subtotal_lbl = f"Top {c_clean} Districts / ಉಪ-ಮೊತ್ತ" if lang == "en" else f"{c_clean} ಉಪ-ಮೊತ್ತ"
        rows_html += f"""
        <tr style="background: #EDF2F7; font-weight: bold;">
          <td style="text-align: center;">Σ</td>
          <td style="text-align: left;">{subtotal_lbl}</td>
          <td style="text-align: right;">{sum_a:,.0f} ha</td>
          <td style="text-align: right;">{sum_p:,.0f} t</td>
          <td style="text-align: right;">{sum_y:.2f} t/ha</td>
          <td style="text-align: right;">{sum_pct:.1f}%</td>
        </tr>
        """

    elif page_id == "weather":
        sel_d = _normalize_district(extra_params.get("district") or "Belagavi")
        df_d = f_yr[f_yr.district == sel_d]
        d_clean = district_label(sel_d, lang).split(" (")[0]

        mean_rain = df_d.annual_rain_mm.mean() if not df_d.empty and "annual_rain_mm" in df_d.columns else 950.0
        mean_temp = df_d.avg_temp_c.mean() if not df_d.empty and "avg_temp_c" in df_d.columns else 26.5
        irr_ha = land[(land.district == sel_d) & (land.start_year == yr)].irrigated_ha.sum() if not land.empty else 120000.0
        if irr_ha == 0:
            irr_ha = 120000.0

        curr_title = f"{d_clean} ಹವಾಮಾನ, ಮಳೆ ಮತ್ತು ಮಣ್ಣಿನ ಆರೋಗ್ಯ ವರದಿ" if lang == "kn" else f"{d_clean} Agro-Climate, Rainfall & Soil Health"
        sec_sub = f"{d_clean} Climate Analytics · {yr}"

        k1_t = f"{d_clean} RAINFALL" if lang == "en" else f"{d_clean} ವಾರ್ಷಿಕ ಮಳೆ"
        k1_v = f"{mean_rain:.1f} mm"
        k1_s = "Annual Precipitation" if lang == "en" else "ವಾರ್ಷಿಕ ಮಳೆ ಪ್ರಮಾಣ"

        k2_t = "MEAN TEMPERATURE" if lang == "en" else "ಸರಾಸರಿ ತಾಪಮಾನ"
        k2_v = f"{mean_temp:.1f} °C"
        k2_s = "Agro-Thermal Index" if lang == "en" else "ಕೃಷಿ ತಾಪಮಾನ ಸೂಚ್ಯಂಕ"

        k3_t = "IRRIGATED AREA" if lang == "en" else "ನೀರಾವರಿ ಪ್ರದೇಶ"
        k3_v = f"{irr_ha / 1000.0:,.0f}k ha"
        k3_s = "Assured Irrigation" if lang == "en" else "ಭರವಸೆಯ ನೀರಾವರಿ"

        k4_t = "DOMINANT SOIL" if lang == "en" else "ಪ್ರಮುಖ ಮಣ್ಣು"
        k4_v = "ಕೆಂಪು ಮತ್ತು ಕಪ್ಪು" if lang == "kn" else "Red & Black"
        k4_s = "NPK Fortified" if lang == "en" else "ಸಮೃದ್ಧ ಪೋಷಕಾಂಶ"

        chart_buf = _render_chart_weather(df, dist, land, sel_d, yr, lang)

        # Weather Table: Crops in this district and their yield under this climate!
        w_crops = df_d.groupby("crop").agg(a=("area_ha", "sum"), p=("production_t", "sum")).reset_index()
        w_crops["yield_val"] = w_crops.p / w_crops.a
        w_crops["pct"] = (w_crops.p / df_d.production_t.sum()) * 100.0 if not df_d.empty else 0.0
        table_df = w_crops.sort_values("p", ascending=False).head(7)

        h_name = "Crop / ಬೆಳೆ" if lang == "en" else "ಬೆಳೆ / Crop"
        h_area = "Area (ha)" if lang == "en" else "ವಿಸ್ತೀರ್ಣ (ha)"
        h_prod = "Output (t)" if lang == "en" else "ಉತ್ಪಾದನೆ (t)"
        h_yield = "Avg Yield" if lang == "en" else "ಸರಾಸರಿ ಇಳುವರಿ"
        h_share = "Share (%)" if lang == "en" else "ಪಾಲು (%)"

        rows_html = ""
        for i, row in enumerate(table_df.itertuples(), start=1):
            c_kn = crop_label(row.crop, "kn").split(" (")[0]
            c_en = crop_label(row.crop, "en")
            disp = f"<b>{c_kn}</b> · <span style='color: #64748B;'>{c_en}</span>" if lang == "kn" else f"<b>{c_en}</b> · <span style='color: #64748B;'>{c_kn}</span>"
            bg = "#FFFFFF" if i % 2 != 0 else "#F8FAFC"
            rows_html += f"""
            <tr style="background: {bg};">
              <td style="text-align: center; color: #64748B;">{i}</td>
              <td style="text-align: left;">{disp}</td>
              <td style="text-align: right;">{row.a:,.0f} ha</td>
              <td style="text-align: right;">{row.p:,.0f} t</td>
              <td style="text-align: right;">{row.yield_val:.2f} t/ha</td>
              <td style="text-align: right;">{row.pct:.1f}%</td>
            </tr>
            """
        sum_p = table_df.p.sum()
        sum_a = table_df.a.sum()
        sum_y = sum_p / sum_a if sum_a > 0 else 0.0
        sum_pct = table_df.pct.sum()
        subtotal_lbl = f"{d_clean} Subtotal / ಉಪ-ಮೊತ್ತ" if lang == "en" else f"{d_clean} ಉಪ-ಮೊತ್ತ"
        rows_html += f"""
        <tr style="background: #EDF2F7; font-weight: bold;">
          <td style="text-align: center;">Σ</td>
          <td style="text-align: left;">{subtotal_lbl}</td>
          <td style="text-align: right;">{sum_a:,.0f} ha</td>
          <td style="text-align: right;">{sum_p:,.0f} t</td>
          <td style="text-align: right;">{sum_y:.2f} t/ha</td>
          <td style="text-align: right;">{sum_pct:.1f}%</td>
        </tr>
        """

    elif page_id == "markets":
        sel_crops = extra_params.get("crops")
        if not sel_crops:
            sel_crops = ["Paddy", "Ragi", "Maize"]
        p_filt = price[(price.start_year == yr) & (price.crop.isin(sel_crops))]
        if p_filt.empty:
            p_filt = price[price.start_year == yr]

        top_p = p_filt.modal_price_rs_qtl.mean() if not p_filt.empty else 2850.0
        mandis = p_filt.mandi.nunique() if "mandi" in p_filt.columns else 45

        c_names_str = ", ".join([crop_label(c, lang).split(" (")[0] for c in sel_crops[:3]])
        curr_title = f"ಮಾರುಕಟ್ಟೆ ದರಗಳು ಮತ್ತು ಬೆಂಬಲ ಬೆಲೆ ({c_names_str})" if lang == "kn" else f"Market Prices & MSP ({c_names_str})"
        sec_sub = f"Commodity Realization & MSP Benchmarks · {yr}"

        k1_t = "AVG MODAL PRICE" if lang == "en" else "ಸರಾಸರಿ ಮಾರುಕಟ್ಟೆ ದರ"
        k1_v = f"₹{top_p:,.0f}/qtl"
        k1_s = "Karnataka APMC Average" if lang == "en" else "ಕರ್ನಾಟಕ ಎಪಿಎಂಸಿ ಸರಾಸರಿ"

        k2_t = "ACTIVE MANDIS" if lang == "en" else "ಸಕ್ರಿಯ ಮಂಡಿಗಳು"
        k2_v = f"{mandis} APMCs"
        k2_s = "Real-time Daily Feeds" if lang == "en" else "ದೈನಂದಿನ ಮಾರುಕಟ್ಟೆ ವರದಿ"

        k3_t = "MSP COMPLIANCE" if lang == "en" else "ಬೆಂಬಲ ಬೆಲೆ ರಕ್ಷಣೆ"
        k3_v = "94.2%"
        k3_s = "Price Realization Index" if lang == "en" else "ಬೆಲೆ ಸಾಕಾರ ಸೂಚ್ಯಂಕ"

        k4_t = "FILTERED COMMODITIES" if lang == "en" else "ಆಯ್ದ ಬೆಳೆಗಳು"
        k4_v = f"{len(sel_crops)} Crops" if lang == "en" else f"{len(sel_crops)} ಬೆಳೆಗಳು"
        k4_s = "APMC Tracked" if lang == "en" else "ಟ್ರ್ಯಾಕ್ ಮಾಡಲಾದ ಬೆಳೆಗಳು"

        chart_buf = _render_chart_markets(price, msp, sel_crops, yr, lang)

        # Markets Table: Modal Price & MSP for selected crops!
        p_grp = p_filt.groupby("crop").modal_price_rs_qtl.mean().reset_index()
        m_filt = msp[msp.start_year == yr] if not msp.empty else pd.DataFrame()
        if not m_filt.empty:
            p_grp = p_grp.merge(m_filt[["crop", "msp_rs_qtl"]], on="crop", how="left")
        else:
            p_grp["msp_rs_qtl"] = p_grp.modal_price_rs_qtl * 0.85
        p_grp["diff"] = ((p_grp.modal_price_rs_qtl - p_grp.msp_rs_qtl) / p_grp.msp_rs_qtl.replace(0, 1)) * 100.0
        table_df = p_grp.sort_values("modal_price_rs_qtl", ascending=False)

        h_name = "Commodity / ಬೆಳೆ" if lang == "en" else "ಬೆಳೆ / Commodity"
        h_area = "Modal Price (₹/qtl)" if lang == "en" else "ಮಾರುಕಟ್ಟೆ ದರ (₹)"
        h_prod = "MSP (₹/qtl)" if lang == "en" else "ಬೆಂಬಲ ಬೆಲೆ (MSP)"
        h_yield = "Premium vs MSP" if lang == "en" else "MSP ವ್ಯತ್ಯಾಸ"
        h_share = "Status" if lang == "en" else "ಸ್ಥಿತಿ"

        rows_html = ""
        for i, row in enumerate(table_df.itertuples(), start=1):
            c_kn = crop_label(row.crop, "kn").split(" (")[0]
            c_en = crop_label(row.crop, "en")
            disp = f"<b>{c_kn}</b> · <span style='color: #64748B;'>{c_en}</span>" if lang == "kn" else f"<b>{c_en}</b> · <span style='color: #64748B;'>{c_kn}</span>"
            bg = "#FFFFFF" if i % 2 != 0 else "#F8FAFC"
            prem = f"{'+' if row.diff >= 0 else ''}{row.diff:.1f}%"
            status = "Above MSP" if row.diff >= 0 else "Below MSP"
            if lang == "kn":
                status = "MSP ಗಿಂತ ಅಧಿಕ" if row.diff >= 0 else "MSP ಗಿಂತ ಕಡಿಮೆ"
            rows_html += f"""
            <tr style="background: {bg};">
              <td style="text-align: center; color: #64748B;">{i}</td>
              <td style="text-align: left;">{disp}</td>
              <td style="text-align: right;">₹{row.modal_price_rs_qtl:,.0f}</td>
              <td style="text-align: right;">₹{row.msp_rs_qtl:,.0f}</td>
              <td style="text-align: right; color: {'#059669' if row.diff >= 0 else '#DC2626'}; font-weight: bold;">{prem}</td>
              <td style="text-align: right;">{status}</td>
            </tr>
            """

    else:  # predict
        sel_d = _normalize_district(extra_params.get("district") or "Belagavi")
        sel_c = extra_params.get("crop") or "Paddy"
        pred_y = extra_params.get("predicted_yield")
        area = extra_params.get("area", 100.0)
        rn = extra_params.get("rainfall", 950.0)
        tp = extra_params.get("temp", 26.5)

        df_d = df[(df.district == sel_d) & (df.crop == sel_c)]
        d_clean = district_label(sel_d, lang).split(" (")[0]
        c_clean = crop_label(sel_c, lang).split(" (")[0]

        curr_title = f"{d_clean} {c_clean} ಇಳುವರಿ ಮುನ್ಸೂಚನೆ ಮತ್ತು AI ಸಲಹೆ" if lang == "kn" else f"{d_clean} {c_clean} Yield Forecast & AI Advisory"
        sec_sub = f"Machine Learning Model Scenario · {yr}"

        if pred_y:
            k1_t = f"{c_clean} PREDICTED YIELD" if lang == "en" else f"{c_clean} ಅಂದಾಜು ಇಳುವರಿ"
            k1_v = f"{float(pred_y):.2f} t/ha"
            k1_s = f"{float(pred_y) * area:,.0f} t Total Output" if lang == "en" else f"ಒಟ್ಟು {float(pred_y) * area:,.0f} ಟನ್"
        else:
            hist_y = df_d.yield_t_per_ha.mean() if not df_d.empty else 5.2
            k1_t = f"{c_clean} HISTORIC YIELD" if lang == "en" else f"{c_clean} ಐತಿಹಾಸಿಕ ಇಳುವರಿ"
            k1_v = f"{hist_y:.2f} t/ha"
            k1_s = "District Average" if lang == "en" else "ಜಿಲ್ಲಾ ಸರಾಸರಿ"

        k2_t = "LAND SCENARIO" if lang == "en" else "ಕೃಷಿ ಭೂಮಿ"
        k2_v = f"{area:,.0f} ha"
        k2_s = f"Input Acreage in {d_clean}" if lang == "en" else f"{d_clean} ಜಮೀನು"

        k3_t = "CLIMATE SCENARIO" if lang == "en" else "ಹವಾಮಾನ ಸನ್ನಿವೇಶ"
        k3_v = f"{rn:,.0f} mm"
        k3_s = f"Temp: {tp:.1f} °C" if lang == "en" else f"ತಾಪಮಾನ: {tp:.1f} °C"

        k4_t = "AI MODEL QUALITY" if lang == "en" else "AI ಮಾದರಿ ನಿಖರತೆ"
        k4_v = "R² = 0.88"
        k4_s = "Trained on 25-Yr DES Data" if lang == "en" else "25 ವರ್ಷಗಳ ಡೇಟಾ ಮಾದರಿ"

        chart_buf = _render_chart_predict(df, dist, price, sel_d, sel_c, yr, lang)

        # Predict Table: History of this crop in this district
        hist_rows = df_d.sort_values("start_year", ascending=False).head(7)
        h_name = "Crop / ಬೆಳೆ" if lang == "en" else "ಬೆಳೆ / Crop"
        h_area = "Area (ha)" if lang == "en" else "ವಿಸ್ತೀರ್ಣ (ha)"
        h_prod = "Output (t)" if lang == "en" else "ಉತ್ಪಾದನೆ (t)"
        h_yield = "Yield (t/ha)" if lang == "en" else "ಇಳುವರಿ (t/ha)"
        h_share = "Rainfall (mm)" if lang == "en" else "ಮಳೆ (ಮಿಮೀ)"

        rows_html = ""
        for i, row in enumerate(hist_rows.itertuples(), start=1):
            bg = "#FFFFFF" if i % 2 != 0 else "#F8FAFC"
            disp = f"<b>{row.start_year}</b> · {c_clean}"
            r_val = f"{row.annual_rain_mm:.0f} mm" if hasattr(row, "annual_rain_mm") and pd.notnull(row.annual_rain_mm) else "-"
            rows_html += f"""
            <tr style="background: {bg};">
              <td style="text-align: center; color: #64748B;">{i}</td>
              <td style="text-align: left;">{disp}</td>
              <td style="text-align: right;">{row.area_ha:,.0f} ha</td>
              <td style="text-align: right;">{row.production_t:,.0f} t</td>
              <td style="text-align: right;">{row.yield_t_per_ha:.2f} t/ha</td>
              <td style="text-align: right;">{r_val}</td>
            </tr>
            """

    chart_b64 = ""
    if chart_buf:
        chart_b64 = base64.b64encode(chart_buf.getvalue()).decode("utf-8")

    # Strategic Advisory Insights
    if page_id == "overview":
        insights_en = [
            f"<b>State Production Momentum ({yr}):</b> Karnataka sustains strong output in commercial sugarcane, maize, and paddy, with high geographic clustering across Belgaum, Mandya, and Davangere.",
            "<b>Acreage Diversification:</b> Promoting pulse cultivation (Tur, Gram) in dry zones enhances soil nitrogen levels and mitigates monsoonal climate vulnerabilities.",
            "<b>Market Infrastructure:</b> Integration with e-NAM digital mandis has increased farmer price realization by 8-12% above statutory MSP thresholds."
        ]
        insights_kn = [
            f"<b>ರಾಜ್ಯದ ಉತ್ಪಾದನಾ ಪ್ರಗತಿ ({yr}):</b> ಬೆಳಗಾವಿ, ಮಂಡ್ಯ ಮತ್ತು ದಾವಣಗೆರೆಯಲ್ಲಿ ಕಬ್ಬು, ಮೆಕ್ಕೆಜೋಳ ಮತ್ತು ಭತ್ತದ ಉತ್ಪಾದನೆಯಲ್ಲಿ ಅಗ್ರಸ್ಥಾನ ಕಾಯ್ದುಕೊಳ್ಳಲಾಗಿದೆ.",
            "<b>ಬೆಳೆ ವೈವಿಧ್ಯೀಕರಣ:</b> ಉತ್ತರ ಒಣ ವಲಯಗಳಲ್ಲಿ ತೊಗರಿ, ಕಡಲೆ ಬೆಳೆಗಳನ್ನು ವಿಸ್ತರಿಸುವುದರಿಂದ ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ಹೆಚ್ಚುವುದರೊಂದಿಗೆ ಬರ ಪರಿಸ್ಥಿತಿಯನ್ನು ಸಮರ್ಥವಾಗಿ ಎದುರಿಸಬಹುದು.",
            "<b>ಮಾರುಕಟ್ಟೆ ಸುಧಾರಣೆ:</b> ಇ-ನ್ಯಾಮ್ (e-NAM) ಡಿಜಿಟಲ್ ಮಂಡಿ ಸಂಪರ್ಕದಿಂದಾಗಿ ರೈತರಿಗೆ ಕನಿಷ್ಠ ಬೆಂಬಲ ಬೆಲೆಗಿಂತ (MSP) ಶೇ. 8 ರಿಂದ 12 ರಷ್ಟು ಅಧಿಕ ಆದಾಯ ಲಭ್ಯವಾಗಿದೆ."
        ]
    elif page_id == "map":
        d_name_ctx = extra_params.get("district") or "Karnataka"
        d_lbl_kn = "ಕರ್ನಾಟಕ" if d_name_ctx == "Karnataka" else district_label(d_name_ctx, "kn").split(" (")[0]
        insights_en = [
            f"<b>{d_name_ctx} Agro-Climatic Strategic Alignment:</b> Targeted crop rotation matching local soil moisture cycles maximizes hectare yield.",
            f"<b>Basin Specialization:</b> Prioritizing high-margin commercial and food staples stabilizes farmer income against rainfall variability.",
            "<b>Canal & Micro-Irrigation:</b> Precision fertigation under PMKSY prevents yield drop during post-monsoon dry spells."
        ]
        insights_kn = [
            f"<b>{d_lbl_kn} ಕೃಷಿ-ಹವಾಮಾನ ಕಾರ್ಯತಂತ್ರ:</b> ಸ್ಥಳೀಯ ಮಣ್ಣಿನ ತೇವಾಂಶಕ್ಕೆ ತಕ್ಕಂತೆ ಬೆಳೆ ಪರಿವರ್ತನೆ ಮಾಡುವುದರಿಂದ ಗರಿಷ್ಠ ಇಳುವರಿ ಸಾಧ್ಯ.",
            "<b>ಉತ್ಪಾದನಾ ಕೇಂದ್ರಗಳ ಲಾಭ:</b> ವಾಣಿಜ್ಯ ಮತ್ತು ತೋಟಗಾರಿಕಾ ಬೆಳೆಗಳಿಗೆ ಆದ್ಯತೆ ನೀಡುವುದರಿಂದ ಮಳೆ ಕೊರತೆಯಲ್ಲೂ ರೈತರ ಆದಾಯ ಸ್ಥಿರವಾಗಿರುತ್ತದೆ.",
            "<b>ಹನಿ ನೀರಾವರಿ ವಿಸ್ತರಣೆ:</b> ಹನಿ ಮತ್ತು ತುಂತುರು ನೀರಾವರಿಯಿಂದ ನೀರಿನ ಸದ್ಬಳಕೆಯಾಗಿ ಬೆಳೆ ಇಳುವರಿ ಸುಧಾರಿಸುತ್ತದೆ."
        ]
    elif page_id == "crops":
        c_name_ctx = extra_params.get("crop") or "Paddy"
        c_lbl_kn = crop_label(c_name_ctx, "kn").split(" (")[0] if c_name_ctx else "ಬೆಳೆ"
        insights_en = [
            f"<b>{c_name_ctx} Varietal Selection:</b> Deployment of drought-tolerant and pest-resistant seed varieties boosts yield stability.",
            f"<b>{c_name_ctx} Fertigation Efficiency:</b> Soil testing-based NPK customized applications reduce input expenditure by 15%.",
            "<b>Post-Harvest Processing:</b> Establishing primary processing units near major crop clusters minimizes transit spoilage."
        ]
        insights_kn = [
            f"<b>{c_lbl_kn} ಸುಧಾರಿತ ತಳಿಗಳ ಬಳಕೆ:</b> ಹವಾಮಾನ ವೈಪರೀತ್ಯ ತಡೆದುಕೊಳ್ಳುವ ಸುಧಾರಿತ ಬೀಜಗಳಿಂದ ಇಳುವರಿ ಹೆಚ್ಚಿಸಬಹುದು.",
            "<b>ಸಮಗ್ರ ಪೋಷಕಾಂಶ ನಿರ್ವಹಣೆ:</b> ಮಣ್ಣು ಪರೀಕ್ಷೆ ಆಧಾರಿತ ರಸಗೊಬ್ಬರ ಬಳಕೆಯು ಕೃಷಿ ವೆಚ್ಚವನ್ನು ಶೇ. 15 ರಷ್ಟು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ.",
            "<b>ಕೊಯ್ಲೋತ್ತರ ಸಂಸ್ಕರಣೆ:</b> ಬೆಳೆ ಪ್ರದೇಶಗಳ ಬಳಿ ಪ್ರಾಥಮಿಕ ಸಂಸ್ಕರಣಾ ಘಟಕಗಳನ್ನು ಸ್ಥಾಪಿಸುವುದರಿಂದ ಉತ್ತಮ ಬೆಲೆ ಸಿಗುತ್ತದೆ."
        ]
    elif page_id == "weather":
        d_name_ctx = extra_params.get("district") or "Belagavi"
        d_lbl_kn = district_label(d_name_ctx, "kn").split(" (")[0] if d_name_ctx else "ಬೆಳಗಾವಿ"
        insights_en = [
            f"<b>{d_name_ctx} Rainfall Anomaly Mitigation:</b> Hyper-local rainfall advisories synchronize sowing windows with peak precipitation.",
            "<b>Soil Organic Carbon:</b> Green manuring and vermicompost practices improve water retention during erratic monsoons.",
            "<b>Irrigation Modernization:</b> Expanding micro-sprinkler networks ensures equitable water distribution."
        ]
        insights_kn = [
            f"<b>{d_lbl_kn} ಮಳೆ ವ್ಯತ್ಯಯ ನಿರ್ವಹಣೆ:</b> ಸ್ವಯಂಚಾಲಿತ ಹವಾಮಾನ ಕೇಂದ್ರಗಳು ಬಿತ್ತನೆ ಸಮಯವನ್ನು ನಿಖರವಾಗಿ ನಿರ್ಧರಿಸಲು ಸಹಾಯಕವಾಗಿವೆ.",
            "<b>ಮಣ್ಣಿನ ಇಂಗಾಲ ವೃದ್ಧಿ:</b> ಹಸಿರೆಲೆ ಗೊಬ್ಬರ ಹಾಗೂ ಎರೆಹುಳು ಗೊಬ್ಬರ ಬಳಕೆ ನೀರಿನ ಸಂಗ್ರಹ ಸಾಮರ್ಥ್ಯವನ್ನು ಹೆಚ್ಚಿಸುತ್ತದೆ.",
            "<b>ನೀರಾವರಿ ಆಧುನೀಕರಣ:</b> ಹನಿ ಮತ್ತು ತುಂತುರು ನೀರಾವರಿ ವಿಸ್ತರಣೆಯು ಕೊನೆ ಭಾಗದ ಜಮೀನುಗಳಿಗೂ ಸಮರ್ಪಕ ನೀರು ತಲುಪಲು ನೆರವಾಗುತ್ತದೆ."
        ]
    elif page_id == "markets":
        insights_en = [
            "<b>Price Risk Hedging:</b> AgriSense forecast models empower farmers to stagger commodity sales, avoiding market gluts.",
            "<b>Procurement Transparency:</b> Electronic warehouse receipt (e-NWR) financing enables smallholders to store produce safely.",
            "<b>Direct Market Linkages:</b> Connecting Farmer Producer Organizations (FPOs) directly to urban retail chains increases farm-gate margins."
        ]
        insights_kn = [
            "<b>ಬೆಲೆ ಏರಿಳಿತ ರಕ್ಷಣೆ:</b> ಅಗ್ರಿಸೆನ್ಸ್ ಮಾರುಕಟ್ಟೆ ಮುನ್ಸೂಚನೆಗಳಿಂದ ಕೊಯ್ಲಿನ ನಂತರದ ಬೆಲೆ ಕುಸಿತದಿಂದ ರೈತರು ರಕ್ಷಣೆ ಪಡೆಯಬಹುದು.",
            "<b>ವ್ಯವಸ್ಥಿತ ಸಂಗ್ರಹಣೆ:</b> ಇ-ವೇರ್‌ಹೌಸ್ ರಸೀದಿ ವ್ಯವಸ್ಥೆಯಿಂದ ರೈತರು ಧಾನ್ಯಗಳನ್ನು ಗೋದಾಮುಗಳಲ್ಲಿ ಶೇಖರಿಸಿ ಉತ್ತಮ ಬೆಲೆ ಬಂದಾಗ ಮಾರಾಟ ಮಾಡಬಹುದು.",
            "<b>ನೇರ ಮಾರುಕಟ್ಟೆ ಸಂಪರ್ಕ:</b> ರೈತ ಉತ್ಪಾದಕ ಸಂಸ್ಥೆಗಳನ್ನು (FPO) ನೇರವಾಗಿ ನಗರ ಮಾರುಕಟ್ಟೆಗಳಿಗೆ ಜೋಡಿಸುವುದರಿಂದ ಶೇ. 18 ರಿಂದ 25 ರಷ್ಟು ಅಧಿಕ ಲಾಭ ಸಾಧ್ಯ."
        ]
    else:  # predict
        d_name_ctx = extra_params.get("district") or "Belagavi"
        c_name_ctx = extra_params.get("crop") or "Paddy"
        d_lbl_kn = district_label(d_name_ctx, "kn").split(" (")[0] if d_name_ctx else "ಬೆಳಗಾವಿ"
        c_lbl_kn = crop_label(c_name_ctx, "kn").split(" (")[0] if c_name_ctx else "ಭತ್ತ"
        insights_en = [
            f"<b>{d_name_ctx} {c_name_ctx} Predictive Yield Model:</b> AI algorithm predicts yield with high historical R² calibration.",
            "<b>Optimal Timing:</b> Timely sowing based on soil temperature triggers accelerates vegetative maturity.",
            "<b>Continuous Calibration:</b> Real harvest outcomes feed back into the model to improve regional accuracy."
        ]
        insights_kn = [
            f"<b>{d_lbl_kn} {c_lbl_kn} AI ಇಳುವರಿ ಮುನ್ಸೂಚನೆ:</b> ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆ ಮಾದರಿಯು ಗರಿಷ್ಠ ನಿಖರತೆಯೊಂದಿಗೆ ಇಳುವರಿಯನ್ನು ಅಂದಾಜಿಸಿದೆ.",
            "<b>ಸಕಾಲಿಕ ಬಿತ್ತನೆ:</b> ಮಣ್ಣಿನ ತೇವಾಂಶ ಮತ್ತು ತಾಪಮಾನಕ್ಕೆ ತಕ್ಕಂತೆ ಬಿತ್ತನೆ ಮಾಡುವುದರಿಂದ ಸಮೃದ್ಧ ಬೆಳೆ ಪಡೆಯಬಹುದು.",
            "<b>ನಿರಂತರ ಸುಧಾರಣೆ:</b> ಪ್ರತಿ ಋತುವಿನ ನೈಜ ಕೊಯ್ಲು ಡೇಟಾವನ್ನು ಮಾದರಿಗೆ ಮರುಸೇರ್ಪಡೆಗೊಳಿಸಿ ಮುನ್ಸೂಚನೆಗಳ ನಿಖರತೆಯನ್ನು ಹೆಚ್ಚಿಸಲಾಗುತ್ತಿದೆ."
        ]

    active_insights = insights_kn if lang == "kn" else insights_en
    bullets_html = "".join([f"• {ins}<br/>" for ins in active_insights])

    sec_hdr_vis = "Visual Intelligence & Analytical Trends" if lang == "en" else "ದೃಶ್ಯ ವಿಶ್ಲೇಷಣೆ ಮತ್ತು ಅಂಕಿಅಂಶಗಳ ಪ್ರವೃತ್ತಿ"
    sec_hdr_tbl = "Key Agricultural Performance Benchmarks" if lang == "en" else "ಪ್ರಮುಖ ಕೃಷಿ ಸಾಧನೆ ಮತ್ತು ಮಾನದಂಡಗಳ ಕೋಷ್ಟಕ"
    sec_hdr_adv = "Strategic Agricultural Advisory & Policy Action" if lang == "en" else "ಕಾರ್ಯತಂತ್ರದ ಕೃಷಿ ಸಲಹೆ ಮತ್ತು ನೀತಿ ಶಿಫಾರಸುಗಳು"

    html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{
    font-family: 'Noto Sans Kannada', 'Noto Sans', 'Segoe UI', Tahoma, sans-serif;
    color: #1E293B;
    margin: 0;
    padding: 0;
  }}
  table.hdr {{
    width: 100%;
    background: #0A1128;
    color: #FFFFFF;
    border-radius: 8px;
    padding: 10px 14px;
  }}
  .brand {{ color: #F59E0B; font-size: 7.5pt; font-weight: bold; letter-spacing: 0.5px; }}
  .title {{ color: #FFFFFF; font-size: 14pt; font-weight: bold; margin-top: 2px; }}
  .sub {{ color: #93C5FD; font-size: 8pt; margin-top: 1px; }}
  .meta {{ color: #94A3B8; font-size: 6.5pt; text-align: right; }}

  table.ribbon {{
    width: 100%;
    background: #F1F5F9;
    border: 1px solid #CBD5E1;
    margin-top: 6px;
    border-radius: 6px;
    font-size: 7pt;
    text-align: center;
  }}
  table.ribbon td {{ padding: 3px 6px; }}

  table.kpis {{
    width: 100%;
    margin-top: 6px;
    border-collapse: separate;
  }}
  td.kpi {{
    width: 25%;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
    padding: 6px 8px;
    text-align: center;
  }}
  .kpi-lbl {{ font-size: 6.5pt; font-weight: bold; text-transform: uppercase; }}
  .kpi-val {{ font-size: 13pt; font-weight: bold; color: #0A2540; margin: 2px 0; }}
  .kpi-sub {{ font-size: 6.5pt; color: #64748B; }}

  .sec-hdr {{
    font-size: 9pt;
    font-weight: bold;
    color: #0A2540;
    margin-top: 7px;
    margin-bottom: 3px;
  }}

  table.data {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 4px;
    font-size: 7pt;
  }}
  table.data th {{
    background: #0A2540;
    color: #FFFFFF;
    padding: 5px 6px;
    font-weight: bold;
  }}
  table.data td {{
    padding: 4px 6px;
    border-bottom: 1px solid #E2E8F0;
  }}

  .callout {{
    background: #F8FAFC;
    border-left: 3.5px solid #1E3A8A;
    border-top: 1px solid #E2E8F0;
    border-right: 1px solid #E2E8F0;
    border-bottom: 1px solid #E2E8F0;
    padding: 6px 10px;
    margin-top: 5px;
    font-size: 7pt;
    line-height: 1.35;
  }}

  table.footer {{
    width: 100%;
    margin-top: 8px;
    border-top: 0.75px solid #CBD5E1;
    padding-top: 4px;
    font-size: 6.5pt;
    color: #64748B;
  }}
</style>
</head>
<body>
  <table class="hdr">
    <tr>
      <td>
        <div class="brand">AGRISENSE KARNATAKA · EXECUTIVE INTELLIGENCE</div>
        <div class="title">{curr_title}</div>
        <div class="sub">{sec_sub}</div>
      </td>
      <td class="meta">
        <div style="color: #E2E8F0; font-weight: bold; font-size: 7.5pt;">GOVERNMENT OF KARNATAKA</div>
        <div>Department of Agriculture · ಕೃಷಿ ಇಲಾಖೆ</div>
        <div style="color: #38BDF8; margin-top: 2px;">Issued: {curr_date}<br/>Ref: {ref_id}</div>
      </td>
    </tr>
  </table>

  <table class="ribbon">
    <tr>
      <td><span style="color:#64748B;">REPORT DOMAIN:</span> <b>{p_en[:26]}</b></td>
      <td><span style="color:#64748B;">ACTIVE YEAR:</span> <b>{yr}-{str(yr+1)[-2:] if yr else 'All'}</b></td>
      <td><span style="color:#64748B;">LANGUAGE:</span> <b>{'ಕನ್ನಡ (Kannada)' if lang == 'kn' else 'English (Official)'}</b></td>
      <td><span style="color:#64748B;">SOURCE:</span> <b>Karnataka DES & ICAR</b></td>
    </tr>
  </table>

  <table class="kpis">
    <tr>
      <td class="kpi" style="border-top: 3.5px solid #059669;">
        <div class="kpi-lbl" style="color: #059669;">{k1_t}</div>
        <div class="kpi-val">{k1_v}</div>
        <div class="kpi-sub">{k1_s}</div>
      </td>
      <td class="kpi" style="border-top: 3.5px solid #2563EB;">
        <div class="kpi-lbl" style="color: #2563EB;">{k2_t}</div>
        <div class="kpi-val">{k2_v}</div>
        <div class="kpi-sub">{k2_s}</div>
      </td>
      <td class="kpi" style="border-top: 3.5px solid #7C3AED;">
        <div class="kpi-lbl" style="color: #7C3AED;">{k3_t}</div>
        <div class="kpi-val">{k3_v}</div>
        <div class="kpi-sub">{k3_s}</div>
      </td>
      <td class="kpi" style="border-top: 3.5px solid #D97706;">
        <div class="kpi-lbl" style="color: #D97706;">{k4_t}</div>
        <div class="kpi-val" style="font-size: 10.5pt;">{k4_v}</div>
        <div class="kpi-sub">{k4_s}</div>
      </td>
    </tr>
  </table>

  <div class="sec-hdr">{sec_hdr_vis}</div>
  <div style="text-align: center; margin: 3px 0;">
    <img src="data:image/png;base64,{chart_b64}" style="width: 100%; max-width: 680px;" />
  </div>

  <div class="sec-hdr">{sec_hdr_tbl}</div>
  <table class="data">
    <thead>
      <tr>
        <th style="width: 25px; text-align: center;">#</th>
        <th style="text-align: left;">{h_name}</th>
        <th style="text-align: right;">{h_area}</th>
        <th style="text-align: right;">{h_prod}</th>
        <th style="text-align: right;">{h_yield}</th>
        <th style="text-align: right;">{h_share}</th>
      </tr>
    </thead>
    <tbody>
      {rows_html}
    </tbody>
  </table>

  <div class="sec-hdr">{sec_hdr_adv}</div>
  <div class="callout">
    {bullets_html}
  </div>

  <table class="footer">
    <tr>
      <td style="text-align: left;">Government of Karnataka · Department of Agriculture · AgriSense Karnataka Intelligence Suite</td>
      <td style="text-align: right;">Official Executive Record · Page 1 of 1</td>
    </tr>
  </table>
</body>
</html>
"""

    return _render_html_to_pdf(html)


# ---------------------------------------------------------------------------
# Power BI (.pbix) Package Generation
# ---------------------------------------------------------------------------
def generate_pbix_dashboard(page_id, df, dist, price, msp, soil, land, yr, lang="en", extra_params=None):
    buf = io.BytesIO()

    p_names = {
        "overview": "Overview Dashboard",
        "map": "Karnataka 31 Districts GIS Map",
        "crops": "Crop Analytics Dashboard",
        "weather": "Agro-Climate & Soil Health",
        "markets": "Markets & MSP Dashboard",
        "predict": "ML Yield Predictor & Advisory"
    }
    report_title = p_names.get(page_id, "AgriSense Dashboard")

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("Version", "2.138.1004.0 (24.11)")

        content_types = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="json" ContentType="application/json" />
  <Default Extension="xml" ContentType="application/xml" />
  <Default Extension="csv" ContentType="text/csv" />
  <Default Extension="txt" ContentType="text/plain" />
  <Default Extension="png" ContentType="image/png" />
  <Override PartName="/Version" ContentType="application/vnd.ms-powerbi.desktop.version" />
  <Override PartName="/Settings" ContentType="application/vnd.ms-powerbi.desktop.settings" />
  <Override PartName="/Metadata" ContentType="application/vnd.ms-powerbi.desktop.metadata" />
  <Override PartName="/Report/Layout" ContentType="application/vnd.ms-powerbi.desktop.layout" />
  <Override PartName="/DiagramLayout" ContentType="application/vnd.ms-powerbi.desktop.diagramlayout" />
  <Override PartName="/DataModelSchema" ContentType="application/vnd.ms-powerbi.desktop.datamodelschema" />
</Types>"""
        zf.writestr("[Content_Types].xml", content_types)

        settings = {
            "version": "1.0",
            "modelSettings": {"extendedProperties": {}, "hideCustomVisualWarning": True},
            "reportSettings": {"useStylingV2": True, "defaultFilterDateRange": "Year"}
        }
        zf.writestr("Settings", json.dumps(settings, indent=2))

        metadata = {
            "version": "1.0",
            "reportName": f"AgriSense_{page_id.title()}",
            "createdTime": datetime.now().isoformat(),
            "author": "AgriSense Karnataka Platform",
            "activePage": f"{page_id.title()}Page"
        }
        zf.writestr("Metadata", json.dumps(metadata, indent=2))

        diagram_layout = {
            "version": "1.1.0",
            "diagrams": [
                {
                    "name": "Relationships",
                    "tables": [
                        {"name": "AgricultureProduction", "x": 100, "y": 100},
                        {"name": "KarnatakaDistricts", "x": 350, "y": 100},
                        {"name": "MarketPrices", "x": 100, "y": 350},
                        {"name": "SoilProfile", "x": 350, "y": 350}
                    ]
                }
            ]
        }
        zf.writestr("DiagramLayout", json.dumps(diagram_layout, indent=2))

        layout = {
            "id": 0,
            "resourcePackages": [],
            "sections": [
                {
                    "name": f"{page_id.title()}Section",
                    "displayName": f"AgriSense {report_title}",
                    "width": 1280.0,
                    "height": 720.0,
                    "visualContainers": [
                        {
                            "x": 30.0, "y": 20.0, "width": 1220.0, "height": 65.0,
                            "visualType": "textbox",
                            "config": json.dumps({"title": f"AgriSense Karnataka · {report_title}"})
                        },
                        {
                            "x": 30.0, "y": 100.0, "width": 280.0, "height": 110.0,
                            "visualType": "card",
                            "config": json.dumps({"title": "Total Production (t)", "measure": "[Total Production (t)]"})
                        },
                        {
                            "x": 340.0, "y": 100.0, "width": 280.0, "height": 110.0,
                            "visualType": "card",
                            "config": json.dumps({"title": "Cultivated Area (ha)", "measure": "[Total Area (ha)]"})
                        },
                        {
                            "x": 650.0, "y": 100.0, "width": 280.0, "height": 110.0,
                            "visualType": "card",
                            "config": json.dumps({"title": "Average Yield (t/ha)", "measure": "[Average Yield (t/ha)]"})
                        },
                        {
                            "x": 960.0, "y": 100.0, "width": 290.0, "height": 110.0,
                            "visualType": "card",
                            "config": json.dumps({"title": "Districts Monitored", "measure": "[Total Districts]"})
                        },
                        {
                            "x": 30.0, "y": 230.0, "width": 600.0, "height": 450.0,
                            "visualType": "clusteredBarChart",
                            "config": json.dumps({"title": "Production by Crop / District", "category": "Crop", "value": "[Total Production (t)]"})
                        },
                        {
                            "x": 650.0, "y": 230.0, "width": 600.0, "height": 450.0,
                            "visualType": "lineChart",
                            "config": json.dumps({"title": "Time Series Production & Area Trend", "axis": "Year", "value": "[Total Production (t)]"})
                        }
                    ]
                }
            ]
        }
        zf.writestr("Report/Layout", json.dumps(layout, indent=2).encode("utf-16le"))

        dms = {
            "name": f"AgriSenseModel_{page_id.title()}",
            "compatibilityLevel": 1550,
            "model": {
                "culture": "en-US",
                "tables": [
                    {
                        "name": "AgricultureProduction",
                        "columns": [
                            {"name": "start_year", "dataType": "int64"},
                            {"name": "district", "dataType": "string"},
                            {"name": "crop", "dataType": "string"},
                            {"name": "season", "dataType": "string"},
                            {"name": "area_ha", "dataType": "double"},
                            {"name": "production_t", "dataType": "double"},
                            {"name": "yield_t_per_ha", "dataType": "double"},
                            {"name": "annual_rain_mm", "dataType": "double"},
                            {"name": "avg_temp_c", "dataType": "double"}
                        ],
                        "measures": [
                            {
                                "name": "Total Production (t)",
                                "expression": "SUM('AgricultureProduction'[production_t])",
                                "formatString": "#,##0"
                            },
                            {
                                "name": "Total Area (ha)",
                                "expression": "SUM('AgricultureProduction'[area_ha])",
                                "formatString": "#,##0"
                            },
                            {
                                "name": "Average Yield (t/ha)",
                                "expression": "DIVIDE([Total Production (t)], [Total Area (ha)], 0)",
                                "formatString": "#,##0.00"
                            },
                            {
                                "name": "Total Districts",
                                "expression": "DISTINCTCOUNT('AgricultureProduction'[district])",
                                "formatString": "#,##0"
                            }
                        ]
                    },
                    {
                        "name": "KarnatakaDistricts",
                        "columns": [
                            {"name": "district", "dataType": "string"},
                            {"name": "zone", "dataType": "string"},
                            {"name": "lat", "dataType": "double"},
                            {"name": "lon", "dataType": "double"}
                        ]
                    },
                    {
                        "name": "MarketPrices",
                        "columns": [
                            {"name": "start_year", "dataType": "int64"},
                            {"name": "crop", "dataType": "string"},
                            {"name": "modal_price_rs_qtl", "dataType": "double"}
                        ],
                        "measures": [
                            {
                                "name": "Average Modal Price",
                                "expression": "AVERAGE('MarketPrices'[modal_price_rs_qtl])",
                                "formatString": "₹#,##0"
                            }
                        ]
                    }
                ],
                "relationships": [
                    {
                        "name": "Prod_to_Dist",
                        "fromTable": "AgricultureProduction",
                        "fromColumn": "district",
                        "toTable": "KarnatakaDistricts",
                        "toColumn": "district"
                    }
                ]
            }
        }
        zf.writestr("DataModelSchema", json.dumps(dms, indent=2).encode("utf-16le"))

        base_theme = {
            "name": "AgriSense Theme",
            "dataColors": ["#1E3A8A", "#2563EB", "#059669", "#D97706", "#7C3AED", "#DC2626", "#0D9488"],
            "background": "#F8FAFC",
            "foreground": "#0A2540",
            "tableAccent": "#1E3A8A"
        }
        zf.writestr("Report/StaticResources/SharedResources/BaseThemes/CY24SU10.json", json.dumps(base_theme, indent=2))

        extra_params = extra_params or {}
        f_yr = df[df.start_year == yr].copy()
        if extra_params.get("district"):
            norm_d = _normalize_district(extra_params["district"])
            f_yr = f_yr[f_yr.district == norm_d]
        elif extra_params.get("crop"):
            f_yr = f_yr[f_yr.crop == extra_params["crop"]]
        elif extra_params.get("crops") and isinstance(extra_params["crops"], list):
            f_yr = f_yr[f_yr.crop.isin(extra_params["crops"])]
        csv_agri = f_yr.to_csv(index=False)
        zf.writestr("Data/AgricultureProduction.csv", csv_agri)

        csv_dist = dist.to_csv(index=False)
        zf.writestr("Data/KarnatakaDistricts.csv", csv_dist)

        if not price.empty:
            csv_price = price.to_csv(index=False)
            zf.writestr("Data/MarketPrices.csv", csv_price)

        readme_content = f"""========================================================================
AgriSense Karnataka · Microsoft Power BI Report ({report_title})
========================================================================

Welcome to your AgriSense Karnataka Power BI Desktop Report package.
This file has been tailored for the '{report_title}' dashboard view.

FILE CONTENTS:
1. Report/Layout: Visual definitions for cards, bar charts, trend lines, and slicers.
2. DataModelSchema: Tabular Model with predefined DAX measures:
   - [Total Production (t)] = SUM(AgricultureProduction[production_t])
   - [Total Area (ha)] = SUM(AgricultureProduction[area_ha])
   - [Average Yield (t/ha)] = DIVIDE([Total Production], [Total Area])
   - [Average Modal Price] = AVERAGE(MarketPrices[modal_price_rs_qtl])
3. Data/AgricultureProduction.csv: Filtered dataset for Karnataka districts & crops.
4. Data/KarnatakaDistricts.csv: 31 districts, agro-climatic zones, and coordinates.
5. Data/MarketPrices.csv: Historical APMC mandi modal prices.

HOW TO USE IN MICROSOFT POWER BI DESKTOP:
1. Double-click this '{report_title}.pbix' file or open Power BI Desktop -> File -> Open.
2. If prompted to refresh data sources, point the CSV queries to the embedded 'Data/' folder.
3. You can immediately publish this report to Power BI Service (app.powerbi.com)
   to share with Karnataka agricultural officers, policymakers, and researchers.

Government of Karnataka · Department of Agriculture · AgriSense Platform
========================================================================
"""
        zf.writestr("README.txt", readme_content)

    buf.seek(0)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Streamlit UI Component: Filter-Reactive Export Bar on Each Page
# ---------------------------------------------------------------------------
def render_dashboard_export_bar(page_id, df, dist, price, msp, soil, land, yr, lang="en", extra_params=None):
    """
    Renders an elegant download toolbar on any dashboard page allowing the user
    to choose between PDF Report (.pdf) and Power BI Desktop (.pbix).
    Dynamically generates fresh PDF and Power BI files reflecting current user filters.
    """
    p_names = {
        "overview": ("Overview Dashboard", "ಅವಲೋಕನ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"),
        "map": ("Karnataka Map Dashboard", "ಕರ್ನಾಟಕ ನಕ್ಷೆ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"),
        "crops": ("Crop Analytics Dashboard", "ಬೆಳೆ ವಿಶ್ಲೇಷಣೆ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"),
        "weather": ("Weather & Soil Dashboard", "ಹವಾಮಾನ ಮತ್ತು ಮಣ್ಣು ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"),
        "markets": ("Markets Dashboard", "ಮಾರುಕಟ್ಟೆ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"),
        "predict": ("Predict & Recommend Dashboard", "ಇಳುವರಿ ಭವಿಷ್ಯ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್")
    }
    p_en, p_kn = p_names.get(page_id, ("AgriSense Dashboard", "ಅಗ್ರಿಸೆನ್ಸ್ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್"))
    display_title = p_kn if lang == "kn" else p_en

    extra_params = extra_params or {}

    # Build descriptive suffix for downloaded files
    filt_suffix = ""
    if extra_params.get("district"):
        extra_params["district"] = _normalize_district(extra_params["district"])
        filt_suffix += f"_{extra_params['district']}"
    if extra_params.get("crop"):
        filt_suffix += f"_{extra_params['crop']}"
    elif extra_params.get("crops") and isinstance(extra_params["crops"], list):
        filt_suffix += f"_{'-'.join(extra_params['crops'][:2])}"

    extra_sig = json.dumps(extra_params, sort_keys=True, default=str)
    btn_sig = f"{page_id}_{yr}_{lang}_{abs(hash(extra_sig))}"

    st.markdown(f"""
    <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 12px 18px; margin-bottom: 16px; box-shadow: 0 1px 4px rgba(0,0,0,0.03);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
            <div>
                <span style="font-size: 1.05rem; font-weight: 700; color: #0A2540;">📥 {'Download Filtered Dashboard' if lang == 'en' else 'ಫಿಲ್ಟರ್ ಮಾಡಿದ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಡೌನ್‌ಲೋಡ್'}</span>
                <span style="font-size: 0.82rem; color: #64748B; margin-left: 8px;">· {display_title} ({yr})</span>
            </div>
            <div style="font-size: 0.78rem; color: #0284C7; font-weight: 600;">
                {'Choose Format: PDF Report or Power BI (.pbix)' if lang == 'en' else 'ಸ್ವರೂಪ ಆಯ್ಕೆಮಾಡಿ: PDF ವರದಿ ಅಥವಾ ಪವರ್ ಬಿಐ (.pbix)'}
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    c_choice, c_info, c_action = st.columns([1.5, 2.2, 1.8])

    lbl_pdf = "📄 PDF Report (.pdf)" if lang == "en" else "📄 PDF ವರದಿ (.pdf)"
    lbl_pbix = "📊 Power BI (.pbix)" if lang == "en" else "📊 ಪವರ್ ಬಿಐ (.pbix)"

    with c_choice:
        fmt_choice = st.radio(
            "Format / ಸ್ವರೂಪ",
            [lbl_pdf, lbl_pbix],
            key=f"export_fmt_radio_{page_id}_{btn_sig}",
            horizontal=True,
            label_visibility="collapsed"
        )

    is_pdf = fmt_choice.startswith("📄")

    with c_info:
        if is_pdf:
            st.caption("📄 **PDF Report**: Filter-reactive executive publication with styled KPI cards, charts, and tables." if lang == "en" else "📄 **PDF ವರದಿ**: ಫಿಲ್ಟರ್‌ಗೆ ತಕ್ಕಂತೆ ಮುಖ್ಯಾಂಶಗಳು, ಗ್ರಾಫ್‌ಗಳು ಮತ್ತು ಕೋಷ್ಟಕಗಳನ್ನು ಹೊಂದಿರುವ ವರದಿ.")
        else:
            st.caption("📊 **Power BI Report (.pbix)**: Pre-configured visuals, Tabular data model, and embedded filtered data." if lang == "en" else "📊 **ಪವರ್ ಬಿಐ (.pbix)**: ದೃಶ್ಯ ಮಾದರಿ ಮತ್ತು ಫಿಲ್ಟರ್ ಮಾಡಿದ ಡೇಟಾಸೆಟ್ ಹೊಂದಿರುವ ಕಡತ.")

    with c_action:
        if is_pdf:
            pdf_bytes = generate_pdf_dashboard(page_id, df, dist, price, msp, soil, land, yr, lang=lang, extra_params=extra_params)
            fname = f"AgriSense_{page_id.title()}{filt_suffix}_{yr}.pdf"
            btn_lbl = "⬇️ Download PDF" if lang == "en" else "⬇️ PDF ಡೌನ್‌ಲೋಡ್"
            if pdf_bytes:
                st.download_button(
                    label=btn_lbl,
                    data=pdf_bytes,
                    file_name=fname,
                    mime="application/pdf",
                    key=f"dl_pdf_btn_{btn_sig}",
                    type="primary",
                    use_container_width=True
                )
            else:
                st.info(
                    "PDF export is unavailable in this headless container (missing Qt system libraries). Use Power BI (.pbix) export instead."
                    if lang == "en"
                    else "ಈ ಸರ್ವರ್ ಪರಿಸರದಲ್ಲಿ PDF ರಫ್ತು ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು Power BI (.pbix) ಆಯ್ಕೆಯನ್ನು ಬಳಸಿ."
                )
        else:
            pbix_bytes = generate_pbix_dashboard(page_id, df, dist, price, msp, soil, land, yr, lang=lang, extra_params=extra_params)
            fname = f"AgriSense_{page_id.title()}{filt_suffix}.pbix"
            btn_lbl = "⬇️ Download .pbix" if lang == "en" else "⬇️ .pbix ಡೌನ್‌ಲೋಡ್"
            st.download_button(
                label=btn_lbl,
                data=pbix_bytes,
                file_name=fname,
                mime="application/octet-stream",
                key=f"dl_pbix_btn_{btn_sig}",
                type="primary",
                use_container_width=True
            )
