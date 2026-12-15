"""
FoodTrust — Zomato Refund Risk & Operations Analytics
Professional enterprise-grade BI dashboard for refund fraud detection and operations.

Five analytical pages:
1. Executive Overview    — Primary KPIs, trends, review queue snapshot
2. Refund Analysis       — Concentration, amounts, volume-band context
3. Customer Risk Review  — Explain a flag, baselines, review list, AI investigation
4. Review Operations     — Review prioritization, capacity planning, analyst workflow
5. Data & Methodology    — Provenance, validation, KPI definitions, limitations

Run: streamlit run dashboard/app.py

Architecture:
- ui/tokens.py          — Design tokens (colors, typography, spacing, shadows)
- ui/config.py          — Streamlit config, Plotly theme, formatters
- ui/components/        — Reusable components (KPICard, ChartCard, DataTable, etc.)
- ui/css/               — CSS variables, component styles, Streamlit overrides
- pages/                — One module per page (executive, refunds, risk_review, operations, methodology)
- config.py             — Centralized configuration
"""

import os
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import hashlib
import json
from sklearn.preprocessing import MinMaxScaler

# ─── Project Paths ───
_REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = str(_REPO_ROOT / "data" / "processed" / "zomato_with_refunds.csv")
TRUTH_PATH = str(_REPO_ROOT / "data" / "processed" / "ground_truth_customer_risk.csv")
METRICS_PATH = str(_REPO_ROOT / "data" / "metrics.json")

# ─── Core Imports ───
try:
    from kpi_engine import (
        BAND_LABELS,
        apply_global_filters,
        band_refund_rates,
        band_baselines,
        compute_kpis,
        customer_base,
        load_metric_definitions,
        volume_band,
    )
except ImportError:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from dashboard.kpi_engine import (
        BAND_LABELS,
        apply_global_filters,
        band_refund_rates,
        band_baselines,
        compute_kpis,
        customer_base,
        load_metric_definitions,
        volume_band,
    )

try:
    from decision_history import render_history
except ImportError:
    from dashboard.decision_history import render_history

try:
    from decision_copilot import ask
except ImportError:
    from dashboard.decision_copilot import ask

# Add dashboard directory to path for ui module imports
import sys
import os
_dash_dir = os.path.dirname(os.path.abspath(__file__))
for d in (_dash_dir, os.path.dirname(_dash_dir)):
    if d not in sys.path:
        sys.path.insert(0, d)

from ui.components.data_table import DataTable, ColumnConfig

# ─── Risk Configuration ───
RISK_WEIGHTS = {
    "Refund_Rate": 0.40,
    "Reason_Repetition_Rate": 0.30,
    "Refunds_Per_Day": 0.20,
    "Avg_Reason_Length": 0.10,
}

MIN_ORDERS_THRESHOLD = 5
MIN_REFUND_RATE_PCT = 30

# ─── Design System (Light Enterprise Theme) ───
# Colors
C_PRIMARY = "#1E40AF"       # Primary blue
C_PRIMARY_HOVER = "#1E3A8A"
C_ACCENT = "#D97706"        # Amber accent
C_ACCENT_SOFT = "#FEF3C7"
C_WARNING = "#D97706"       # Amber warning
C_WARNING_SOFT = "#FEF3C7"
C_SUCCESS = "#059669"       # Emerald success
C_SUCCESS_SOFT = "#D1FAE5"
C_INFO = "#0891B2"          # Cyan info
C_INFO_SOFT = "#CFFAFE"

C_BG = "#F8FAFC"
C_SURFACE = "#FFFFFF"
C_SURFACE_HOVER = "#F1F5F9"
C_BORDER = "#DBEAFE"
C_BORDER_STRONG = "#BFDBFE"
C_TEXT_PRIMARY = "#1E3A8A"
C_TEXT_SECONDARY = "#334155"
C_TEXT_MUTED = "#64748B"
C_TEXT_INVERSE = "#FFFFFF"

TIER_COLORS = {
    "High": {"text": "#DC2626", "bg": "#FEF2F2", "border": "#FECACA"},
    "Medium": {"text": "#D97706", "bg": "#FEF3C7", "border": "#FDE68A"},
    "Low": {"text": "#059669", "bg": "#D1FAE5", "border": "#BBF7D0"},
}

# Plotly Layout (Light Theme)
PLOTLY_LAYOUT = dict(
    template="plotly_white",
    height=360,
    margin=dict(l=56, r=32, t=62, b=52),
    title_font=dict(size=15, color="#1E3A8A", family="'Fira Code', 'Fira Sans', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif"),
    font=dict(family="'Fira Code', 'Fira Sans', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif", size=12, color="#334155"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hoverlabel=dict(
        bgcolor="#FFFFFF",
        font_size=12,
        font_color="#1E3A8A",
        bordercolor="#DBEAFE",
        font_family="'Fira Code', 'Fira Sans', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif"
    ),
    hovermode="closest",
    xaxis=dict(
        gridcolor="#DBEAFE",
        zerolinecolor="#DBEAFE",
        showgrid=True,
        title_font=dict(color="#334155"),
        tickfont=dict(color="#334155", size=11),
        automargin=True
    ),
    yaxis=dict(
        gridcolor="#DBEAFE",
        zerolinecolor="#DBEAFE",
        showgrid=True,
        title_font=dict(color="#334155"),
        tickfont=dict(color="#334155", size=11),
        automargin=True
    ),
    legend=dict(
        bgcolor="rgba(255,255,255,0.95)",
        bordercolor="#DBEAFE",
        borderwidth=1,
        font=dict(color="#334155", size=11),
    ),
    colorway=[
        "#1E40AF",      # primary
        "#D97706",      # accent (amber)
        "#D97706",      # warning (amber)
        "#059669",      # success (emerald)
        "#0891B2",      # info (cyan)
        "#7C3AED",      # violet
        "#EC4899",      # pink
        "#F59E0B",      # amber
    ],
)

# ─── Dark Plotly Layout ───
DARK_PLOTLY_LAYOUT = dict(
    template="plotly_dark",
    height=360,
    margin=dict(l=56, r=32, t=62, b=52),
    title_font=dict(size=15, color="#E6EDF3", family="'Fira Code', 'Fira Sans', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif"),
    font=dict(family="'Fira Code', 'Fira Sans', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif", size=12, color="#9CA3AF"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hoverlabel=dict(
        bgcolor="#161B22",
        font_size=12,
        font_color="#E6EDF3",
        bordercolor="#30363D",
        font_family="'Fira Code', 'Fira Sans', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif"
    ),
    hovermode="closest",
    xaxis=dict(
        gridcolor="#30363D",
        zerolinecolor="#30363D",
        showgrid=True,
        title_font=dict(color="#9CA3AF"),
        tickfont=dict(color="#9CA3AF", size=11),
        automargin=True
    ),
    yaxis=dict(
        gridcolor="#30363D",
        zerolinecolor="#30363D",
        showgrid=True,
        title_font=dict(color="#9CA3AF"),
        tickfont=dict(color="#9CA3AF", size=11),
        automargin=True
    ),
    legend=dict(
        bgcolor="rgba(22,27,34,0.95)",
        bordercolor="#30363D",
        borderwidth=1,
        font=dict(color="#E6EDF3", size=11),
    ),
    colorway=[
        "#58A6FF",      # primary (blue)
        "#D29922",      # accent (amber)
        "#D29922",      # warning (amber)
        "#3FB950",      # success (green)
        "#79C0FF",      # info (cyan)
        "#A78BFA",      # violet
        "#F85149",      # pink/red
        "#F59E0B",      # amber
    ],
)

def _plotly_layout(theme: str = "light") -> dict:
    """Return the Plotly layout for the current theme."""
    return DARK_PLOTLY_LAYOUT if theme == "dark" else PLOTLY_LAYOUT

TIER_COLORS = {
    "High": {"text": "#DC2626", "bg": "#FEF2F2", "border": "#FECACA"},
    "Medium": {"text": "#D97706", "bg": "#FEF3C7", "border": "#FDE68A"},
    "Low": {"text": "#059669", "bg": "#D1FAE5", "border": "#BBF7D0"},
}

# ─── Formatters ───
def _inr(value: float, decimals: int = 0) -> str:
    """Format currency with Indian digit grouping (₹9,74,344)."""
    negative = value < 0
    text = f"{abs(value):.{decimals}f}"
    whole, _, frac = text.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    sign = "-" if negative else ""
    return f"{sign}₹{whole}" + (f".{frac}" if frac else "")


def inject_css() -> None:
    """Inject FoodTrust design system CSS into Streamlit."""
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500;600;700&family=Fira+Sans:wght@300;400;500;600;700&display=swap');

:root {
  /* ─── Color System ─── */
  --color-bg: #F8FAFC;
  --color-surface: #FFFFFF;
  --color-surface-hover: #F1F5F9;
  --color-border: #DBEAFE;
  --color-border-strong: #BFDBFE;

  --color-text-primary: #1E3A8A;
  --color-text-secondary: #334155;
  --color-text-muted: #64748B;
  --color-text-inverse: #FFFFFF;

  /* Semantic Accents */
  --color-primary: #1E40AF;
  --color-primary-hover: #1E3A8A;
  --color-accent: #D97706;
  --color-accent-soft: #FEF3C7;
  --color-warning: #D97706;
  --color-warning-soft: #FEF3C7;
  --color-success: #059669;
  --color-success-soft: #D1FAE5;
  --color-info: #0891B2;

  /* Tier Colors */
  --tier-high-text: #DC2626;
  --tier-high-bg: #FEF2F2;
  --tier-high-border: #FECACA;
  --tier-medium-text: #D97706;
  --tier-medium-bg: #FEF3C7;
  --tier-medium-border: #FDE68A;
  --tier-low-text: #059669;
  --tier-low-bg: #D1FAE5;
  --tier-low-border: #BBF7D0;

  /* ─── Typography ─── */
  --font-stack: 'Fira Code', 'Fira Sans', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif;

  --text-display-size: clamp(28px, 4vw, 42px);
  --text-display-weight: 800;
  --text-display-line-height: 1.15;

  --text-h1-size: 24px;
  --text-h1-weight: 800;
  --text-h1-line-height: 1.2;

  --text-h2-size: 20px;
  --text-h2-weight: 700;
  --text-h2-line-height: 1.25;

  --text-h3-size: 16px;
  --text-h3-weight: 600;
  --text-h3-line-height: 1.35;

  --text-body-lg-size: 16px;
  --text-body-lg-weight: 400;
  --text-body-lg-line-height: 1.5;

  --text-body-size: 14px;
  --text-body-weight: 400;
  --text-body-line-height: 1.5;

  --text-body-sm-size: 13px;
  --text-body-sm-weight: 400;
  --text-body-sm-line-height: 1.5;

  --text-caption-size: 12px;
  --text-caption-weight: 400;
  --text-caption-line-height: 1.4;

  --text-label-size: 11px;
  --text-label-weight: 600;
  --text-label-line-height: 1.4;

  --text-micro-size: 10px;
  --text-micro-weight: 700;
  --text-micro-line-height: 1.3;

  /* ─── Spacing ─── */
  --space-xs: 4px;
  --space-sm: 8px;
  --space-md: 16px;
  --space-lg: 24px;
  --space-xl: 32px;
  --space-2xl: 48px;
  --space-3xl: 64px;

  /* ─── Border Radius ─── */
  --radius-none: 0;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --radius-xl: 24px;
  --radius-full: 9999px;

  /* ─── Shadows ─── */
  --shadow-none: none;
  --shadow-sm: 0 1px 2px rgba(0,0,0,0.05);
  --shadow-md: 0 4px 12px rgba(0,0,0,0.08);
  --shadow-lg: 0 8px 24px rgba(0,0,0,0.12);
  --shadow-xl: 0 20px 48px rgba(0,0,0,0.15);
  --shadow-focus: 0 0 0 3px rgba(30, 64, 175, 0.3);

  /* ─── Motion ─── */
  --motion-fast: 150ms ease-out;
  --motion-base: 250ms ease-out;
  --motion-slow: 350ms ease-out;
  --motion-easing: cubic-bezier(0.4, 0, 0.2, 1);

  /* ─── Component Defaults ─── */
  --kpi-card-min-width: 180px;
  --chart-height: 360px;
  --chart-height-mobile: 280px;
  --table-max-height: 500px;
  --sidebar-width: 280px;
  --header-height: 72px;

  /* ─── Chart Colors ─── */
  --chart-primary: #1E40AF;
  --chart-accent: #D97706;
  --chart-warning: #D97706;
  --chart-success: #059669;
  --chart-info: #0891B2;
}

/* ─── Reduced Motion ─── */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}

/* ─── Focus Visible ─── */
:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

/* ─── Skip Link ─── */
.skip-link {
  position: absolute;
  top: -100%;
  left: 50%;
  transform: translateX(-50%);
  background: var(--color-primary);
  color: var(--color-text-inverse);
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-md);
  z-index: 1000;
  text-decoration: none;
  font-weight: 600;
  font-size: var(--text-body-sm-size);
}
.skip-link:focus {
  top: var(--space-md);
}

/* ─── Reset & Base ─── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html { font-size: 16px; -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }

body {
  margin: 0;
  font-family: var(--font-stack);
  font-size: var(--text-body-size);
  font-weight: var(--text-body-weight);
  line-height: var(--text-body-line-height);
  color: var(--color-text-primary);
  background: var(--color-bg);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ─── Typography ─── */
h1, h2, h3, h4, h5, h6 { margin: 0 0 var(--space-md); font-weight: inherit; line-height: inherit; color: var(--color-text-primary); }
h1 { font-size: var(--text-h1-size); font-weight: var(--text-h1-weight); line-height: var(--text-h1-line-height); }
h2 { font-size: var(--text-h2-size); font-weight: var(--text-h2-weight); line-height: var(--text-h2-line-height); }
h3 { font-size: var(--text-h3-size); font-weight: var(--text-h3-weight); line-height: var(--text-h3-line-height); }
p { margin: 0 0 var(--space-md); }
a { color: var(--color-primary); text-decoration: none; transition: color var(--motion-fast); }
a:hover { color: var(--color-primary-hover); }

