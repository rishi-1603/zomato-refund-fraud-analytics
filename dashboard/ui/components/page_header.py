"""PageHeader, InsightBanner, Footer, EmptyState Components"""

import streamlit as st
from typing import List, Optional
from ui.tokens import ICON_LOGO


def PageHeader(
    title: str,
    subtitle: str = "",
    meta_chips: List[dict] = None,
    actions: List[dict] = None,
    key: str = "page_header",
) -> None:
    """
    Professional page header with title, subtitle, meta chips, and actions.

    Args:
        title: Page title
        subtitle: Descriptive subtitle
        meta_chips: List of {"label": "...", "type": "primary|warning|accent|info"}
        actions: List of {"label": "...", "callback": fn, "key": "...", "primary": bool}
        key: Unique key
    """
    meta_chips = meta_chips or []
    actions = actions or []

    st.markdown(
        f"""
        <div class="page-header">
            <div class="page-header-content">
                <h1 class="page-title">{title}</h1>
                {f'<p class="page-subtitle">{subtitle}</p>' if subtitle else ''}
                <div class="page-meta">
                    {''.join(
                        f'<span class="meta-chip {chip.get("type", "")}">'
                        f'<span class="dot"></span>{chip["label"]}</span>'
                        for chip in meta_chips
                    )}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if actions:
        cols = st.columns(len(actions))
        for i, action in enumerate(actions):
            with cols[i]:
                if st.button(
                    action["label"],
                    key=action.get("key", f"action_{i}"),
                    type="primary" if action.get("primary") else "secondary",
                    use_container_width=True,
                    on_click=action.get("callback"),
                ):
                    pass


def InsightBanner(
    label: str,
    text: str,
    action_text: str = "",
    action_callback: callable = None,
    action_key: str = "insight_action",
    icon: str = "",
    key: str = "insight_banner",
) -> None:
    """
    Insight banner with label, text, and optional action.

    Args:
        label: Small uppercase label (e.g., "Financial impact")
        text: Main insight text
        action_text: Optional action button text
        action_callback: Callback for action
        action_key: Key for action button
        icon: Optional icon
        key: Unique key
    """
    st.markdown(
        f"""
        <div class="insight-banner">
            <div class="insight-label">{icon} {label}</div>
            <p class="insight-text">{text}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if action_text and action_callback:
        if st.button(action_text, key=action_key, use_container_width=False):
            action_callback()


def Footer(
    text: str = None,
    links: List[dict] = None,
    key: str = "footer",
) -> None:
    """
    Professional footer with text and links.

    Args:
        text: Main footer text
        links: List of {"label": "...", "url": "..."}
        key: Unique key
    """
    default_text = (
        "Refund rate = refunded orders ÷ total orders in the current view. "
        "A customer is flagged at ≥5 orders AND refund rate > 30% — a flag means <i>investigate</i>, never guilty. "
        "The score is a simple weighted formula (refund rate 40% · reason repetition 30% · refunds/day 20% · reason length 10%), "
        "checked against known test cases in this synthetic dataset. "
        "The data is seeded/synthetic — disclosed in the README and data dictionary. "
        "KPI chips compare with the previous month only where data coverage allows."
    )

    links_html = ""
    if links:
        links_html = " · ".join(f'<a href="{l["url"]}" target="_blank">{l["label"]}</a>' for l in links)

    st.markdown(
        f"""
        <div class="footer">
            <div>{text or default_text}</div>
            <div>{links_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def EmptyState(
    title: str = "No records match the selected filters",
    text: str = "Reset the filters to bring the full dataset back into scope.",
    icon: str = "🔎",
    action_label: str = "Reset filters",
    action_callback: callable = None,
    key: str = "empty_state",
) -> None:
    """
    Professional empty state with optional action.

    Args:
        title: Main message
        text: Supporting text
        icon: Emoji/icon
        action_label: Optional action button label
        action_callback: Callback for action
        key: Unique key
    """
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-icon">{icon}</div>
            <div class="empty-title">{title}</div>
            <div class="empty-text">{text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if action_label and action_callback:
        if st.button(action_label, key=f"reset_{key}", use_container_width=False):
            action_callback()


def BrandHeader(
    orders_count: int,
    period_label: str,
    subtitle: str = "Which refunds deserve review first — ranked, prioritized, actionable",
    export_df=None,
    export_label: str = "Export queue",
    export_filename: str = "flagged_queue.csv",
    key: str = "brand_header",
) -> None:
    """FoodTrust brand header with period, scope, and export."""
    st.markdown(
        f"""
        <div style="display:flex;justify-content:space-between;align-items:center;gap:16px;
          background:var(--color-surface);border:1px solid var(--color-border);
          border-radius:12px;padding:16px 20px;margin-bottom:16px;flex-wrap:wrap;box-shadow:0 1px 3px rgba(0,0,0,.04);">
          <div style="display:flex;align-items:center;gap:14px;min-width:0;">
            <div style="width:38px;height:38px;border-radius:10px;flex-shrink:0;
              background:linear-gradient(135deg,var(--color-primary),#7C3AED);
              display:flex;align-items:center;justify-content:center;
              font-weight:800;font-size:15px;letter-spacing:.5px;color:#fff;">{ICON_LOGO}</div>
            <div>
              <div style="font-size:18px;font-weight:800;letter-spacing:-0.2px;color:var(--color-text-primary);">FoodTrust — Refund Risk & Marketplace Intelligence</div>
              <div style="font-size:11.5px;color:var(--color-text-muted);margin-top:1px;">{subtitle}</div>
            </div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;
              color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);
              border-radius:999px;padding:5px 11px;white-space:nowrap;"><span style="color:var(--color-primary);margin-right:4px;">●</span>&nbsp; Historical dataset · Interactive analysis · Synthetic refund layer</span>
            <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;
              color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);
              border-radius:999px;padding:5px 11px;white-space:nowrap;">{orders_count:,} orders in scope · {period_label}</span>
            <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;
              color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);
              border-radius:999px;padding:5px 11px;white-space:nowrap;">Delivery data: public · Refund layer: synthetic</span>
            <span style="font-size:10.5px;font-weight:600;letter-spacing:.03em;
              color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);
              border-radius:999px;padding:5px 11px;white-space:nowrap;">Review priority score ≠ proof of fraud</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if export_df is not None and len(export_df):
        st.download_button(
            export_label,
            data=export_df.to_csv(index=False).encode("utf-8"),
            file_name=export_filename,
            mime="text/csv",
            help="Download the flagged investigation queue for the current filter scope.",
            use_container_width=True,
        )