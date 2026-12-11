"""FoodTrust Design Tokens — Single Source of Truth

Light Enterprise theme: clean, professional, accessible.
All components import from here. CSS variables mirror these in ui/css/variables.css.
"""

from __future__ import annotations

# ─── Color System ───

# Light Theme (Primary) - From UI/UX Pro Max Design System
COLOR_BG = "#F8FAFC"
COLOR_SURFACE = "#FFFFFF"
COLOR_SURFACE_HOVER = "#F1F5F9"
COLOR_BORDER = "#DBEAFE"
COLOR_BORDER_STRONG = "#BFDBFE"

COLOR_TEXT_PRIMARY = "#1E3A8A"
COLOR_TEXT_SECONDARY = "#334155"
COLOR_TEXT_MUTED = "#64748B"
COLOR_TEXT_INVERSE = "#FFFFFF"

# Semantic Accents - Blue data + amber highlights
COLOR_PRIMARY = "#1E40AF"
COLOR_PRIMARY_HOVER = "#1E3A8A"
COLOR_ACCENT = "#D97706"      # Amber for CTAs, highlights
COLOR_ACCENT_SOFT = "#FEF3C7"
COLOR_WARNING = "#D97706"     # Amber for warnings
COLOR_WARNING_SOFT = "#FEF3C7"
COLOR_SUCCESS = "#059669"     # Emerald for success
COLOR_SUCCESS_SOFT = "#D1FAE5"
COLOR_INFO = "#0891B2"        # Cyan for info
COLOR_INFO_SOFT = "#CFFAFE"

# Tier Mapping
TIER_COLORS = {
    "High": {"text": "#DC2626", "bg": "#FEF2F2", "border": "#FECACA"},
    "Medium": {"text": "#D97706", "bg": "#FEF3C7", "border": "#FDE68A"},
    "Low": {"text": "#059669", "bg": "#D1FAE5", "border": "#BBF7D0"},
}

# Dark Theme (future)
DARK_COLOR_BG = "#0D1117"
DARK_COLOR_SURFACE = "#161B22"
DARK_COLOR_BORDER = "#30363D"
DARK_COLOR_TEXT_PRIMARY = "#E6EDF3"
DARK_COLOR_PRIMARY = "#58A6FF"
DARK_COLOR_ACCENT = "#F85149"
DARK_COLOR_WARNING = "#D29922"
DARK_COLOR_SUCCESS = "#3FB950"

# ─── Typography ───
FONT_STACK = "'Inter', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif"

TEXT_DISPLAY = {"size": "32px", "weight": 800, "line_height": 1.15}
TEXT_H1 = {"size": "24px", "weight": 800, "line_height": 1.2}
TEXT_H2 = {"size": "20px", "weight": 700, "line_height": 1.25}
TEXT_H3 = {"size": "16px", "weight": 600, "line_height": 1.35}
TEXT_BODY_LG = {"size": "16px", "weight": 400, "line_height": 1.5}
TEXT_BODY = {"size": "14px", "weight": 400, "line_height": 1.5}
TEXT_BODY_SM = {"size": "13px", "weight": 400, "line_height": 1.5}
TEXT_CAPTION = {"size": "12px", "weight": 400, "line_height": 1.4}
TEXT_LABEL = {"size": "11px", "weight": 600, "line_height": 1.4}
TEXT_MICRO = {"size": "10px", "weight": 700, "line_height": 1.3}

# ─── Spacing ───
SPACE_1 = "4px"
SPACE_2 = "8px"
SPACE_3 = "12px"
SPACE_4 = "16px"
SPACE_5 = "24px"
SPACE_6 = "32px"
SPACE_7 = "48px"
SPACE_8 = "64px"

# ─── Border Radius ───
RADIUS_NONE = "0"
RADIUS_SM = "4px"
RADIUS_MD = "8px"
RADIUS_LG = "12px"
RADIUS_XL = "16px"
RADIUS_FULL = "9999px"

# ─── Shadows ───
SHADOW_NONE = "none"
SHADOW_SM = "0 1px 2px rgba(0,0,0,0.04)"
SHADOW_MD = "0 4px 12px rgba(0,0,0,0.08)"
SHADOW_LG = "0 8px 24px rgba(0,0,0,0.12)"
SHADOW_FOCUS = "0 0 0 3px rgba(47, 129, 247, 0.3)"