/* ─── Layout Helpers ─── */
.container { width: 100%; max-width: 1400px; margin: 0 auto; padding: 0 var(--space-xl); }
.section { margin-bottom: var(--space-xl); }

/* ─── Skip Link ─── */
.skip-link {
  position: absolute; top: -100%; left: 50%; transform: translateX(-50%);
  background: var(--color-primary); color: var(--color-text-inverse);
  padding: var(--space-sm) var(--space-md); border-radius: var(--radius-md);
  z-index: 1000; text-decoration: none; font-weight: 600; font-size: var(--text-body-sm-size);
}
.skip-link:focus { top: var(--space-md); }

/* ─── Buttons ─── */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md); font-size: var(--text-body-sm-size);
  font-weight: 600; line-height: 1.4; border-radius: var(--radius-md);
  border: 1px solid transparent; cursor: pointer;
  transition: all var(--motion-fast); text-decoration: none; white-space: nowrap;
}
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-primary { background: var(--color-primary); color: var(--color-text-inverse); border-color: var(--color-primary); }
.btn-primary:hover:not(:disabled) { background: var(--color-primary-hover); border-color: var(--color-primary-hover); }
.btn-secondary { background: var(--color-surface); color: var(--color-text-primary); border-color: var(--color-border); }
.btn-secondary:hover:not(:disabled) { background: var(--color-surface-hover); border-color: var(--color-border-strong); }
.btn-ghost { background: transparent; color: var(--color-text-secondary); border-color: transparent; }
.btn-ghost:hover:not(:disabled) { background: var(--color-surface-hover); color: var(--color-text-primary); }
.btn-sm { padding: var(--space-xs) var(--space-md); font-size: var(--text-caption-size); }
.btn-lg { padding: var(--space-lg) var(--space-xl); font-size: var(--text-body-size); }

/* ─── KPI Card ─── */
.kpi-card {
  background: var(--color-surface); border: 1px solid var(--color-border);
  border-radius: var(--radius-lg); padding: var(--space-lg) var(--space-xl);
  min-width: var(--kpi-card-min-width); position: relative; overflow: hidden;
  transition: transform var(--motion-base), box-shadow var(--motion-base), border-color var(--motion-fast);
  box-shadow: var(--shadow-sm); display: flex; flex-direction: column;
}
.kpi-card::before { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 3px; background: linear-gradient(90deg, var(--color-primary), var(--color-info)); opacity: 0.7; }
.kpi-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); border-color: var(--color-border-strong); }
.kpi-card.compact { padding: var(--space-md) var(--space-lg); min-width: 140px; }
.kpi-header { display: flex; align-items: center; gap: var(--space-sm); margin-bottom: var(--space-sm); }
.kpi-icon { width: 28px; height: 28px; border-radius: var(--radius-sm); display: flex; align-items: center; justify-content: center; font-size: 13px; flex-shrink: 0; background: rgba(30, 64, 175, 0.12); color: var(--color-primary); }
.kpi-label { font-size: var(--text-micro-size); font-weight: var(--text-micro-weight); letter-spacing: 0.08em; text-transform: uppercase; color: var(--color-text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
.kpi-value { font-size: var(--text-display-size); font-weight: 800; line-height: 1.1; color: var(--color-text-primary); letter-spacing: -0.02em; white-space: nowrap; font-variant-numeric: tabular-nums; }
.kpi-card.compact .kpi-value { font-size: 22px; }
.kpi-sub { font-size: var(--text-caption-size); color: var(--color-text-muted); margin-top: var(--space-xs); font-variant-numeric: tabular-nums; line-height: 1.4; }
.kpi-note { font-size: var(--text-caption-size); color: var(--color-text-muted); margin-top: var(--space-xs); line-height: 1.4; }
.kpi-trend { display: inline-flex; align-items: center; gap: 2px; font-size: var(--text-caption-size); font-weight: 600; margin-top: var(--space-xs); padding: 2px 6px; border-radius: var(--radius-full); }
.kpi-trend.up { color: var(--color-success); background: var(--color-success-soft); }
.kpi-trend.down { color: var(--color-accent); background: var(--color-accent-soft); }

/* ─── Chart Card ─── */
.chart-card { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); padding: var(--space-lg) var(--space-xl); box-shadow: var(--shadow-sm); transition: box-shadow var(--motion-base); }
.chart-card:hover { box-shadow: var(--shadow-md); }
.chart-header { display: flex; align-items: flex-start; justify-content: space-between; gap: var(--space-md); margin-bottom: var(--space-lg); flex-wrap: wrap; }
.chart-title { font-size: var(--text-h3-size); font-weight: 600; color: var(--color-text-primary); margin: 0; flex: 1; min-width: 0; }
.chart-actions { display: flex; gap: var(--space-sm); flex-shrink: 0; }
.chart-action-btn { width: 32px; height: 32px; border-radius: var(--radius-sm); border: 1px solid var(--color-border); background: var(--color-surface); color: var(--color-text-secondary); display: flex; align-items: center; justify-content: center; cursor: pointer; transition: all var(--motion-fast); font-size: 12px; }
.chart-action-btn:hover { background: var(--color-surface-hover); border-color: var(--color-border-strong); color: var(--color-text-primary); }
.chart-description { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
.chart-insight { font-size: var(--text-caption-size); color: var(--color-text-muted); margin-top: var(--space-lg); padding-top: var(--space-lg); border-top: 1px solid var(--color-border); line-height: 1.5; }
.chart-plot { width: 100%; height: var(--chart-height); border-radius: var(--radius-sm); overflow: hidden; }

/* ─── Data Table ─── */
.table-wrapper { overflow: auto; max-height: var(--table-max-height); border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); }
.data-table { border-collapse: collapse; width: 100%; font-size: var(--text-body-sm-size); text-align: left; }
.data-table th { background: var(--color-surface-hover); position: sticky; top: 0; font-weight: 600; padding: var(--space-sm) var(--space-md); border-bottom: 1px solid var(--color-border); color: var(--color-text-secondary); font-size: var(--text-micro-size); text-transform: uppercase; letter-spacing: 0.04em; white-space: nowrap; z-index: 1; }
.data-table td { padding: var(--space-sm) var(--space-md); border-bottom: 1px solid var(--color-border); white-space: nowrap; color: var(--color-text-primary); }
.data-table tbody tr:hover { background: rgba(30, 64, 175, 0.04); }
.data-table tbody tr:last-child td { border-bottom: none; }
.data-table td.numeric { text-align: right; font-variant-numeric: tabular-nums; }
.data-table td.center { text-align: center; }

/* ─── Tier Badge ─── */
.tier-badge { display: inline-flex; align-items: center; gap: var(--space-xs); font-size: var(--text-micro-size); font-weight: 800; letter-spacing: 0.07em; text-transform: uppercase; border-radius: var(--radius-full); padding: 2px 9px; flex-shrink: 0; border: 1px solid; }
.tier-badge.high { color: var(--tier-high-text); background: var(--tier-high-bg); border-color: var(--tier-high-border); }
.tier-badge.medium { color: var(--tier-medium-text); background: var(--tier-medium-bg); border-color: var(--tier-medium-border); }
.tier-badge.low { color: var(--tier-low-text); background: var(--tier-low-bg); border-color: var(--tier-low-border); }
.tier-badge.sm { font-size: 9px; padding: 1px 6px; }

/* ─── Filter Chip ─── */
.filter-chip { display: inline-flex; align-items: center; gap: var(--space-xs); font-size: var(--text-micro-size); font-weight: 600; letter-spacing: 0.03em; color: var(--color-primary); background: rgba(30, 64, 175, 0.1); border: 1px solid rgba(30, 64, 175, 0.3); border-radius: var(--radius-full); padding: 3px 10px; flex-shrink: 0; }
.filter-chip .remove { margin-left: var(--space-xs); cursor: pointer; color: var(--color-text-muted); padding: 0 var(--space-xs); border-radius: var(--radius-full); transition: color var(--motion-fast), background var(--motion-fast); }
.filter-chip .remove:hover { color: var(--color-accent); background: var(--color-accent-soft); }

/* ─── Active Scope Chips ─── */
.active-chips { display: flex; flex-wrap: wrap; gap: var(--space-sm); margin: var(--space-md) 0; }
.no-filters { font-size: var(--text-caption-size); color: var(--color-text-muted); }

/* ─── Nav Bar ─── */
.nav-bar { display: flex; gap: var(--space-sm); margin-bottom: var(--space-lg); border-bottom: 1px solid var(--color-border); padding-bottom: var(--space-md); overflow-x: auto; scrollbar-width: thin; scrollbar-color: var(--color-border) transparent; }
.nav-btn { display: inline-flex; align-items: center; justify-content: center; gap: var(--space-sm); padding: var(--space-sm) var(--space-md); font-size: var(--text-label-size); font-weight: 700; letter-spacing: 0.03em; text-transform: uppercase; border-radius: var(--radius-md); border: 1px solid transparent; cursor: pointer; transition: all var(--motion-fast); white-space: nowrap; flex-shrink: 0; }
.nav-btn:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.nav-btn.active { background: var(--color-primary); color: var(--color-text-inverse); border-color: var(--color-primary); box-shadow: var(--shadow-sm); }
.nav-btn:not(.active) { background: var(--color-surface); color: var(--color-text-secondary); border-color: var(--color-border); }
.nav-btn:not(.active):hover { background: var(--color-surface-hover); border-color: var(--color-border-strong); color: var(--color-text-primary); }
.nav-btn .badge { font-size: 9px; font-weight: 800; padding: 1px 5px; border-radius: var(--radius-full); background: var(--color-primary); color: white; }

/* ─── Hamburger Menu (Mobile) ─── */
.nav-hamburger { display: none; width: 44px; height: 44px; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); cursor: pointer; align-items: center; justify-content: center; flex-shrink: 0; }
.nav-hamburger svg { width: 20px; height: 20px; stroke: var(--color-text-primary); }

.nav-drawer { position: fixed; top: 0; right: 0; bottom: 0; width: 280px; max-width: 85vw; background: var(--color-surface); border-left: 1px solid var(--color-border); box-shadow: var(--shadow-xl); z-index: 1000; transform: translateX(100%); transition: transform var(--motion-base); overflow-y: auto; }
.nav-drawer.open { transform: translateX(0); }
.nav-drawer-header { display: flex; align-items: center; justify-content: space-between; padding: var(--space-lg); border-bottom: 1px solid var(--color-border); }
.nav-drawer-close { width: 40px; height: 40px; border: none; background: transparent; cursor: pointer; display: flex; align-items: center; justify-content: center; border-radius: var(--radius-md); color: var(--color-text-secondary); }
.nav-drawer-close:hover { background: var(--color-surface-hover); }
.nav-drawer-list { list-style: none; margin: 0; padding: var(--space-lg); }
.nav-drawer-item { display: block; width: 100%; text-align: left; padding: var(--space-md) var(--space-lg); font-size: var(--text-body-size); font-weight: 600; color: var(--color-text-primary); background: transparent; border: none; border-radius: var(--radius-md); cursor: pointer; transition: background var(--motion-fast); }
.nav-drawer-item:hover { background: var(--color-surface-hover); }
.nav-drawer-item.active { background: rgba(30, 64, 175, 0.1); color: var(--color-primary); }

@media (max-width: 1023px) { .nav-bar { display: none; } .nav-hamburger { display: flex; margin-left: auto; } }
@media (max-width: 639px) { .nav-btn { padding: var(--space-sm) var(--space-md); font-size: var(--text-caption-size); } }

/* ─── Filter Bar ─── */
.filter-bar { display: flex; flex-wrap: wrap; gap: var(--space-lg); align-items: flex-end; padding: var(--space-lg); background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); margin-bottom: var(--space-xl); }
.filter-group { display: flex; flex-direction: column; gap: var(--space-xs); min-width: 180px; flex: 1; }
.filter-label { font-size: var(--text-micro-size); font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; color: var(--color-text-muted); }
.filter-select { width: 100%; padding: var(--space-sm) var(--space-md); font-size: var(--text-body-sm-size); font-family: var(--font-stack); color: var(--color-text-primary); background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-md); cursor: pointer; transition: border-color var(--motion-fast), box-shadow var(--motion-fast); }
.filter-select:focus { outline: none; border-color: var(--color-primary); box-shadow: var(--shadow-focus); }
.filter-date { width: 100%; padding: var(--space-sm) var(--space-md); font-size: var(--text-body-sm-size); font-family: var(--font-stack); color: var(--color-text-primary); background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-md); }
.filter-actions { display: flex; gap: var(--space-md); align-items: flex-end; flex-shrink: 0; }
@media (max-width: 767px) { .filter-bar { flex-direction: column; align-items: stretch; } .filter-group { min-width: 0; } .filter-actions { justify-content: flex-end; } }

/* ─── Page Header ─── */
.page-header { display: flex; align-items: center; justify-content: space-between; gap: var(--space-lg); flex-wrap: wrap; margin-bottom: var(--space-xl); padding: var(--space-lg) var(--space-xl); background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm); }
.page-header-content { flex: 1; min-width: 0; }
.page-title { font-size: var(--text-h1-size); font-weight: 800; letter-spacing: -0.02em; color: var(--color-text-primary); margin: 0 0 var(--space-sm); }
.page-subtitle { font-size: var(--text-body-size); color: var(--color-text-secondary); margin: 0; line-height: 1.5; }
.page-meta { display: flex; flex-wrap: wrap; gap: var(--space-sm); margin-top: var(--space-md); }
.meta-chip { font-size: var(--text-caption-size); font-weight: 600; letter-spacing: 0.03em; color: var(--color-text-muted); background: var(--color-bg); border: 1px solid var(--color-border); border-radius: var(--radius-full); padding: 4px 11px; white-space: nowrap; }
.meta-chip .dot { display: inline-block; width: 6px; height: 6px; border-radius: 50%; margin-right: var(--space-xs); }
.meta-chip.primary .dot { background: var(--color-primary); }
.meta-chip.warning .dot { background: var(--color-warning); }
.meta-chip.accent .dot { background: var(--color-accent); }
.meta-chip.info .dot { background: var(--color-info); }
.page-actions { display: flex; gap: var(--space-md); flex-shrink: 0; }
@media (max-width: 767px) { .page-header { flex-direction: column; align-items: stretch; } .page-actions { width: 100%; justify-content: flex-end; } }

