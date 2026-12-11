"""FoodTrust Streamlit Configuration
   Centralized config, theme, and CSS injection
"""

import streamlit as st
from pathlib import Path

# ─── Page Config ───
PAGE_CONFIG = {
    "page_title": "FoodTrust — Refund Risk & Marketplace Intelligence",
    "page_icon": "🍽️",
    "layout": "wide",
    "initial_sidebar_state": "expanded",
}

# ─── Theme Config (Streamlit native) ───
THEME_CONFIG = {
    "base": "light",
    "primaryColor": "#2F81F7",
    "backgroundColor": "#FAFAFA",
    "secondaryBackgroundColor": "#FFFFFF",
    "textColor": "#1A1A2E",
    "font": "sans serif",
}

# ─── CSS Injection ───
_CSS_INJECTED = False

def inject_css() -> None:
    """Inject FoodTrust CSS into Streamlit. Called once per session."""
    global _CSS_INJECTED
    if _CSS_INJECTED:
        return

    css_path = Path(__file__).resolve().parents[1] / "ui" / "css" / "main.css"
    if css_path.exists():
        css_content = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)
        _CSS_INJECTED = True
    else:
        st.warning(f"CSS file not found: {css_path}")

def apply_theme() -> None:
    """Apply Streamlit theme configuration."""
    # Streamlit theme is set via config.toml, but we can also set via options
    st._config.set_option("theme.base", THEME_CONFIG["base"], "FoodTrust")
    st._config.set_option("theme.primaryColor", THEME_CONFIG["primaryColor"], "FoodTrust")
    st._config.set_option("theme.backgroundColor", THEME_CONFIG["backgroundColor"], "FoodTrust")
    st._config.set_option("theme.secondaryBackgroundColor", THEME_CONFIG["secondaryBackgroundColor"], "FoodTrust")
    st._config.set_option("theme.textColor", THEME_CONFIG["textColor"], "FoodTrust")
    st._config.set_option("theme.font", THEME_CONFIG["font"], "FoodTrust")

def setup_page() -> None:
    """Initialize page config, theme, and CSS."""
    st.set_page_config(**PAGE_CONFIG)
    apply_theme()
    inject_css()

    # Inject skip link for accessibility
    st.markdown(
        '<a href="#main-content" class="skip-link">Skip to main content</a>',
        unsafe_allow_html=True,
    )

# ─── Constants ───
# These mirror ui/tokens.py for components that need Python constants
from ui.tokens import (
    COLOR_PRIMARY,
    COLOR_ACCENT,
    COLOR_WARNING,
    COLOR_SUCCESS,
    COLOR_INFO,
    COLOR_BG,
    COLOR_SURFACE,
    COLOR_BORDER,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    COLOR_TEXT_MUTED,
    TIER_COLORS,
    FONT_STACK,
    CHART_COLORWAY,
    CHART_TIER_MAP,
    PLOTLY_THEME,
    ICON_LOGO,
    ICON_ORDERS,
    ICON_REFUNDS,
    ICON_RUPEE,
    ICON_SHIELD,
    ICON_WARNING,
    ICON_TIER_HIGH,
    ICON_TIER_MED,
    ICON_TIER_LOW,
)

# ─── Plotly Theme (mirrors CSS variables) ───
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
    color_discrete_map={
        "High": "#DC2626",
        "Medium": "#D97706",
        "Low": "#059669",
    }
)

# ─── Risk Tier Colors (for Python components) ───
TIER_COLOR_MAP = {
    "High": {"text": "#DC2626", "bg": "#FEF2F2", "border": "#FECACA"},
    "Medium": {"text": "#D97706", "bg": "#FEF3C7", "border": "#FDE68A"},
    "Low": {"text": "#059669", "bg": "#D1FAE5", "border": "#BBF7D0"},
}

# ─── Icons ───
ICONS = {
    "logo": "FT",
    "orders": "🛒",
    "refunds": "↩",
    "rupee": "₹",
    "shield": "🛡",
    "warning": "⚠",
    "chart": "📊",
    "user": "👤",
    "filter": "🔍",
    "export": "⬇",
    "search": "🔎",
    "calendar": "📅",
    "tier_high": "●",
    "tier_med": "●",
    "tier_low": "●",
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

def format_pct(value: float, decimals: int = 1) -> str:
    """Format percentage."""
    return f"{value:.{decimals}f}%"

def format_num(value: float, decimals: int = 0) -> str:
    """Format number with commas."""
    return f"{value:,.{decimals}f}"

# ─── Export all for easy importing ───
__all__ = [
    "PAGE_CONFIG",
    "THEME_CONFIG",
    "inject_css",
    "apply_theme",
    "setup_page",
    "PLOTLY_LAYOUT",
    "TIER_COLOR_MAP",
    "ICONS",
    "_inr",
    "format_pct",
    "format_num",
    # Re-exported tokens
    "COLOR_PRIMARY",
    "COLOR_ACCENT",
    "COLOR_WARNING",
    "COLOR_SUCCESS",
    "COLOR_INFO",
    "COLOR_BG",
    "COLOR_SURFACE",
    "COLOR_BORDER",
    "COLOR_TEXT_PRIMARY",
    "COLOR_TEXT_SECONDARY",
    "COLOR_TEXT_MUTED",
    "TIER_COLORS",
    "FONT_STACK",
    "CHART_COLORWAY",
    "CHART_TIER_MAP",
    "PLOTLY_THEME",
    "ICONS",
]