# ─── Motion ───
MOTION_FAST = "150ms ease-out"
MOTION_BASE = "250ms ease-out"
MOTION_SLOW = "350ms ease-out"
MOTION_EASING = "cubic-bezier(0.4, 0, 0.2, 1)"

# ─── Breakpoints ───
BREAKPOINT_XL = "1280px"
BREAKPOINT_LG = "1024px"
BREAKPOINT_MD = "768px"
BREAKPOINT_SM = "640px"
BREAKPOINT_XS = "480px"

# ─── Chart Colorway ───
CHART_COLORWAY = [
    COLOR_PRIMARY,      # #2F81F7
    COLOR_ACCENT,       # #E23744
    COLOR_WARNING,      # #D29922
    COLOR_SUCCESS,      # #3FB950
    COLOR_INFO,         # #0D9488
    "#A78BFA",          # violet
    "#EC4899",          # pink
    "#F59E0B",          # amber
]

CHART_TIER_MAP = {
    "High": COLOR_ACCENT,
    "Medium": COLOR_WARNING,
    "Low": COLOR_SUCCESS,
}

PLOTLY_THEME = dict(
    template="plotly_white",
    height=360,
    margin=dict(l=56, r=32, t=62, b=52),
    title_font=dict(size=15, color="#1E3A8A", family="'Fira Code', 'Fira Sans', system-ui, sans-serif"),
    font=dict(family="'Fira Code', 'Fira Sans', system-ui, sans-serif", size=12, color="#334155"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hoverlabel=dict(bgcolor="#FFFFFF", font_size=12, font_color="#1E3A8A", bordercolor="#DBEAFE", font_family="'Fira Code', system-ui, sans-serif"),
    hovermode="closest",
    xaxis=dict(gridcolor="#DBEAFE", zerolinecolor="#DBEAFE", showgrid=True, title_font=dict(color="#334155"), tickfont=dict(color="#334155", size=11), automargin=True),
    yaxis=dict(gridcolor="#DBEAFE", zerolinecolor="#DBEAFE", showgrid=True, title_font=dict(color="#334155"), tickfont=dict(color="#334155", size=11), automargin=True),
    legend=dict(bgcolor="rgba(255,255,255,0.95)", bordercolor="#DBEAFE", borderwidth=1, font=dict(color="#334155", size=11)),
    colorway=[COLOR_PRIMARY, COLOR_ACCENT, COLOR_WARNING, COLOR_SUCCESS, COLOR_INFO, "#7C3AED", "#EC4899", "#F59E0B"],
    color_discrete_map={"High": COLOR_ACCENT, "Medium": COLOR_WARNING, "Low": COLOR_SUCCESS},
)

# ─── Volume Bands (from kpi_engine) ───
BAND_LABELS = ["1-2 orders", "3-5 orders", "6-10 orders", "11-20 orders", "21+ orders"]

# ─── Icons (emoji for now, replace with SVG later) ───
ICON_LOGO = "FT"
ICON_ORDERS = "🛒"
ICON_REFUNDS = "↩"
ICON_RUPEE = "₹"
ICON_SHIELD = "🛡"
ICON_WARNING = "⚠"
ICON_CHART = "📊"
ICON_USER = "👤"
ICON_FILTER = "🔍"
ICON_EXPORT = "⬇"
ICON_SEARCH = "🔎"
ICON_CALENDAR = "📅"
ICON_TIER_HIGH = "●"
ICON_TIER_MED = "●"
ICON_TIER_LOW = "●"

# ─── Z-Index ───
Z_DROPDOWN = 100
Z_DRAWER = 200
Z_MODAL = 300
Z_TOAST = 400
Z_TOOLTIP = 500

# ─── Component Defaults ───
KPI_CARD_MIN_WIDTH = "180px"
CHART_HEIGHT = 360
CHART_HEIGHT_MOBILE = 280
TABLE_MAX_HEIGHT = 500
SIDEBAR_WIDTH = 280
HEADER_HEIGHT = 72