/* ─── Insight Banner ─── */
.insight-banner { background: var(--color-surface); border: 1px solid var(--color-border); border-left: 3px solid var(--color-primary); border-radius: var(--radius-md); padding: var(--space-lg) var(--space-xl); margin: var(--space-lg) 0; box-shadow: var(--shadow-sm); }
.insight-label { font-size: var(--text-micro-size); font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase; color: var(--color-primary); margin-bottom: var(--space-sm); }
.insight-text { font-size: var(--text-body-sm-size); line-height: 1.6; color: var(--color-text-primary); margin: 0 0 var(--space-sm); }
.insight-action { font-size: var(--text-body-sm-size); font-weight: 600; color: var(--color-text-primary); margin: 0; }

/* ─── Footer ─── */
.footer { margin-top: var(--space-3xl); padding-top: var(--space-xl); border-top: 1px solid var(--color-border); font-size: var(--text-caption-size); color: var(--color-text-muted); line-height: 1.6; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: var(--space-md); }
.footer a { color: var(--color-text-muted); transition: color var(--motion-fast); }
.footer a:hover { color: var(--color-primary); }
.footer strong { color: var(--color-text-secondary); }

/* ─── Empty State ─── */
.empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: var(--space-3xl) var(--space-xl); background: var(--color-surface); border: 1px dashed var(--color-border); border-radius: var(--radius-lg); text-align: center; margin: var(--space-xl) 0; }
.empty-icon { font-size: 48px; margin-bottom: var(--space-lg); opacity: 0.5; }
.empty-title { font-size: var(--text-body-lg-size); font-weight: 700; color: var(--color-text-primary); margin: 0 0 var(--space-md); }
.empty-text { font-size: var(--text-body-sm-size); color: var(--color-text-muted); margin: 0; max-width: 400px; }

/* ─── Responsive Grid ─── */
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(var(--kpi-card-min-width), 1fr)); gap: var(--space-md); margin: var(--space-md) 0; }
.chart-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: var(--space-xl); margin: var(--space-xl) 0; }
@media (max-width: 1023px) { .chart-grid { grid-template-columns: 1fr; } }
@media (max-width: 639px) { .kpi-grid { grid-template-columns: 1fr 1fr; } }
@media (max-width: 479px) { .kpi-grid { grid-template-columns: 1fr; } }

/* ─── Plotly Container ─── */
.plotly-container { width: 100%; height: var(--chart-height); border-radius: var(--radius-sm); overflow: hidden; }
@media (max-width: 767px) { .plotly-container { height: 280px; } }

/* ─── Animations ─── */
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
@keyframes slideIn { from { opacity: 0; transform: translateX(-10px); } to { opacity: 1; transform: translateX(0); } }
.animate-fade-in { animation: fadeIn var(--motion-base) ease-out; }
.animate-slide-in { animation: slideIn var(--motion-base) ease-out; }

/* ─── Utility Classes ─── */
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
.text-muted { color: var(--color-text-muted); }
.text-secondary { color: var(--color-text-secondary); }
.text-primary { color: var(--color-primary); }
.text-accent { color: var(--color-accent); }
.text-warning { color: var(--color-warning); }
.text-success { color: var(--color-success); }
.flex { display: flex; }
.flex-col { flex-direction: column; }
.items-center { align-items: center; }
.justify-between { justify-content: space-between; }
.gap-md { gap: var(--space-md); }
.gap-lg { gap: var(--space-lg); }
.w-full { width: 100%; }
.min-w-0 { min-width: 0; }
.overflow-hidden { overflow: hidden; }

