"""TierBadge & StatusBadge Components — Semantic badges with accessibility"""

import streamlit as st
from ui.tokens import TIER_COLORS


def TierBadge(
    tier: str,
    size: str = "md",
    show_icon: bool = True,
    key: str | None = None,
) -> None:
    """
    Semantic tier badge: High / Medium / Low with color + text + icon.

    Accessible: text + color + icon (not color alone).
    Uses design tokens — no hardcoded colors.
    """
    tier = str(tier).strip().capitalize()
    colors = TIER_COLORS.get(tier, TIER_COLORS["Low"])

    icon_map = {"High": "●", "Medium": "●", "Low": "●"}
    icon = icon_map.get(tier, "")

    size_styles = {
        "sm": "font-size: 9px; padding: 1px 6px;",
        "md": "font-size: 10px; padding: 2px 9px;",
        "lg": "font-size: 11px; padding: 3px 12px;",
    }
    style = size_styles.get(size, size_styles["md"])

    icon_html = f'<span aria-hidden="true">{icon}</span>' if show_icon else ""

    st.markdown(
        f"""
        <span class="tier-badge {tier.lower()} tier-badge-{size}"
              style="color: {colors['text']}; background: {colors['bg']}; border-color: {colors['border']}; {style}">
            {icon_html}
            <span>{tier.upper()}</span>
        </span>
        """,
        unsafe_allow_html=True,
    )


def TierBadgeInline(tier: str, text: str = "", size: str = "md") -> str:
    """Return HTML string for inline use in larger templates."""
    tier = str(tier).strip().capitalize()
    colors = TIER_COLORS.get(tier, TIER_COLORS["Low"])
    icon_map = {"High": "●", "Medium": "●", "Low": "●"}
    icon = icon_map.get(tier, "")
    size_styles = {"sm": "font-size: 9px; padding: 1px 6px;", "md": "font-size: 10px; padding: 2px 9px;", "lg": "font-size: 11px; padding: 3px 12px;"}
    style = size_styles.get(size, size_styles["md"])
    icon_html = f'<span aria-hidden="true">{icon}</span>'
    label = f"{icon_html} <span>{tier.upper()}</span>"
    if text:
        label += f" <span style='margin-left:4px;font-weight:400;'>{text}</span>"
    return f'<span class="tier-badge {tier.lower()}" style="color: {colors["text"]}; background: {colors["bg"]}; border-color: {colors["border"]}; {style}">{label}</span>'


def StatusBadge(
    status: str,
    size: str = "md",
    key: str | None = None,
) -> None:
    """
    Generic status badge with semantic colors.

    Status options: success, warning, error, info, neutral, pending
    """
    status_colors = {
        "success": {"text": "#3FB950", "bg": "#DCFCE7", "border": "#BBF7D0"},
        "warning": {"text": "#D29922", "bg": "#FEF3C7", "border": "#FDE68A"},
        "error": {"text": "#E23744", "bg": "#FEE2E2", "border": "#FECACA"},
        "info": {"text": "#2F81F7", "bg": "#EFF6FF", "border": "#BFDBFE"},
        "neutral": {"text": "#8B8BA8", "bg": "#F3F4F6", "border": "#E5E7EB"},
        "pending": {"text": "#A78BFA", "bg": "#F5F3FF", "border": "#DDD6FE"},
    }

    colors = status_colors.get(status, status_colors["neutral"])
    size_styles = {"sm": "font-size: 9px; padding: 1px 6px;", "md": "font-size: 10px; padding: 2px 9px;", "lg": "font-size: 11px; padding: 3px 12px;"}
    style = size_styles.get(size, size_styles["md"])

    st.markdown(
        f"""
        <span class="status-badge status-{status}" style="color: {colors['text']}; background: {colors['bg']}; border-color: {colors['border']}; {style}; text-transform: capitalize;">
            {status.upper()}
        </span>
        """,
        unsafe_allow_html=True,
    )


def FilterChip(
    label: str,
    on_remove: callable = None,
    key: str = None,
) -> None:
    """Interactive filter chip with remove button."""
    chip_key = f"chip_{key}" if key else None

    if on_remove:
        col1, col2 = st.columns([0.85, 0.15])
        with col1:
            st.markdown(
                f'<span class="filter-chip">{label}</span>',
                unsafe_allow_html=True,
            )
        with col2:
            if st.button("✕", key=f"remove_{key}", help=f"Remove {label}", use_container_width=True):
                on_remove()
    else:
        st.markdown(
            f'<span class="filter-chip">{label}</span>',
            unsafe_allow_html=True,
        )


def ActiveChips(chips: list[str], on_clear_all: callable = None) -> None:
    """Display active filter chips."""
    if not chips:
        st.markdown('<span class="no-filters">No filters active — full dataset in scope</span>', unsafe_allow_html=True)
        return

    chip_html = ""
    for chip in chips:
        chip_html += f'<span class="filter-chip">{chip}</span>'

    st.markdown(
        f'<div class="active-chips">{chip_html}</div>',
        unsafe_allow_html=True,
    )

    if on_clear_all:
        if st.button("Clear all filters", key="clear_all_filters", use_container_width=True):
            on_clear_all()