"""KPICard Component — Professional metric display"""

import streamlit as st
from typing import Optional
from ui.tokens import COLOR_PRIMARY, COLOR_ACCENT, COLOR_WARNING, COLOR_SUCCESS, COLOR_INFO


def KPICard(
    label: str,
    value: str,
    sub: str = "",
    note: str = "",
    icon: str = "",
    accent_color: str = COLOR_PRIMARY,
    trend: str = "",
    trend_good: bool = True,
    compact: bool = False,
    key: Optional[str] = None,
) -> None:
    """
    Professional KPI card using Streamlit native components.

    Args:
        label: Metric label (e.g., "Delivery orders")
        value: Main value (e.g., "45,584")
        sub: Sub-value (e.g., "vs prev month")
        note: Explanatory note (e.g., "Observed orders in scope")
        icon: Emoji or character (e.g., "🛒")
        accent_color: Left border accent color
        trend: Trend string (e.g., "+2.1%")
        trend_good: Whether trend is positive (green) or negative (red)
        compact: Smaller card for dense grids
        key: Unique Streamlit key
    """
    container_key = f"kpi_{key}" if key else None

    with st.container(key=container_key):
        st.markdown(
            f"""
            <div class="kpi-card{' compact' if compact else ''}" style="border-left: 3px solid {accent_color};">
                <div class="kpi-header">
                    <div class="kpi-icon" style="background: rgba({_hex_to_rgb(accent_color)}, 0.12); color: {accent_color};">
                        {icon}
                    </div>
                    <div class="kpi-label">{label}</div>
                </div>
                <div class="kpi-value">{value}</div>
                <div class="kpi-sub">{sub}</div>
                {f'<div class="kpi-note">{note}</div>' if note else ''}
                {f'<div class="kpi-trend {"up" if trend_good else "down"}">{("▲" if trend_good else "▼")} {trend}</div>' if trend else ''}
            </div>
            """,
            unsafe_allow_html=True,
        )


def _hex_to_rgb(hex_color: str) -> str:
    """Convert hex color to rgb string for rgba()."""
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return f"{r}, {g}, {b}"


def KPIRow(
    cards: list[dict],
    columns: int = 4,
    gap: str = "10px",
) -> None:
    """
    Render a row of KPI cards using Streamlit columns.

    Args:
        cards: List of dicts with KPICard arguments
        columns: Number of columns (responsive)
        gap: Gap between cards
    """
    cols = st.columns(min(columns, len(cards)), gap="small")
    for i, card_data in enumerate(cards):
        with cols[i % columns]:
            KPICard(**card_data)


# ─── Convenience: Standard FoodTrust KPI Cards ───

def executive_kpi_cards(kpis: dict, mom: dict) -> list[dict]:
    """Generate standard executive KPI cards from compute_kpis output."""
    refund_orders = kpis.get("refund_orders", 0)
    refunders = kpis.get("refunders", 0)
    avg_refund = kpis.get("refund_exposure", 0) / refund_orders if refund_orders else 0.0
    refunders_share = kpis.get("flagged_count", 0) / refunders * 100 if refunders else 0.0

    def _mom_chip(delta, suffix="%", up_is_good=True):
        if delta is None or mom.get("partial_periods"):
            return "", True
        cls = "up" if (delta >= 0) == up_is_good else "down"
        arrow = "▲" if delta >= 0 else "▼"
        return f"{arrow} {delta:+.1f}{suffix}", (delta >= 0) == up_is_good

    mom_orders, mom_orders_good = _mom_chip(mom.get("orders_delta_pct"))
    mom_exposure, mom_exposure_good = _mom_chip(mom.get("exposure_delta_pct"), up_is_good=False)

    return [
        {
            "label": "Delivery orders",
            "value": f"{kpis.get('total_orders', 0):,}",
            "sub": mom_orders,
            "note": "Observed orders in the current scope.",
            "icon": "🛒",
            "accent_color": "#2F81F7",
            "trend": mom_orders.replace("▲ ", "").replace("▼ ", "") if mom_orders else "",
            "trend_good": mom_orders_good,
        },
        {
            "label": "Refund requests",
            "value": f"{refund_orders:,}",
            "sub": f"{kpis.get('refund_rate_pct', 0):.1f}% of orders",
            "note": "A refund request is not a confirmed refund.",
            "icon": "↩",
            "accent_color": "#E23744",
        },
        {
            "label": "Total refund amount",
            "value": f"₹{kpis.get('refund_exposure', 0):,.0f}",
            "sub": mom_exposure,
            "note": "Historical refund value — not a confirmed loss.",
            "icon": "₹",
            "accent_color": "#D29922",
            "trend": mom_exposure.replace("▲ ", "").replace("▼ ", "") if mom_exposure else "",
            "trend_good": mom_exposure_good,
        },
        {
            "label": "Accounts flagged for review",
            "value": f"{kpis.get('flagged_count', 0):,}",
            "sub": f"{refunders_share:.1f}% of refunders",
            "note": "Eligibility: ≥5 orders AND refund rate >30%. A flag means review — never a guilt verdict.",
            "icon": "🛡",
            "accent_color": "#A371F7",
        },
        {
            "label": "Potential exposure",
            "value": f"₹{kpis.get('flagged_exposure', 0):,.0f}",
            "sub": f"{kpis.get('flagged_exposure_share_pct', 0):.1f}% of refunds",
            "note": "Refund value held by the flagged pool.",
            "icon": "⚠",
            "accent_color": "#2F81F7",
        },
        {
            "label": "Avg refund amount",
            "value": f"₹{avg_refund:,.0f}",
            "sub": "Per refund request",
            "note": "Total refund amount ÷ refund requests.",
            "icon": "₹",
            "accent_color": "#EC4899",
        },
    ]