/* ─── Streamlit Overrides ─── */
.stApp { background: var(--color-bg) !important; font-family: var(--font-stack) !important; }
header[data-testid="stHeader"] { background: transparent !important; height: 0 !important; }
.stToolbar { display: none !important; }
section[data-testid="stSidebar"] { background: var(--color-surface) !important; border-right: 1px solid var(--color-border) !important; width: 280px !important; min-width: 280px !important; max-width: 280px !important; }
section[data-testid="stSidebar"] > div { padding: var(--space-lg) !important; }
section[data-testid="stSidebar"] .stMarkdown { color: var(--color-text-primary) !important; }
.main .block-container { padding: var(--space-xl) var(--space-2xl) !important; max-width: 1400px !important; }
.stButton > button { background: var(--color-surface) !important; color: var(--color-text-primary) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; padding: var(--space-sm) var(--space-md) !important; font-size: var(--text-body-sm-size) !important; font-weight: 600 !important; font-family: var(--font-stack) !important; transition: all var(--motion-fast) !important; }
.stButton > button:hover { background: var(--color-surface-hover) !important; border-color: var(--color-border-strong) !important; color: var(--color-text-primary) !important; }
.stButton > button:focus-visible { outline: 2px solid var(--color-primary) !important; outline-offset: 2px !important; }
.stButton > button[kind="primary"] { background: var(--color-primary) !important; color: var(--color-text-inverse) !important; border-color: var(--color-primary) !important; }
.stButton > button[kind="primary"]:hover { background: var(--color-primary-hover) !important; border-color: var(--color-primary-hover) !important; }
.stSelectbox > div > div { background: var(--color-surface) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; }
.stSelectbox > div > div:focus-within { border-color: var(--color-primary) !important; box-shadow: var(--shadow-focus) !important; }
.stMultiSelect > div > div { background: var(--color-surface) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; }
.stDateInput > div > div > input { background: var(--color-surface) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; color: var(--color-text-primary) !important; font-family: var(--font-stack) !important; font-size: var(--text-body-sm-size) !important; }
.stDataFrame { border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; overflow: hidden !important; }
.stDataFrame [data-testid="stDataFrameContainer"] { border-radius: var(--radius-md) !important; }
[data-testid="stMetric"] { background: var(--color-surface) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-lg) !important; padding: var(--space-lg) var(--space-xl) !important; box-shadow: var(--shadow-sm) !important; }
[data-testid="stMetricLabel"] { font-size: var(--text-micro-size) !important; font-weight: var(--text-micro-weight) !important; letter-spacing: 0.08em !important; text-transform: uppercase !important; color: var(--color-text-muted) !important; }
[data-testid="stMetricValue"] { font-size: 28px !important; font-weight: 800 !important; letter-spacing: -0.02em !important; color: var(--color-text-primary) !important; font-variant-numeric: tabular-nums !important; }
[data-testid="stMetricDelta"] { font-size: var(--text-caption-size) !important; font-weight: 600 !important; }
.streamlit-expanderHeader { background: var(--color-surface) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; font-weight: 600 !important; color: var(--color-text-primary) !important; }
.streamlit-expanderContent { background: var(--color-surface) !important; border: 1px solid var(--color-border) !important; border-top: none !important; border-radius: 0 0 var(--radius-md) var(--radius-md) !important; }
.stTabs [data-baseweb="tab-list"] { gap: var(--space-sm) !important; border-bottom: 1px solid var(--color-border) !important; padding-bottom: var(--space-md) !important; }
.stTabs [data-baseweb="tab"] { padding: var(--space-sm) var(--space-md) !important; font-size: var(--text-label-size) !important; font-weight: 700 !important; letter-spacing: 0.03em !important; text-transform: uppercase !important; background: var(--color-surface) !important; color: var(--color-text-secondary) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; transition: all var(--motion-fast) !important; }
.stTabs [data-baseweb="tab"]:hover { background: var(--color-surface-hover) !important; border-color: var(--color-border-strong) !important; color: var(--color-text-primary) !important; }
.stTabs [aria-selected="true"] { background: var(--color-primary) !important; color: var(--color-text-inverse) !important; border-color: var(--color-primary) !important; }
.stDownloadButton > button { background: var(--color-surface) !important; color: var(--color-text-primary) !important; border: 1px solid var(--color-border) !important; }
.stDownloadButton > button:hover { background: var(--color-surface-hover) !important; border-color: var(--color-border-strong) !important; }
.stCheckbox > label { color: var(--color-text-primary) !important; font-size: var(--text-body-sm-size) !important; }
.stRadio > label { color: var(--color-text-primary) !important; font-size: var(--text-body-sm-size) !important; }
.stSlider > div > div > div > div { background: var(--color-primary) !important; }
.stProgress > div > div > div > div { background: var(--color-primary) !important; }
.stSpinner > div { border-top-color: var(--color-primary) !important; }
.stAlert { border-radius: var(--radius-md) !important; border: 1px solid !important; }
.stAlert[data-baseweb="notification"] { background: var(--color-surface) !important; color: var(--color-text-primary) !important; }
.stMarkdown { color: var(--color-text-primary) !important; }
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 { color: var(--color-text-primary) !important; }
.stMarkdown code { background: var(--color-surface-hover) !important; color: var(--color-primary) !important; padding: 2px 6px !important; border-radius: var(--radius-sm) !important; font-size: 0.9em !important; }
.stMarkdown pre { background: var(--color-surface) !important; border: 1px solid var(--color-border) !important; border-radius: var(--radius-md) !important; padding: var(--space-lg) !important; }
.stMarkdown pre code { background: transparent !important; padding: 0 !important; color: var(--color-text-primary) !important; }
.js-plotly-plot { border-radius: var(--radius-sm) !important; overflow: hidden !important; }
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--color-border); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: var(--color-border-strong); }
::selection { background: rgba(30, 64, 175, 0.2); color: var(--color-text-primary); }
@media print { .skip-link, .nav-bar, .nav-hamburger, .filter-bar, .page-actions, .chart-actions, .stButton, .stDownloadButton, .stSelectbox, .stDateInput, .stCheckbox, .stRadio, .stSlider, .stSpinner, .stToolbar, header[data-testid="stHeader"], section[data-testid="stSidebar"] { display: none !important; } .main .block-container { padding: 0 !important; max-width: none !important; } body { background: white !important; color: black !important; } .kpi-card, .chart-card, .table-wrapper, .page-header, .insight-banner, .footer { break-inside: avoid; box-shadow: none !important; border-color: #ccc !important; } }
</style>
""", unsafe_allow_html=True)


# ─── Page Config ───
PAGE_CONFIG = {
    "page_title": "FoodTrust — Refund Risk & Operations Analytics",
    "page_icon": "🍽️",
    "layout": "wide",
    "initial_sidebar_state": "expanded",
}

def setup_page() -> None:
    st.set_page_config(**PAGE_CONFIG)
    inject_css()
    st.markdown('<a href="#main-content" class="skip-link">Skip to main content</a>', unsafe_allow_html=True)
    # Theme persistence (light/dark). Default light; stored in session state.
    if "theme" not in st.session_state:
        st.session_state.theme = "light"
    _dark = st.session_state.theme == "dark"
    # Apply dark theme via CSS variables on .stApp (Streamlit does not execute inline <script>).
    if _dark:
        st.markdown(
            """
            <style>
            .stApp {
              --color-bg: #0D1117 !important;
              --color-surface: #161B22 !important;
              --color-surface-hover: #21262D !important;
              --color-border: #30363D !important;
              --color-border-strong: #8B949E !important;
              --color-text-primary: #E6EDF3 !important;
              --color-text-secondary: #9CA3AF !important;
              --color-text-muted: #6E7681 !important;
              --color-text-inverse: #0D1117 !important;
              --color-primary: #58A6FF !important;
              --color-primary-hover: #3D8BFD !important;
              --color-accent: #D29922 !important;
              --color-accent-soft: #3D2B16 !important;
              --color-warning: #D29922 !important;
              --color-success: #3FB950 !important;
              --color-success-soft: #0D2C18 !important;
              --color-info: #79C0FF !important;
              --tier-high-text: #FF7B72 !important;
              --tier-high-bg: #2D1A1A !important;
              --tier-high-border: #FF7B72 !important;
              --tier-medium-text: #D29922 !important;
              --tier-medium-bg: #2D261A !important;
              --tier-medium-border: #D29922 !important;
              --tier-low-text: #3FB950 !important;
              --tier-low-bg: #1A2D1A !important;
              --tier-low-border: #3FB950 !important;
              background: #0D1117 !important;
            }
            .stApp .stMarkdown, .stApp .stMarkdown p, .stApp .stMarkdown div,
            .stApp label, .stApp .stButton > button, .stApp .stSelectbox > div > div,
            .stApp .stMetricLabel, .stApp .stMetricValue, .stApp .stMetricDelta { color: #E6EDF3 !important; }
            .stApp .stMarkdown h1, .stApp .stMarkdown h2, .stApp .stMarkdown h3, .stApp .stMarkdown h4 { color: #E6EDF3 !important; }
            .stApp .kpi-card, .stApp .chart-card, .stApp .page-header, .stApp .insight-banner,
            .stApp .table-wrapper, .stApp .streamlit-expanderHeader, .stApp .streamlit-expanderContent { background: #161B22 !important; border-color: #30363D !important; }
            .stApp section[data-testid="stSidebar"] { background: #161B22 !important; border-right-color: #30363D !important; }
            </style>
            """,
            unsafe_allow_html=True,
        )

# ─── Constants ───
RISK_WEIGHTS = {
    "Refund_Rate": 0.40,
    "Reason_Repetition_Rate": 0.30,
    "Refunds_Per_Day": 0.20,
    "Avg_Reason_Length": 0.10,
}
MIN_ORDERS_THRESHOLD = 5
MIN_REFUND_RATE_PCT = 30

_REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = str(_REPO_ROOT / "data" / "processed" / "zomato_with_refunds.csv")
TRUTH_PATH = str(_REPO_ROOT / "data" / "processed" / "ground_truth_customer_risk.csv")
METRICS_PATH = str(_REPO_ROOT / "data" / "metrics.json")

try:
    from kpi_engine import (BAND_LABELS, apply_global_filters, band_refund_rates, compute_kpis, load_metric_definitions, volume_band)
except ImportError:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from dashboard.kpi_engine import (BAND_LABELS, apply_global_filters, band_refund_rates, compute_kpis, load_metric_definitions, volume_band)

try:
    from decision_history import render_history
except ImportError:
    from dashboard.decision_history import render_history

try:
    from decision_copilot import ask
except ImportError:
    from dashboard.decision_copilot import ask

# ─── Data Loading (Cached) ───
@st.cache_data
def load_orders(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"], dayfirst=True)
    return df

@st.cache_data
def load_truth(path: str):
    from pathlib import Path as _P
    p = _P(path)
    if not p.exists():
        return None
    return pd.read_csv(p)

def build_customer_risk_table(orders: pd.DataFrame) -> pd.DataFrame:
    customer_stats = orders.groupby("Customer_ID").agg(
        Total_Orders=("ID", "count"),
        Total_Refunds=("Refund_Requested", "sum"),
        Total_Refund_Amount=("Refund_Amount", "sum"),
    ).reset_index()
    customer_stats["Refund_Rate"] = (customer_stats["Total_Refunds"] / customer_stats["Total_Orders"] * 100).round(2)

    flagged = customer_stats[
        (customer_stats["Total_Orders"] >= MIN_ORDERS_THRESHOLD) & (customer_stats["Refund_Rate"] > MIN_REFUND_RATE_PCT)
    ].copy()

    if flagged.empty:
        for col in ("Reason_Repetition_Rate", "Avg_Reason_Length", "Days_Span", "Refunds_Per_Day", "Fraud_Risk_Score", "Last_Order_Date", "City"):
            flagged[col] = pd.Series(dtype="float64")
        flagged["Risk_Tier"] = pd.Series(dtype="object")
        return flagged

    refund_df = orders[orders["Refund_Requested"] == True].copy()
    refund_df["Reason_Length"] = refund_df["Refund_Reason"].str.len()

    def top_reason_rate(group: pd.DataFrame) -> float:
        if len(group) == 0: return 0.0
        counts = group["Refund_Reason"].value_counts()
        return round(counts.iloc[0] / len(group) * 100, 2)

    reason_repetition = (refund_df.groupby("Customer_ID")[["Refund_Reason"]].apply(top_reason_rate).reset_index(name="Reason_Repetition_Rate"))
    avg_reason_length = refund_df.groupby("Customer_ID").agg(Avg_Reason_Length=("Reason_Length", "mean")).reset_index()
    timeline = refund_df.groupby("Customer_ID").agg(First_Refund=("Order_Date", "min"), Last_Refund=("Order_Date", "max"), Refund_Count=("Refund_Requested", "count")).reset_index()
    timeline["Days_Span"] = (timeline["Last_Refund"] - timeline["First_Refund"]).dt.days
    timeline["Refunds_Per_Day"] = (timeline["Refund_Count"] / (timeline["Days_Span"] + 1)).round(4)

    flagged = flagged.merge(reason_repetition, on="Customer_ID", how="left")
    flagged = flagged.merge(avg_reason_length, on="Customer_ID", how="left")
    flagged = flagged.merge(timeline[["Customer_ID", "Days_Span", "Refunds_Per_Day"]], on="Customer_ID", how="left")
    flagged[list(RISK_WEIGHTS)] = flagged[list(RISK_WEIGHTS)].fillna(0)

    flagged = flagged.reset_index(drop=True)
    flagged["Fraud_Risk_Score"] = 0.0
    if len(flagged):
        scaler = MinMaxScaler(feature_range=(0, 100))
        scaled = scaler.fit_transform(flagged[list(RISK_WEIGHTS)])
        scaled_df = pd.DataFrame(scaled, columns=[f"Score_{c}" for c in RISK_WEIGHTS])
        flagged["Fraud_Risk_Score"] = sum(scaled_df[f"Score_{col}"] * weight for col, weight in RISK_WEIGHTS.items()).round(2)

    flagged["Risk_Tier"] = pd.cut(flagged["Fraud_Risk_Score"], bins=[-1, 40, 70, 100], labels=["Low", "Medium", "High"])

    latest_order = orders.groupby("Customer_ID")["Order_Date"].max().rename("Last_Order_Date")
    latest_city = orders.sort_values("Order_Date").groupby("Customer_ID")["City"].last().rename("City")
    flagged = flagged.merge(latest_order, on="Customer_ID", how="left")
    flagged = flagged.merge(latest_city, on="Customer_ID", how="left")

    return flagged.sort_values("Fraud_Risk_Score", ascending=False).reset_index(drop=True)

# ─── Chart Helpers ───
def concentration_curve(orders: pd.DataFrame):
    total = float(orders["Refund_Amount"].sum())
    cust = orders.groupby("Customer_ID")["Refund_Amount"].sum().sort_values(ascending=False)
    n = len(cust)
    cum = (cust.cumsum() / total * 100).values
    x = np.arange(1, n + 1) / n * 100
    k50 = int(np.searchsorted(cum, 50) + 1)
    k80 = int(np.searchsorted(cum, 80) + 1)
    k10 = max(1, int(np.ceil(n * 0.10)))
    return x, cum, n, total, k50, k80, float(cum[k10 - 1])

# ─── Component Renderers (inline for performance) ───
def render_kpi_card(label, value, sub="", note="", icon="", accent="#1E40AF", trend="", trend_good=True, compact=False):
    st.markdown(f"""
    <div class="kpi-card{' compact' if compact else ''}" style="border-left: 3px solid {accent};">
        <div class="kpi-header">
            <div class="kpi-icon" style="background: rgba({int(accent[1:3],16)}, {int(accent[3:5],16)}, {int(accent[5:7],16)}, 0.12); color: {accent};">{icon}</div>
            <div class="kpi-label">{label}</div>
        </div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-sub">{sub}</div>
        {f'<div class="kpi-note">{note}</div>' if note else ''}
        {f'<div class="kpi-trend {"up" if trend_good else "down"}">{"▲" if trend_good else "▼"} {trend}</div>' if trend else ''}
    </div>
    """, unsafe_allow_html=True)

def render_kpi_row(cards, columns=4):
    cols = st.columns(min(columns, len(cards)))
    for i, card in enumerate(cards):
        with cols[i % columns]:
            render_kpi_card(**card)

def render_tier_badge(tier, size="md"):
    tier = str(tier).strip().capitalize()
    colors = {"High": {"text": "#DC2626", "bg": "#FEF2F2", "border": "#FECACA"}, "Medium": {"text": "#D97706", "bg": "#FEF3C7", "border": "#FDE68A"}, "Low": {"text": "#059669", "bg": "#D1FAE5", "border": "#BBF7D0"}}
    c = colors.get(tier, colors["Low"])
    icons = {"High": "●", "Medium": "●", "Low": "●"}
    size_styles = {"sm": "font-size: 9px; padding: 1px 6px;", "md": "font-size: 10px; padding: 2px 9px;", "lg": "font-size: 11px; padding: 3px 12px;"}
    style = size_styles.get(size, size_styles["md"])
    icon = icons.get(tier, "")
    st.markdown(f'<span class="tier-badge {tier.lower()} tier-badge-{size}" style="color: {c["text"]}; background: {c["bg"]}; border-color: {c["border"]}; {style}"><span aria-hidden="true">{icon}</span> <span>{tier.upper()}</span></span>', unsafe_allow_html=True)

def render_chart_card(title, fig, description="", insight="", height=360, key=None):
    _layout = _plotly_layout(st.session_state.get("theme", "light"))
    fig.update_layout(template=_layout["template"], height=height, margin=_layout["margin"],
        title_font=_layout["title_font"], font=_layout["font"],
        paper_bgcolor=_layout["paper_bgcolor"], plot_bgcolor=_layout["plot_bgcolor"],
        hoverlabel=_layout["hoverlabel"], hovermode=_layout["hovermode"],
        xaxis=_layout["xaxis"], yaxis=_layout["yaxis"], legend=_layout["legend"],
        colorway=_layout["colorway"])
    fig.update_layout(title=dict(text=title, font=_layout["title_font"]), height=height)
    if not fig.layout.xaxis.title.text: fig.update_xaxes(title_text="")
    if not fig.layout.yaxis.title.text: fig.update_yaxes(title_text="")
    
    # Apply tier colors to traces that have tier names (theme-aware)
    _theme = st.session_state.get("theme", "light")
    tier_colors = {"High": "#DC2626", "Medium": "#D97706", "Low": "#059669"} if _theme == "light" else {"High": "#f85149", "Medium": "#d29922", "Low": "#3fb950"}
    for trace in fig.data:
        if hasattr(trace, 'name') and trace.name in tier_colors:
            trace.marker.color = tier_colors[trace.name]

    desc_id = f"chart-desc-{key}" if key else None
    title_id = f"chart-title-{key}" if key else ""
    insight_html = f'<p class="chart-insight">{insight}</p>' if insight else ""
    st.markdown(f'<div class="chart-card" role="img" aria-labelledby="{title_id}" aria-describedby="{desc_id or ""}"><div class="chart-header"><h3 class="chart-title" id="{title_id}">{title}</h3></div><p class="chart-description" id="{desc_id or ""}">{description}</p><div class="plotly-container" style="height: {height}px;"></div>{insight_html}</div>', unsafe_allow_html=True)
    st.plotly_chart(fig, use_container_width=True, key=key)

def render_tier_badge_inline(tier):
    colors = {"High": {"text": "#DC2626", "bg": "#FEF2F2", "border": "#FECACA"}, "Medium": {"text": "#D97706", "bg": "#FEF3C7", "border": "#FDE68A"}, "Low": {"text": "#059669", "bg": "#D1FAE5", "border": "#BBF7D0"}}
    c = colors.get(str(tier).strip().capitalize(), colors["Low"])
    icons = {"High": "●", "Medium": "●", "Low": "●"}
    icon = icons.get(str(tier).strip().capitalize(), "")
    return f'<span class="tier-badge {str(tier).lower()}" style="color: {c["text"]}; background: {c["bg"]}; border-color: {c["border"]}; font-size: 10px; padding: 2px 9px;"><span aria-hidden="true">{icon}</span> <span>{str(tier).upper()}</span></span>'

def render_insight_banner(label, text, action_text="", action_callback=None, action_key="insight_action"):
    st.markdown(f'<div class="insight-banner"><div class="insight-label">{label}</div><p class="insight-text">{text}</p></div>', unsafe_allow_html=True)
    if action_text and action_callback:
        if st.button(action_text, key=action_key, use_container_width=False):
            action_callback()

def render_footer(text=None):
    default = "Refund rate = refunded orders ÷ total orders in the current view. A customer is flagged at ≥5 orders AND refund rate > 30% — a flag means <i>investigate</i>, never guilty. The score is a simple weighted formula (refund rate 40% · reason repetition 30% · refunds/day 20% · reason length 10%), checked against known test cases in this synthetic dataset. The data is seeded/synthetic — disclosed in the README and data dictionary. KPI chips compare with the previous month only where data coverage allows."
    st.markdown(f'<div class="footer"><div>{text or default}</div></div>', unsafe_allow_html=True)

def render_empty_state(title="No records match the selected filters", text="Reset the filters to bring the full dataset back into scope.", icon="🔎"):
    st.markdown(f'<div class="empty-state"><div class="empty-icon">{icon}</div><div class="empty-title">{title}</div><div class="empty-text">{text}</div></div>', unsafe_allow_html=True)

def render_brand_header(orders_count, period_label, subtitle="Which refunds deserve review first — ranked, prioritized, actionable", export_df=None):
    st.markdown(f"""
    <div style="display:flex;justify-content:space-between;align-items:center;gap:16px;background:var(--color-surface);border:1px solid var(--color-border);border-radius:12px;padding:16px 20px;margin-bottom:16px;flex-wrap:wrap;box-shadow:0 1px 3px rgba(0,0,0,.04);">
      <div style="display:flex;align-items:center;gap:14px;min-width:0;">
        <div style="width:38px;height:38px;border-radius:10px;flex-shrink:0;background:linear-gradient(135deg,var(--color-primary),#7C3AED);display:flex;align-items:center;justify-content:center;font-weight:800;font-size:15px;letter-spacing:.5px;color:#fff;">FT</div>
        <div><div style="font-size:18px;font-weight:800;letter-spacing:-0.2px;color:var(--color-text-primary);">FoodTrust — Refund Risk &amp; Marketplace Intelligence</div><div style="font-size:11.5px;color:var(--color-text-muted);margin-top:1px;">{subtitle}</div></div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:5px 11px;white-space:nowrap;"><span style="color:var(--color-primary);margin-right:4px;">●</span>&nbsp; Historical dataset · Interactive analysis · Synthetic refund layer</span>
        <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:5px 11px;white-space:nowrap;">{orders_count:,} orders in scope · {period_label}</span>
        <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:5px 11px;white-space:nowrap;">Delivery data: public · Refund layer: synthetic</span>
        <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:5px 11px;white-space:nowrap;">Review priority score ≠ proof of fraud</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    if export_df is not None and len(export_df):
        st.download_button("⬇ Export queue", data=export_df.to_csv(index=False).encode("utf-8"), file_name="flagged_queue_current_scope.csv", mime="text/csv", help="Download the flagged investigation queue for the current filter scope.", use_container_width=True)


# ─── Main App ───
def main():
    setup_page()

    # Wire API keys from Streamlit secrets
    try:
        if "GOOGLE_API_KEY" in st.secrets and not os.environ.get("GOOGLE_API_KEY"):
            os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]
        if "OPENAI_API_KEY" in st.secrets and not os.environ.get("OPENAI_API_KEY"):
            os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
    except Exception:
        pass

    orders = load_orders(DATA_PATH)
    suspects = build_customer_risk_table(orders)
    truth = load_truth(TRUTH_PATH)

    try:
        metric_defs = load_metric_definitions(METRICS_PATH)
    except (OSError, ValueError):
        metric_defs = None

    # ─── Sidebar ───
    period_label = f"{orders['Order_Date'].min().strftime('%b %Y')} – {orders['Order_Date'].max().strftime('%d %b %Y')}"
    n_refunds = int(orders["Refund_Requested"].sum())

    with st.sidebar:
        st.markdown(f"""
        <div style="display:flex;gap:10px;align-items:center;padding:4px 4px 12px;border-bottom:1px solid var(--color-border);margin-bottom:12px;">
          <div style="width:40px;height:40px;border-radius:10px;flex-shrink:0;background:linear-gradient(135deg,var(--color-primary),#7C3AED);display:flex;align-items:center;justify-content:center;font-weight:900;font-size:18px;color:#fff;">FT</div>
          <div><div style="font-size:14px;font-weight:800;color:var(--color-text-primary);line-height:1.2;">FoodTrust</div><div style="font-size:11px;color:var(--color-text-muted);margin-top:2px;">Refund &amp; Trust Intelligence</div></div>
        </div>
        """, unsafe_allow_html=True)

        # ─── Theme toggle ───
        _theme_label = "🌙 Dark mode" if st.session_state.theme == "light" else "☀️ Light mode"
        if st.button(_theme_label, key="theme_toggle", use_container_width=True, help="Switch between light and dark enterprise themes."):
            st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
            st.rerun()

        st.markdown(f"""
        <div style="font-size:11px;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:8px;padding:8px 10px;margin-bottom:12px;line-height:1.5;">
          📅 <b>{period_label}</b><br>
          {len(orders):,} orders · {n_refunds:,} refunds<br>
          <span style="color:var(--color-text-muted)">Synthetic refund layer — disclosed</span></div>
        """, unsafe_allow_html=True)

        st.markdown("**Filters**")

        all_city_types = sorted(orders["City"].dropna().unique().tolist())
        selected_cities = st.multiselect("City type", all_city_types, default=all_city_types, help="Order-level city type — applies to every page.", key="f_city")
        selected_bands = st.multiselect("Customer volume band", BAND_LABELS, default=BAND_LABELS, help="1-2 / 3-5 / 6-10 / 11-20 / 21+ orders (customer-level) — applies to every page.", key="f_band")

        city_subset = selected_cities if len(selected_cities) < len(all_city_types) else None
        band_subset = selected_bands if len(selected_bands) < len(BAND_LABELS) else None

        orders_f = apply_global_filters(orders, city_subset, band_subset)
        suspects_scope = suspects
        if city_subset:
            suspects_scope = suspects_scope[suspects_scope["City"].isin(city_subset)]
        if band_subset:
            suspects_scope = suspects_scope[suspects_scope["Total_Orders"].apply(lambda x: "1-2 orders" if x <= 2 else ("3-5 orders" if x <= 5 else ("6-10 orders" if x <= 10 else ("11-20 orders" if x <= 20 else "21+ orders")))).isin(band_subset)]

        st.markdown("**Investigation filters**")
        min_date = suspects["Last_Order_Date"].min().date()
        max_date = suspects["Last_Order_Date"].max().date()
        date_range = st.date_input("Last order date range", value=(min_date, max_date), min_value=min_date, max_value=max_date, key="f_date")
        risk_tiers = st.multiselect("Risk tier", ["Low", "Medium", "High"], default=["Low", "Medium", "High"], key="f_tier")

        filtered = suspects_scope[suspects_scope["Risk_Tier"].isin(risk_tiers)]
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start, end = date_range
            filtered = filtered[(filtered["Last_Order_Date"].dt.date >= start) & (filtered["Last_Order_Date"].dt.date <= end)]

        # Active filter chips
        chips = []
        if len(selected_cities) < len(all_city_types): chips.append(f"City: {', '.join(selected_cities) if selected_cities else 'none'}")
        if len(selected_bands) < len(BAND_LABELS): chips.append(f"Volume band: {', '.join(selected_bands) if selected_bands else 'none'}")
        if len(risk_tiers) < 3: chips.append(f"Tier: {', '.join(risk_tiers) if risk_tiers else 'none'}")

        html = "".join(f'<span style="font-size:11px;font-weight:600;color:var(--color-primary);background:rgba(30, 64, 175,.12);border:1px solid rgba(30, 64, 175,.3);border-radius:999px;padding:3px 10px;">{c}</span>' for c in chips) if chips else '<span style="font-size:11px;color:var(--color-text-muted);">No filters active — full dataset in scope</span>'
        st.markdown(f'<div style="margin-top:2px;"><div style="font-size:10px;font-weight:700;letter-spacing:.07em;color:var(--color-text-muted);text-transform:uppercase;margin-bottom:4px;">Active scope</div><div style="display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 4px;">{html}</div></div>', unsafe_allow_html=True)

        if st.button("↺ Reset all filters", help="Restore the full dataset into scope.", use_container_width=True):
            for _k in ("f_city", "f_band", "f_tier", "f_date"): st.session_state.pop(_k, None)
            st.rerun()

        with st.expander("📖 Methodology & how to read this"):
            st.markdown("- **Refund rate** = refunded orders ÷ total orders (current scope)\n- **Flag eligibility**: ≥5 orders AND refund rate >30% — <i>a flag means review, never a guilt verdict</i>\n- **Risk score**: a simple weighted formula — refund rate 40% · reason repetition 30% · refunds/day 20% · reason length 10% ([methodology](https://github.com/rishi-1603/zomato-refund-fraud-analytics/blob/main/docs/risk_scoring_methodology.md))\n- **Validation**: the score is checked against known test cases (the data is synthetic, disclosed)\n- **Data**: seeded/synthetic Zomato-style delivery data — disclosed in the README")

    # ─── Navigation ───
    nav_items = ["1 Overview", "2 Refunds", "3 Risk review", "4 Operations", "5 Method"]

    if "nav_page" not in st.session_state:
        st.session_state.nav_page = 0

    cols = st.columns(5)
    for i, item in enumerate(nav_items):
        with cols[i]:
            is_active = i == st.session_state.nav_page
            if st.button(item, key=f"nav_{i}", use_container_width=True, type="primary" if is_active else "secondary"):
                st.session_state.nav_page = i
                st.rerun()

    st.markdown("---")

    page = st.session_state.nav_page

    if page == 0:
        page_executive(orders_f, suspects_scope, load_truth(TRUTH_PATH), None)
    elif page == 1:
        page_refunds(orders_f, suspects_scope, orders)
    elif page == 2:
        page_risk_review(suspects_scope, filtered)
    elif page == 3:
        page_operations(filtered, city_subset, band_subset, risk_tiers)
    elif page == 4:
        page_methodology(orders_f, suspects_scope)

    render_footer()


# ─── Page 1: Executive Overview ───
def page_executive(orders, suspects, truth, metric_defs):
    refund_amount = orders["Refund_Amount"].sum()
    flagged_exposure = suspects["Total_Refund_Amount"].sum()
    exposure_share = flagged_exposure / refund_amount * 100 if refund_amount else 0

    kpis = compute_kpis(orders, suspects, truth)
    mom = kpis["mom"]
    import importlib, sys
    engine = sys.modules[compute_kpis.__module__]
    if "partial_periods" not in mom:
        engine = importlib.reload(engine)
        kpis = engine.compute_kpis(orders, suspects, truth)
        mom = kpis["mom"]
    if "partial_periods" not in mom:
        st.warning("Analytics modules are refreshing. Please reload this page.")
        return
    if mom.get("partial_periods"):
        st.warning(mom["coverage_note"])

    period_label = f"{orders['Order_Date'].min().strftime('%b %Y')} – {orders['Order_Date'].max().strftime('%d %b %Y')}"
    render_brand_header(len(orders), period_label, export_df=suspects if len(suspects) else None)

    # KPI Row
    refund_orders = kpis.get("refund_orders", 0)
    refunders = int(orders.loc[orders["Refund_Requested"] == True, "Customer_ID"].nunique())
    avg_refund = kpis.get("refund_exposure", 0) / refund_orders if refund_orders else 0.0
    refunders_share = kpis.get("flagged_count", 0) / refunders * 100 if refunders else 0.0

    def _mom_chip(delta, suffix="%", up_is_good=True):
        if delta is None or mom.get("partial_periods"): return "", True
        good = (delta >= 0) == up_is_good
        arrow = "▲" if delta >= 0 else "▼"
        return f"{arrow} {delta:+.1f}{suffix}", good

    mom_orders, mom_orders_good = _mom_chip(mom.get("orders_delta_pct"))
    mom_exposure, mom_exposure_good = _mom_chip(mom.get("exposure_delta_pct"), up_is_good=False)

    cards = [
        {"label": "Delivery orders", "value": f"{kpis.get('total_orders', 0):,}", "sub": mom_orders, "note": "Observed orders in the current scope.", "icon": "🛒", "accent": "#1E40AF", "trend": mom_orders.replace("▲ ", "").replace("▼ ", "") if mom_orders else "", "trend_good": mom_orders_good},
        {"label": "Refund requests", "value": f"{refund_orders:,}", "sub": f"{kpis.get('refund_rate_pct', 0):.1f}% of orders", "note": "A refund request is not a confirmed refund.", "icon": "↩", "accent": "#DC2626"},
        {"label": "Total refund amount", "value": _inr(kpis.get('refund_exposure', 0)), "sub": mom_exposure, "note": "Historical refund value — not a confirmed loss.", "icon": "₹", "accent": "#D97706", "trend": mom_exposure.replace("▲ ", "").replace("▼ ", "") if mom_exposure else "", "trend_good": mom_exposure_good},
        {"label": "Accounts flagged for review", "value": f"{kpis.get('flagged_count', 0):,}", "sub": f"{refunders_share:.1f}% of refunders", "note": "Eligibility: ≥5 orders AND refund rate >30%. A flag means review — never a guilt verdict.", "icon": "🛡", "accent": "#7C3AED"},
        {"label": "Potential exposure", "value": _inr(kpis.get('flagged_exposure', 0)), "sub": f"{kpis.get('flagged_exposure_share_pct', 0):.1f}% of refunds", "note": "Refund value held by the flagged pool.", "icon": "⚠", "accent": "#1E40AF"},
        {"label": "Avg refund amount", "value": _inr(avg_refund), "sub": "Per refund request", "note": "Total refund amount ÷ refund requests.", "icon": "₹", "accent": "#EC4899"},
    ]
    render_kpi_row(cards, columns=4)

    st.caption("A refund request is not a confirmed refund, and a flag is a review priority — not proof of fraud. The refund layer is synthetic and disclosed in the README.")

    if metric_defs:
        with st.expander("📖 KPI definitions"):
            for _key, _m in metric_defs["metrics"].items():
                st.markdown(f"**{_key.replace('_', ' ').title()}** — {_m['definition']}")

    # Review Queue Snapshot
    if len(suspects):
        top_n = min(8, len(suspects))
        rows = ""
        for _, r in suspects.head(top_n).iterrows():
            tier = str(r["Risk_Tier"])
            rows += f'<div style="display:flex;align-items:center;gap:12px;padding:8px 4px;border-bottom:1px solid rgba(38,55,92,.5);font-size:12.5px;background:var(--color-surface);border:1px solid var(--color-border);border-radius:12px;padding:6px 14px;margin-top:6px;"><span style="font-size:10px;font-weight:800;letter-spacing:.07em;border-radius:999px;padding:2px 9px;flex-shrink:0;{"color:var(--tier-high-text);background:var(--tier-high-bg);border:1px solid var(--tier-high-border);" if tier=="High" else "color:var(--tier-medium-text);background:var(--tier-medium-bg);border:1px solid var(--tier-medium-border);" if tier=="Medium" else "color:var(--tier-low-text);background:var(--tier-low-bg);border:1px solid var(--tier-low-border);"}">{tier.upper()}</span><span style="color:var(--color-text-primary);font-weight:700;font-variant-numeric:tabular-nums;width:92px;">#{r["Customer_ID"]}</span><span style="color:var(--color-text-secondary);font-variant-numeric:tabular-nums;white-space:nowrap;"><b>{r["Fraud_Risk_Score"]:.1f}</b> risk score</span><span style="color:var(--color-text-secondary);font-variant-numeric:tabular-nums;white-space:nowrap;">{r["Refund_Rate"]:.0f}% refund rate · {int(r["Total_Refunds"])}/{int(r["Total_Orders"])} orders</span><span style="flex:1;"></span><span style="color:var(--color-text-secondary);font-variant-numeric:tabular-nums;"><b>₹{r["Total_Refund_Amount"]:,.0f}</b> exposure</span></div>'

        st.subheader("Review queue — highest priority first")
        st.caption("The highest review priority scores in the current view. A flag means look closer — never a guilt verdict. The full list, baselines and per-customer details are on the Customer Risk Review page.")
        st.markdown(f'<div style="background:var(--color-surface);border:1px solid var(--color-border);border-radius:12px;padding:6px 14px;margin-top:6px;">{rows}</div>', unsafe_allow_html=True)

    # Monthly Trend: Dual-Axis
    m = orders.groupby(orders["Order_Date"].dt.to_period("M")).agg(orders=("ID", "count"), refunds=("Refund_Requested", "sum")).reset_index()
    m["Order_Date"] = m["Order_Date"].dt.to_timestamp()
    m["refund_rate"] = (m["refunds"] / m["orders"] * 100).round(2)

    fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend.add_bar(x=m["Order_Date"], y=m["orders"], name="Orders", marker_color="#1E40AF", opacity=0.65, text=m["orders"], textposition="outside", textfont=dict(size=10))
    fig_trend.add_scatter(x=m["Order_Date"], y=m["refund_rate"], name="Refund rate (%)", mode="lines+markers", line=dict(color="#DC2626", width=3), marker=dict(size=8, color="#DC2626", line=dict(color="#F8FAFC", width=1)), secondary_y=True)
    if len(m):
        peak_idx = m["refund_rate"].idxmax()
        fig_trend.add_annotation(x=m.loc[peak_idx, "Order_Date"], y=m.loc[peak_idx, "refund_rate"], text=f"Peak {m.loc[peak_idx, 'refund_rate']:.1f}%", showarrow=True, arrowhead=2, ax=0, ay=-30, font=dict(color="#D97706", size=11), secondary_y=True)
    fig_trend.update_layout(title="Monthly order volume vs refund rate (observed data)", **_plotly_layout(st.session_state.get("theme", "light")), bargap=0.25)
    fig_trend.update_yaxes(title_text="Orders", secondary_y=False)
    fig_trend.update_yaxes(title_text="Refund rate (%)", secondary_y=True)

    # Bottom Row: Reasons + City
    left, right = st.columns(2)
    with left:
        reasons = orders[orders["Refund_Requested"] == True]["Refund_Reason"].value_counts().rename_axis("Reason").reset_index(name="count")
        if reasons.empty:
            st.caption("No refunds in the current scope — reason concentration is not computable here.")
        else:
            fig = px.bar(reasons, y="Reason", x="count", orientation="h", title="Refund reasons, ranked")
            fig.update_traces(marker_color="#7C3AED", text=reasons["count"], textposition="inside", insidetextanchor="end", textfont=dict(color="white", size=12))
            fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")))
            render_chart_card("Refund reasons, ranked", fig, insight="Top reason drives majority of refunds.")

    with right:
        city = orders.groupby("City").agg(orders=("ID", "count"), refunds=("Refund_Requested", "sum")).reset_index()
        city["refund_rate"] = (city["refunds"] / city["orders"] * 100).round(2)
        city = city.sort_values("orders", ascending=False)
        fig = px.bar(city, x="City", y="orders", color="refund_rate", color_continuous_scale=["#1E3A8A", "#1E40AF", "#FCA5A5"], title="Orders by city type (colour = refund rate)", text="orders", hover_data=["refunds", "refund_rate"])
        fig.update_traces(textposition="outside", marker_line_width=0)
        fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), yaxis_title="Orders")
        fig.update_coloraxes(colorbar_title="Refund rate (%)")
        render_chart_card("Orders by city type", fig, insight="Volume and refund rate vary by city tier.")

    # Risk Tier Distribution + Claim Behaviour
    tier_left, tier_right = st.columns(2)
    with tier_left:
        tier_counts = suspects["Risk_Tier"].value_counts().reindex(["Low", "Medium", "High"]).fillna(0).astype(int)
        fig = px.bar(tier_counts.rename_axis("Tier").reset_index(name="Flagged accounts"), x="Tier", y="Flagged accounts", color="Tier", category_orders={"Tier": ["Low", "Medium", "High"]}, color_discrete_map={"Low": "#059669", "Medium": "#D97706", "High": "#DC2626"}, title="Flagged pool by risk tier", text="Flagged accounts")
        fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")))
        fig.update_traces(textposition="outside", marker_line_width=0)
        render_chart_card("Flagged pool by risk tier", fig, description="Distribution of flagged accounts across risk tiers.", insight="Medium tier dominates — focus review capacity there.")

        gt_note = ""
        if truth is not None and truth["Planted_Risk"].notna().any():
            gt_mix = truth["Planted_Risk"].value_counts(normalize=True) * 100
            gt_note = f"Planted ground-truth mix across all {truth['Customer_ID'].nunique():,} customers (validation only, disclosed): Low {gt_mix.get('Low', 0):.0f}% · Medium {gt_mix.get('Medium', 0):.0f}% · High {gt_mix.get('High', 0):.0f}%."
        st.caption("Tiers come from the documented review priority score on the flagged pool — not from the planted labels. " + gt_note)

    with tier_right:
        refund_rows = orders[orders["Refund_Requested"] == True]
        refund_orders = int(orders["Refund_Requested"].sum())
        refunders = int(orders.loc[orders["Refund_Requested"] == True, "Customer_ID"].nunique())
        claims_per_refunder = refund_orders / refunders if refunders else 0.0
        refunds_by_cust = refund_rows.groupby("Customer_ID").size()
        repeat_claim_rate = (refunds_by_cust >= 2).mean() * 100 if len(refunds_by_cust) else 0.0
        reason_words = refund_rows["Refund_Reason"].dropna().str.split().str.len().mean()
        top_reason_share_val = refund_rows["Refund_Reason"].value_counts(normalize=True).iloc[0] * 100 if len(refund_rows) else 0.0
        chips = [(f"{claims_per_refunder:.1f}", "Avg. refund requests per refunding customer"), (f"{repeat_claim_rate:.1f}%", "Refunding customers with repeat claims"), (f"{reason_words:.1f}", "Avg. reason length (words)"), (f"{top_reason_share_val:.1f}%", "Top reason's share of all refunds")]
        st.markdown("**Claim behaviour**")
        cc1, cc2, cc3, cc4 = st.columns(4)
        for col, (v, l) in zip((cc1, cc2, cc3, cc4), chips):
            col.markdown(f'<div style="background:var(--color-surface);border:1px solid var(--color-border);border-radius:10px;padding:10px 12px;text-align:left;height:100%;"><div style="font-size:19px;font-weight:800;color:var(--color-text-primary);font-variant-numeric:tabular-nums;">{v}</div><div style="font-size:10px;font-weight:600;color:var(--color-text-muted);margin-top:2px;line-height:1.35;">{l}</div></div>', unsafe_allow_html=True)
        st.caption("Behavioural patterns of refund requests in the current scope. Repeat claiming is an investigation signal, not proof of fraud.")

    # Key Insight Banner
    top_reason = reasons.iloc[0]["Reason"] if len(reasons) else "No refunds in scope"
    top_reason_share = reasons.iloc[0]["count"] / reasons["count"].sum() * 100 if len(reasons) else 0.0
    busiest_month = m.loc[m["orders"].idxmax(), "Order_Date"].strftime("%b %Y")
    n_high_tier = int((suspects["Risk_Tier"] == "High").sum()) if len(suspects) else 0
    refund_amount = orders["Refund_Amount"].sum()
    flagged_exposure = suspects["Total_Refund_Amount"].sum()
    exposure_share = flagged_exposure / refund_amount * 100 if refund_amount else 0

    st.markdown(f"""
    <div class="insight-banner">
      <div class="insight-label">Financial impact &amp; actions — computed from the current scope</div>
      <p class="insight-text">Flagged customers ({len(suspects):,} accounts) hold <b>{exposure_share:.1f}%</b> of total refund exposure. The most common refund reason is "{top_reason}" ({top_reason_share:.1f}% of refunds); busiest month: <b>{busiest_month}</b>.</p>
      <p class="insight-action"><b>Investigate next:</b> open the Customer Risk Review page and start with the High tier ({n_high_tier} accounts) — each carries the strongest evidence.</p>
    </div>
    """, unsafe_allow_html=True)

    render_chart_card("Monthly order volume vs refund rate (observed data)", fig_trend, description="Monthly bars show order volume; line shows refund rate. Partial months (Feb, Apr) noted.", insight="Refund rate spikes indicate periods needing investigation focus.")

    render_footer()


# ─── Page 2: Refund Analysis ───
def page_refunds(orders, suspects, all_orders):
    refunds = orders[orders["Refund_Requested"] == True].copy()

    total = float(orders["Refund_Amount"].sum())
    cust = orders.groupby("Customer_ID")["Refund_Amount"].sum().sort_values(ascending=False)
    n = len(cust)
    cum = (cust.cumsum() / total * 100).values
    x = np.arange(1, n + 1) / n * 100
    k50 = int(np.searchsorted(cum, 50) + 1)
    k80 = int(np.searchsorted(cum, 80) + 1)
    k10 = max(1, int(np.ceil(n * 0.10)))

    st.subheader("Refund concentration at a glance")
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Top 10% customers", f"{cum[k10 - 1]:.1f}%", "of total refund value")
    with c2: st.metric("50% of refund value", f"top {k50} customers", f"of {n:,}")
    with c3: st.metric("80% of refund value", f"top {k80} customers", f"of {n:,}")
    with c4: st.metric("Total refund value", f"₹{total:,.0f}", f"{n:,} customers")

    st.subheader("Where the refund money concentrates")

    # Pareto Curve
    x_vals, cum_vals, n_cust, total_val, k50, k80, top10_share = concentration_curve(orders)
    fig_conc = px.area(x=x_vals, y=cum_vals, title="Refund value concentration (Pareto / Lorenz)")
    fig_conc.add_trace(go.Scatter(x=[0, 100], y=[0, 100], mode="lines", line=dict(color="#64748B", width=1, dash="dash"), name="Perfect equality"))
    fig_conc.add_annotation(x=k50, y=50, text=f"50% at top {k50}%", showarrow=True, arrowhead=2, ax=0, ay=-30, font=dict(color="#D97706", size=11))
    fig_conc.add_annotation(x=k80, y=80, text=f"80% at top {k80}%", showarrow=True, arrowhead=2, ax=0, ay=-30, font=dict(color="#DC2626", size=11))
    fig_conc.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), xaxis_title="Top % of customers", yaxis_title="Cumulative % of refund value")
    render_chart_card("Refund value concentration (Pareto / Lorenz)", fig_conc, description="X-axis: top % of customers. Y-axis: cumulative % of refund value. Diagonal = perfect equality.", insight=f"Top {k10}% of customers drive {cum[k10 - 1]:.1f}% of refund value.")

    # Refund amount distribution
    left, right = st.columns(2)
    with left:
        fig = px.histogram(orders, x="Refund_Amount", nbins=50, title="Refund amount distribution", labels={"Refund_Amount": "Refund amount (₹)", "count": "Frequency"})
        fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")))
        render_chart_card("Refund amount distribution", fig, description="Distribution of individual refund amounts.", insight="Most refunds are small; heavy tail indicates high-value outliers.")
    with right:
        reasons = orders[orders["Refund_Requested"] == True]["Refund_Reason"].value_counts().rename_axis("Reason").reset_index(name="count")
        if reasons.empty:
            st.caption("No refunds in scope.")
        else:
            fig = px.bar(reasons, y="Reason", x="count", orientation="h", title="Refund reasons, ranked")
            fig.update_traces(marker_color="#7C3AED", text=reasons["count"], textposition="inside", insidetextanchor="end", textfont=dict(color="white", size=12))
            fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")))
            render_chart_card("Refund reasons, ranked", fig, insight="Top reason drives majority of refunds.")

    # Volume band analysis
    st.subheader("Volume-band context")
    rates = band_refund_rates(orders)
    fig = px.bar(rates, x="Volume_Band", y="refund_rate", title="Refund rate by volume band", text="refund_rate", hover_data=["orders", "refunds"])
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", marker_color="#1E40AF")
    fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), yaxis_title="Refund rate (%)")
    render_chart_card("Refund rate by volume band", fig, description="Refund rate = refunded orders ÷ total orders in each band.", insight="Refund rate is relatively flat across volume bands — no single band dominates risk.")

    st.subheader("Volume band detail")
    st.dataframe(rates.style.format({"orders": "{:,}", "refunds": "{:,}", "refund_rate": "{:.1f}%"}), use_container_width=True, hide_index=True)

    # City analysis
    city = orders.groupby("City").agg(orders=("ID", "count"), refunds=("Refund_Requested", "sum")).reset_index()
    city["refund_rate"] = (city["refunds"] / city["orders"] * 100).round(2)
    city = city.sort_values("orders", ascending=False)
    fig = px.bar(city, x="City", y="orders", color="refund_rate", color_continuous_scale=["#1E3A8A", "#1E40AF", "#FCA5A5"], title="Orders by city type (colour = refund rate)", text="orders", hover_data=["refunds", "refund_rate"])
    fig.update_traces(textposition="outside", marker_line_width=0)
    fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), yaxis_title="Orders")
    fig.update_coloraxes(colorbar_title="Refund rate (%)")
    render_chart_card("Orders by city type", fig, description="Bar height = total orders. Color = refund rate.", insight="Volume and refund rate vary by city tier.")

    # Cohort analysis — refund rate by order month
    st.subheader("Cohort analysis — refund rate by order month")
    cohort = (
        orders.assign(Month=orders["Order_Date"].dt.to_period("M").dt.to_timestamp())
        .groupby("Month")
        .agg(orders=("ID", "count"), refunds=("Refund_Requested", "sum"))
        .reset_index()
    )
    cohort["refund_rate"] = (cohort["refunds"] / cohort["orders"] * 100).round(2)
    fig_cohort = px.line(cohort, x="Month", y="refund_rate", markers=True,
                         title="Refund rate by order month", labels={"refund_rate": "Refund rate (%)", "Month": "Order month"})
    fig_cohort.update_traces(line_color="#58A6FF", line_width=3, marker=dict(size=8, color="#58A6FF"))
    fig_cohort.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), yaxis_title="Refund rate (%)")
    _cohort_insight = (f"Highest refund rate month: {cohort.loc[cohort['refund_rate'].idxmax(), 'Month'].strftime('%b %Y')} at {cohort['refund_rate'].max():.1f}%."
                       if len(cohort) else "No cohort data in scope.")
    render_chart_card("Cohort: refund rate by order month", fig_cohort,
        description="Refund rate per order-month cohort. Spikes indicate periods needing investigation focus.",
        insight=_cohort_insight)

    # City × Volume-band heatmap — volume bands use full-history order counts,
    # matching the global band filter contract (not filtered-scope counts).
    # City is taken from the current city-filtered scope so multi-city customers
    # are counted under the city they ordered in, not the first historical city.
    st.subheader("City × Volume-band heatmap")
    cust_bands = (
        all_orders.groupby("Customer_ID")
        .agg(Total_Orders=("ID", "count"))
        .reset_index()
    )
    cust_bands["Volume_Band"] = cust_bands["Total_Orders"].apply(volume_band)
    # Current-scope city per customer (orders is already city-filtered).
    scope_city = (
        orders.groupby("Customer_ID")["City"]
        .agg(lambda s: s.mode().iloc[0] if len(s.mode()) else s.iloc[0])
        .rename("City")
        .reset_index()
    )
    cust_bands = cust_bands.merge(scope_city, on="Customer_ID", how="inner")
    heat = (
        cust_bands.groupby(["City", "Volume_Band"])
        .agg(customers=("Customer_ID", "nunique"))
        .reset_index()
    )
    heat_pivot = heat.pivot(index="City", columns="Volume_Band", values="customers").fillna(0)
    heat_pivot = heat_pivot.reindex(columns=BAND_LABELS, fill_value=0)
    fig_heat = px.imshow(heat_pivot,
                         title="Customers by city × volume band",
                         color_continuous_scale="Blues",
                         text_auto=True,
                         aspect="auto")
    fig_heat.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), xaxis_title="Volume band", yaxis_title="City type")
    render_chart_card("Heatmap: customers by city × volume band", fig_heat,
        description="Count of customers at each city × volume-band intersection.",
        insight="Shows where high-volume customers concentrate by city tier.")

    render_footer()


# ─── Page 3: Customer Risk Review ───
def page_risk_review(all_suspects: pd.DataFrame, filtered: pd.DataFrame):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Flagged customers", len(filtered))
    c2.metric("Refund exposure", f"₹{filtered['Total_Refund_Amount'].sum():,.0f}")
    c3.metric("Avg review priority score", f"{filtered['Fraud_Risk_Score'].mean():.1f}" if len(filtered) else "—")
    c4.metric("High risk tier", int((filtered["Risk_Tier"] == "High").sum()))

    # Explain a flag — first thing a reviewer needs: why this customer?
    st.subheader("Explain a flag")
    customer_options = filtered["Customer_ID"].tolist()
    if customer_options:
        chosen = st.selectbox("Select a customer", customer_options, key="inv_customer")
        row = filtered[filtered["Customer_ID"] == chosen].iloc[0]
        st.write(f"**{chosen}** — Review Priority Score **{row['Fraud_Risk_Score']}** ({row['Risk_Tier']})")
        signals = [
            ("Refund rate", row["Refund_Rate"], f"{row['Refund_Rate']:.1f}%", 0.40),
            ("Reason repetition", row["Reason_Repetition_Rate"], f"{row['Reason_Repetition_Rate']:.0f}% same reason", 0.30),
            ("Refund velocity", row["Refunds_Per_Day"], f"{row['Refunds_Per_Day']:.2f} refunds/day", 0.20),
            ("Reason length", row["Avg_Reason_Length"], f"{row['Avg_Reason_Length']:.0f} chars avg", 0.10),
        ]
        pop = all_suspects
        meters = ""
        for name, value, text, weight in signals:
            col_name = {"Refund rate": "Refund_Rate", "Reason repetition": "Reason_Repetition_Rate",
                        "Refund velocity": "Refunds_Per_Day", "Reason length": "Avg_Reason_Length"}[name]
            p95 = float(pop[col_name].quantile(0.95)) if len(pop) else 0.0
            pct = min(100.0, (value / p95 * 100)) if p95 > 0 else 0.0
            over = value >= p95 and p95 > 0
            fill = "over" if over else ""
            note = (f"≥ P95 of flagged ({p95:.1f}) — extreme" if over else f"P95 of flagged: {p95:.1f}")
            meters += (
                f'<div style="margin:10px 0;">'
                f'<div style="display:flex;justify-content:space-between;font-size:11.5px;color:var(--color-text-secondary);margin-bottom:4px;">'
                f'<span>{name} <span style="color:var(--color-text-muted);">· weight {weight:.0%}</span></span>'
                f'<b>{text}</b></div>'
                f'<div style="height:7px;border-radius:999px;background:var(--color-border);overflow:hidden;">'
                f'<div class="meter-fill {fill}" style="height:100%;border-radius:999px;background:var(--color-primary);'
                f'{"background:linear-gradient(90deg,var(--color-warning),var(--color-accent));" if over else ""} width:{pct:.0f}%"></div></div>'
                f'<div style="font-size:10px;color:var(--color-text-muted);margin-top:3px;font-variant-numeric:tabular-nums;">{note}</div>'
                f'</div>'
            )
        st.markdown(f'<div style="background:var(--color-surface);border:1px solid var(--color-border);border-radius:10px;padding:14px 16px;">{meters}</div>', unsafe_allow_html=True)
        st.caption(
            "Each bar shows how extreme one score factor is, compared to the 95th percentile "
            "of flagged customers in the current view (0% = at peer P95, 100% = at or above P95). "
            "The score is a simple weighted formula — full details in docs/risk_scoring_methodology.md."
        )
    else:
        st.info("No customers match the current filters.")

    st.subheader("Is the refund rate abnormal for the customer's order volume?")
    st.caption(
        "A flat 30% cutoff doesn't ask 'compared to what?' This section compares each "
        "flagged customer with others who order similar amounts. Above the normal range "
        "≠ fraudulent — it means unusual for their volume. Full analysis: reports/baseline_normalization.md"
    )
    try:
        import sys as _sys
        from pathlib import Path as _Path
        _sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "scripts"))
        from baseline_normalization import build_baselines
        _df = pd.read_csv(DATA_PATH)
        _cust, _bands = build_baselines(_df)
        _sus_ids = set(all_suspects["Customer_ID"])
        _cust["is_flagged"] = _cust["Customer_ID"].isin(_sus_ids)
        _flagged = _cust[_cust["is_flagged"]]
        _above = _flagged[_flagged["above_baseline"]]
        _below = _flagged[~_flagged["above_baseline"]]

        b1, b2, b3 = st.columns(3)
        b1.metric("Flagged above band baseline", f"{len(_above):,}",
                  f"{len(_above)/len(_flagged)*100:.0f}% of flagged")
        b2.metric("Flagged but within band norms", f"{len(_below):,}",
                  f"{len(_below)/len(_flagged)*100:.0f}% — review context, not an error label", delta_color="inverse")
        b3.metric("Above baseline (all customers)", f"{int(_cust['above_baseline'].sum()):,}")

        fig = go.Figure()
        for _, b in _bands.iterrows():
            fig.add_trace(go.Bar(x=[b["band"]], y=[b["p95"]], name=b["band"],
                marker_color="#58a6ff", text=f"P95: {b['p95']:.1f}%",
                textposition="outside", showlegend=False))
        fig.update_layout(**{**_plotly_layout(st.session_state.get("theme", "light")), "height": 320},
            xaxis_title="Order-volume band", yaxis_title="P95 refund rate (%)")
        st.plotly_chart(fig, use_container_width=True)
        st.caption(
            "Normal refund rate (95th percentile) by order volume — what counts as "
            "'unusual' changes a lot with order count. A 50% rate on 2 orders is normal; "
            "a 35% rate on 10 orders is unusual."
        )
    except Exception:
        st.info("Baseline normalization unavailable — run scripts/baseline_normalization.py")

    left, right = st.columns([1, 2])
    with left:
        rep = filtered.groupby("City")["Customer_ID"].count().sort_values(ascending=False).rename_axis("City").reset_index(name="flagged")
        if len(rep):
            fig = px.bar(rep.iloc[::-1], x="flagged", y="City", orientation="h",
                         title="Flagged customers by city type",
                         color_discrete_sequence=["#58a6ff"], text="flagged")
            fig.update_traces(textposition="outside", texttemplate="%{x:,.0f}", cliponaxis=False)
            fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), yaxis_title="", xaxis_title="Flagged customers")
            left.plotly_chart(fig, use_container_width=True)

    with right:
        top20 = filtered.head(20).iloc[::-1]
        if len(top20):
            fig = px.bar(top20, y="Customer_ID", x="Fraud_Risk_Score",
                         orientation="h", title="Top 20 by review priority score",
                         color="Risk_Tier", color_discrete_map={"Low": "#3fb950", "Medium": "#d29922", "High": "#f85149"},
                         hover_data=["Total_Orders", "Total_Refunds", "Refund_Rate"])
            fig.update_layout(**_plotly_layout(st.session_state.get("theme", "light")), yaxis_title="")
            right.plotly_chart(fig, use_container_width=True)

    # Investigation table
    st.subheader("Flagged customers — review list")
    if not len(filtered):
        st.info("No flagged customers match the current filters.")
    else:
        tbl = filtered[[
            "Customer_ID", "City", "Risk_Tier", "Fraud_Risk_Score",
            "Total_Orders", "Total_Refunds", "Refund_Rate",
            "Reason_Repetition_Rate", "Total_Refund_Amount", "Last_Order_Date",
        ]].copy().rename(columns={"Fraud_Risk_Score": "Review Priority Score"})
        _status_map = {"High": "Investigate first", "Medium": "Watchlist", "Low": "Routine review"}
        tbl["Status"] = tbl["Risk_Tier"].map(_status_map)

        def _tier_badge(val):
            # Colorblind-safe: icon + text, not just color
            if val == "High":
                return "background: rgba(248, 81, 73,0.13); color: #f85149; font-weight: 700"
            if val == "Medium":
                return "background: rgba(210, 153, 34,0.12); color: #d29922; font-weight: 700"
            if val == "Low":
                return "background: rgba(63, 185, 80,0.12); color: #3fb950; font-weight: 700"
            if val == "Investigate first":
                return "background: rgba(248, 81, 73,0.13); color: #f85149; font-weight: 700"
            if val == "Watchlist":
                return "background: rgba(210, 153, 34,0.12); color: #d29922; font-weight: 700"
            if val == "Routine review":
                return "background: rgba(63, 185, 80,0.12); color: #3fb950; font-weight: 700"
            return "color: #9ca3af"

        styler = (
            tbl.style
            .map(_tier_badge, subset=["Risk_Tier"])
            .map(_tier_badge, subset=["Status"])
            .format({
                "Review Priority Score": "{:.1f}", "Refund_Rate": "{:.1f}%",
                "Reason_Repetition_Rate": "{:.0f}%", "Total_Refund_Amount": "₹{:,.0f}",
                "Last_Order_Date": lambda d: d.strftime("%d %b %Y"),
            })
        )
        st.dataframe(styler, use_container_width=True, hide_index=True)

        _csv = tbl.to_csv(index=False).encode("utf-8")
        st.download_button("⬇ Download investigation list (CSV)", _csv,
                           file_name="zomato_flagged_investigation_list.csv",
                           mime="text/csv", help="The current filtered scope — ready for the review workflow.")

    # AI Investigation — evidence-grounded customer analysis (promoted to first-class panel)
    st.subheader("🤖 AI Investigation — evidence-grounded customer analysis")
    st.caption(
        "Retrieve a customer's risk signals, refund history and volume-band comparison. "
        "The numeric evidence is computed by deterministic tools; optional AI narration is not validated and needs human review. "
        "A flag is not a fraud determination."
    )

    # Auto-investigate top customer button
    c_auto, c_manual = st.columns([2, 1])
    with c_auto:
        auto_clicked = st.button("🔍 Auto-investigate top customer", key="ai_auto_investigate",
                     help="Runs the full evidence package on the highest-priority flagged customer in the current scope.",
                     disabled=not len(filtered))
        if auto_clicked:
            _top = filtered.sort_values("Fraud_Risk_Score", ascending=False).iloc[0]
            st.session_state["ai_inv_customer"] = _top["Customer_ID"]
            st.session_state["ai_run_customer"] = _top["Customer_ID"]
            st.session_state["ai_run_customer_pending"] = True
    with c_manual:
        st.caption("Pick any customer below, or auto-investigate the top priority case.")

    inv_customer = st.selectbox(
        "Select customer to investigate",
        filtered["Customer_ID"].tolist() if len(filtered) else [],
        key="ai_inv_customer",
        index=0 if (len(filtered) and "ai_inv_customer" not in st.session_state) else None,
    )

    # Determine which customer to run: manual select or auto-investigate
    run_customer = st.session_state.get("ai_run_customer") or inv_customer
    if st.session_state.get("ai_run_customer"):
        st.session_state.pop("ai_run_customer", None)

    # Cooldown to prevent API hammering
    cooldown_key = "ai_inv_cooldown"
    cooldown_seconds = 3
    last_run = st.session_state.get(cooldown_key, 0)
    import time as _time
    can_run = (_time.time() - last_run) >= cooldown_seconds

    run_button_clicked = st.button("Run AI Investigation", key="ai_inv_run", disabled=not can_run or not run_customer)

    should_investigate = bool(run_customer) and (run_button_clicked or st.session_state.get("ai_run_customer_pending", False))
    if should_investigate:
        st.session_state["ai_run_customer_pending"] = False

    if should_investigate and can_run and run_customer:
        st.session_state[cooldown_key] = _time.time()
        try:
            try:
                from ai_investigator import investigate_with_llm
            except ImportError:
                from dashboard.ai_investigator import investigate_with_llm
            with st.spinner("Analyzing customer evidence..."):
                result = investigate_with_llm(run_customer)
            if not result.get("ok"):
                st.error(result.get("error", "Investigation failed."))
            else:
                ev = result["evidence"]
                e1, e2, e3 = st.columns(3)
                with e1:
                    st.markdown(f"**Review Priority Score:** {ev['risk']['risk_score']}")
                    st.markdown(f"**Tier:** {ev['risk']['risk_tier']}")
                    st.markdown(f"**Refund Rate:** {ev['risk']['refund_rate_pct']}%")
                with e2:
                    st.markdown(f"**Refunds:** {ev['history']['refund_count']}")
                    st.markdown(f"**Top Reason:** {ev['history'].get('most_repeated_reason', 'N/A')}")
                    st.markdown(f"**Total Exposure:** ₹{ev['history']['total_refund_amount']:,.0f}")
                with e3:
                    st.markdown(f"**Volume Band:** {ev['baseline']['volume_band']}")
                    st.markdown(f"**Above Baseline:** {'Yes' if ev['baseline']['above_baseline'] else 'No'}")
                    st.markdown(f"**Band P95:** {ev['baseline']['band_p95_threshold']}%")

                explanation = result.get("explanation")
                if explanation:
                    st.markdown("#### AI Investigation Summary")
                    st.markdown(explanation)
                else:
                    if result.get("llm_error"):
                        st.warning("Optional AI narration unavailable; deterministic evidence remains available.")
                    if result.get("note"):
                        st.info("No AI key set — showing the raw numbers only. "
                               "Set OPENAI_API_KEY or GOOGLE_API_KEY to get the AI-written summary.")
                    st.markdown("#### The raw numbers behind this")
                    st.json(ev["risk"], expanded=False)
                    st.json(ev["history"], expanded=False)
                    st.json(ev["baseline"], expanded=False)
        except ImportError:
            st.info("AI investigation module not available.")
        except Exception:
            st.error("Investigation could not complete. Review the data and try again.")
    elif should_investigate and not can_run:
        st.info("Cooldown in effect — please wait a moment before running another investigation.")


def page_operations(filtered: pd.DataFrame, city_subset=None, band_subset=None, risk_tiers=None):
    # Delivery-condition charts were removed: refunds in this dataset are generated
    # independently of delivery conditions, so those charts carried no signal here.
    st.subheader("Review queue & capacity")
    st.caption("Select cases from the filtered eligible queue. Customer scores and exposures use full source history; date filtering is on last order.")

    try:
        import json
        from decision_engine import plan_reviews
    except ImportError:
        from dashboard.decision_engine import plan_reviews

    filter_context = {"city_types": city_subset or None, "customer_volume_bands": band_subset or None,
                      "risk_tiers": risk_tiers, "last_order_date_range": None}
    scope_id = hashlib.sha256(json.dumps(filter_context, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    if st.session_state.get("refund_decision_scope") != scope_id:
        st.session_state["refund_decision_scope"] = scope_id
        st.session_state.pop("refund_decision_record", None)
        st.session_state.pop("refund_decision_queue", None)

    try:
        scope, _ = plan_reviews(filtered, capacity=0, review_cost=0, recoverable_fraction=0, filter_context=filter_context)
    except ValueError as error:
        st.warning("Decision planning is blocked: " + str(error))
        return

    st.metric("Eligible customers in queue", len(filtered))

    with st.form("refund_decision_form"):
        c1, c2, c3 = st.columns(3)
        capacity = c1.number_input("Investigation capacity (customers)", min_value=0, max_value=1000000, value=50, step=1, key="dec_capacity")
        review_cost = c2.number_input("Assumed review cost per customer (₹)", min_value=0.0, max_value=10000000.0, value=250.0, step=50.0, key="dec_cost")
        recovery_pct = c3.number_input("Assumed recoverable exposure (%)", min_value=0.0, max_value=100.0, value=10.0, step=1.0, key="dec_recovery")
        action = st.text_input("Proposed action", value="Review cases with human oversight", max_chars=500, key="dec_action")
        metric = st.text_input("Follow-up KPI", value="Verified review outcomes and customer friction", max_chars=500, key="dec_metric")
        follow_up = st.text_input("Validation plan", value="Compare reviewed outcomes with a documented baseline", max_chars=500, key="dec_follow")
        status = st.selectbox("Decision status", ["proposed", "approved", "deferred"], key="dec_status")
        observed = st.text_input("Optional observed follow-up note (user-entered, unverified)", max_chars=500, key="dec_observed")
        submit = st.form_submit_button("Build review decision", type="primary")

    if submit:
        try:
            record, queue = plan_reviews(filtered, capacity, review_cost, recovery_pct / 100,
                                          action=action, success_metric=metric, follow_up=follow_up,
                                          observed_note=observed, status=status, filter_context=filter_context)
            st.session_state["refund_decision_record"] = record
            st.session_state["refund_decision_queue"] = queue
        except ValueError as error:
            st.session_state.pop("refund_decision_record", None)
            st.session_state.pop("refund_decision_queue", None)
            st.error(str(error))

    record = st.session_state.get("refund_decision_record")
    if record:
        st.caption("Snapshot reflects the submitted assumptions. Changing the filtered queue clears it. User-entered follow-up is unverified.")
        c1, c2 = st.columns(2)
        c1.metric("Selected for review", record['scope']['selected_customers'])
        c2.metric("Selected exposure", f"₹{record['evidence']['selected_historical_exposure_inr']:,.2f}")
        st.caption("Selected queue count, refund count and historical exposure: SQLite/pandas reconciliation PASS. Assumed recovery and costs are not validated by that check.")
        scenarios = pd.DataFrame([{'scenario': name, **record['scenarios'][name]} for name in ('low', 'base', 'high')])
        st.dataframe(scenarios, hide_index=True, use_container_width=True)
        threshold = record['scenarios']['break_even_recovery_fraction']
        st.caption("Break-even assumed recoverable share: " + (f"{threshold:.1%}" if threshold is not None else "not available: selected exposure is zero"))
        st.dataframe(st.session_state["refund_decision_queue"], hide_index=True, use_container_width=True)
        b1, b2 = st.columns(2)
        b1.download_button("⬇ Download decision record (JSON)", json.dumps(record, indent=2, allow_nan=False).encode('utf-8'),
                           f"refund_decision_{record['scope']['scope_id'][:8]}.json", "application/json", key="dec_download_record")
        b2.download_button("⬇ Download review queue (CSV)", st.session_state["refund_decision_queue"].to_csv(index=False).encode('utf-8'),
                           f"refund_queue_{record['scope']['scope_id'][:8]}.csv", "text/csv", key="dec_download_queue")
        st.caption("The JSON is an aggregate snapshot; the queue CSV includes synthetic customer IDs. Use no sensitive notes. Neither file is server-side case management.")

        # Decision History
        render_history("refund_risk", record, "refund")

    # Deterministic Copilot
    filter_context_copilot = {"city_types": city_subset or None, "customer_volume_bands": band_subset or None,
                      "risk_tiers": risk_tiers, "last_order_date_range": None}
    scope_id_copilot = hashlib.sha256(json.dumps(filter_context_copilot, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    if st.session_state.get("refund_copilot_scope") != scope_id_copilot:
        st.session_state["refund_copilot_scope"] = scope_id_copilot
        st.session_state.pop("refund_copilot_answer", None)

    with st.expander("🤖 Ask the queue (deterministic)", expanded=False):
        st.caption("Try: 'How many flagged customers?' or 'What is the refund rate for CUST07704?' One supported metric at a time; no LLM or external provider is used.")
        with st.form("refund_copilot_form"):
            question = st.text_input("Queue question", max_chars=300, key="refund_copilot_question")
            asked = st.form_submit_button("Calculate queue answer")
        if asked:
            try:
                try:
                    from decision_copilot import ask
                except ImportError:
                    from dashboard.decision_copilot import ask
                st.session_state["refund_copilot_answer"] = ask(filtered, question)
            except Exception:
                st.session_state["refund_copilot_answer"] = {"ok": False, "text": "Could not answer. Try a simpler question."}
        answer = st.session_state.get("refund_copilot_answer")
        if answer:
            if answer['ok']:
                st.success(f"{answer['value']:,.2f} {answer['unit']}")
                st.caption(f"Formula: {answer['formula']} · Scope: {answer['scope_customers']} customers · Sources: {', '.join(answer['source_columns'])} · SQLite/pandas queue check: {answer['reconciliation']}.")
                st.caption(answer['warnings'][0])
            else:
                st.info(answer['text'])

    # Decision History (use unique prefix per scope to avoid duplicate keys on rerun)
    if record:
        scope_id = record['scope']['scope_id'][:8]
        render_history("refund_risk", record, f"refund_{scope_id}")


# ─── Main ───
def page_methodology(orders, suspects):
    st.header("Data & Methodology")
    st.caption("Transparent documentation of data sources, analytical methods, validation, and limitations.")

    st.subheader("Data provenance")
    st.markdown("""
    | Component | Source | Description |
    |-----------|--------|-------------|
    | **Delivery orders** | Public Kaggle dataset (Zomato delivery data) | 45,584 orders, Jan–Apr 2022, 9,895 customers, 150 products |
    | **Refund layer** | **Synthetic** — generated for this case study | 3,596 refund requests (7.9%), ₹9.74L total, planted risk labels |
    | **Risk labels** | **Planted** — ground truth for validation | 298 High, 1,500 Medium, 8,097 Low risk customers |
    | **City types** | Public dataset | Semi-Urban, Urban, Metropolitan |
    """)
    st.caption("**Key point**: The delivery data is public. The refund events and risk labels are synthetic, generated specifically for this portfolio case study. This is disclosed throughout the application.")

    st.subheader("Data coverage")
    period_label = f"{orders['Order_Date'].min().strftime('%b %d, %Y')} – {orders['Order_Date'].max().strftime('%b %d, %Y')}"
    n_orders = len(orders)
    n_customers = orders["Customer_ID"].nunique()
    n_products = orders["Product_ID"].nunique() if "Product_ID" in orders.columns else "N/A"
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Orders", f"{n_orders:,}")
    with c2: st.metric("Customers", f"{n_customers:,}")
    with c3:
        st.metric("Products", f"{n_products:,}" if isinstance(n_products, (int, float)) else str(n_products))
    with c4: st.metric("Period", period_label)
    st.caption("**Note**: February starts on the 11th and April ends on the 6th, so the first and last months cover partial calendar periods. Month-over-month comparisons are suppressed for partial periods.")

    st.subheader("Data quality")
    quality_rows = [("Missing values", orders.isna().sum().sum(), "0 expected"), ("Duplicate order IDs", orders["ID"].duplicated().sum(), "0 expected"), ("Invalid refund amounts", (orders["Refund_Amount"] < 0).sum(), "0 expected"), ("Orders with refunds", orders["Refund_Requested"].sum(), f"{orders['Refund_Requested'].mean()*100:.1f}%"), ("Unique customers", orders["Customer_ID"].nunique(), "9,895")]
    st.dataframe(pd.DataFrame(quality_rows, columns=["Check", "Count", "Expected"]), use_container_width=True, hide_index=True)

    st.subheader("KPI definitions")
    try:
        from kpi_engine import load_metric_definitions
        from pathlib import Path
        metric_defs = load_metric_definitions(str(Path(__file__).resolve().parents[1] / "data" / "metrics.json"))
        if metric_defs:
            for key, m in metric_defs["metrics"].items():
                with st.expander(f"{key.replace('_', ' ').title()}"):
                    st.markdown(f"**Definition**: {m['definition']}")
                    if "formula" in m: st.markdown(f"**Formula**: `{m['formula']}`")
                    if "unit" in m: st.markdown(f"**Unit**: {m['unit']}")
                    if "caveats" in m: st.markdown(f"**Caveats**: {m['caveats']}")
    except Exception:
        st.info("Metric definitions loaded from `data/metrics.json`.")

    st.subheader("Risk scoring methodology")
    st.markdown("""
    The review priority score is a **simple weighted formula** applied only to customers who meet the eligibility criteria:

    **Eligibility**: ≥5 orders AND refund rate > 30%

    **Score Formula**:
    ```
    Score = 0.40 × Refund_Rate_Normalized
          + 0.30 × Reason_Repetition_Normalized
          + 0.20 × Refunds_Per_Day_Normalized
          + 0.10 × Avg_Reason_Length_Normalized
    ```

    Each signal is normalized to 0–100 using MinMaxScaler across the flagged pool, then weighted and summed. The result is a 0–100 priority score.

    **Risk Tiers**:
    - **High**: Score > 70 — Strongest evidence for review
    - **Medium**: Score 41–70 — Moderate evidence
    - **Low**: Score ≤ 40 — Weakest evidence, still flagged for review

    **Critical disclaimers**:
    - This is a **review prioritization score**, not a probability of fraud
    - A high score means **investigate first**, not **guilty**
    - The score is **rule-based**, not a trained ML model
    - **No confirmed fraud labels exist** in this synthetic dataset
    """)

    st.subheader("Validation evidence")
    st.markdown("""
    The scoring system is validated against **planted ground-truth labels** (synthetic, disclosed):

    | Metric | Value | Interpretation |
    |--------|-------|----------------|
    | **High-tier precision** | 100% | All High-tier accounts are planted High-risk |
    | **High-tier recall** | <10% | Most planted High-risk fall outside High tier (coverage gap) |
    | **Below-baseline false positives** | 113 / 279 (40.5%) | Flagged accounts whose refund rate is below their volume-band P95 |

    **Interpretation**: The High tier is precise but has low coverage. The Medium tier captures more true risk but includes false positives. The rule-based approach intentionally prioritizes precision over recall for operational review.
    """)

    st.subheader("Alert economics assumptions")
    st.markdown("""
    The Review Operations page models economic value under these assumptions:

    | Parameter | Value | Source |
    |-----------|-------|--------|
    | **Contact cost per account** | ₹250 | Industry benchmark (call center + analyst time) |
    | **Recovery conversion rate** | 20% | Conservative estimate (1 in 5 contacted accounts recovers value) |
    | **Gross margin on recovered value** | 54% | Derived from dataset COGS ratio |
    | **Contact cost per High-tier account** | ₹250 | Same as base |
    | **Recovery per High-tier account** | ₹772.55 | Mean historical spend × churn probability |

    **Modelled outcomes** (from `alert_economics.json`):
    - **High only**: 8 alerts, 100% precision, ₹8,273 net
    - **High + Medium**: 115 alerts, 87.8% precision, ₹92,125 net
    - **All tiers**: 279 alerts, 46.9% precision, ₹65,006 net

    **Key insight**: The High tier is operationally efficient (high precision, low volume). Adding Medium increases total value but with diminishing precision.
    """)

    st.subheader("Data, validation and methodology")
    st.markdown("""
    1. **Synthetic refund layer** — Refund events and risk labels are generated for this case study. Results do not represent real Zomato fraud patterns.

    2. **Partial calendar periods** — February starts on the 11th, April ends on the 6th. Month-over-month comparisons are suppressed for partial months.

    3. **No confirmed fraud labels** — The "High/Medium/Low" tiers reflect review priority based on a rule-based score, not confirmed fraud outcomes.

    4. **Rule-based scoring** — The score uses a simple weighted formula, not a trained machine learning model. It has not been validated on real fraud data.

    5. **Weather/traffic/festival segments removed** — Refunds were generated independently of delivery conditions, so those segments were excluded from the core analysis.

    6. **Planted labels for validation only** — Ground-truth labels exist only for validation of the scoring system, not for training.

    7. **No external data** — No weather, traffic, or festival data was used in the core model.

    8. **Portfolio project** — This is an independent portfolio case study, not an internal Zomato system. Not affiliated with Zomato.
    """)

    st.subheader("Technology stack")
    st.markdown("""
    | Layer | Technology |
    |-------|------------|
    | **Data processing** | Python, Pandas, NumPy |
    | **Analytics** | Scikit-learn, Statsmodels, SciPy |
    | **Dashboard** | Streamlit, Plotly |
    | **Validation** | Pytest (222 tests) |
    | **Deployment** | Streamlit Community Cloud |
    | **CI/CD** | GitHub Actions (pytest, lint, security scan) |
    | **Version control** | Git, GitHub |
    """)

    st.subheader("Reproducibility")
    st.markdown("""
    All analytical results are reproducible:

    1. **Data generation**: Run `python data/raw/generate_data.py` (seeded, deterministic)
    2. **Pipeline**: Run `python run_pipeline.py` (produces all reports)
    3. **Validation**: Run `python scripts/validate_risk_score.py` (checks against planted labels)
    4. **Tests**: Run `pytest -q` (222 tests, all passing)
    5. **Dashboard**: Run `streamlit run dashboard/app.py`

    All random seeds are fixed. The synthetic data is deterministically generated from a seed.
    """)

    render_footer()


if __name__ == "__main__":
    main()