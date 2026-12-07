"""Page 4 — Review Operations"""

import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

from ui import (
    ChartCard,
    KPICard,
    DataTable,
    ColumnConfig,
    SimpleTable,
    InsightBanner,
    Footer,
    TierBadge,
    KPIRow,
    _inr,
    PLOTLY_LAYOUT,
)


def page_operations(
    filtered: pd.DataFrame,
    city_subset=None,
    band_subset=None,
    risk_tiers=None,
) -> None:
    """Review Operations page — Prioritization, capacity planning, analyst workflow."""

    st.header("Review Operations")
    st.caption("Prioritize investigation work, model capacity, and record decisions.")

    if filtered.empty:
        st.info("No customers match the current filters.")
        from ui import Footer
        Footer()
        return

    # ─── Capacity Planning ───
    st.subheader("Review capacity planning")
    st.caption("Model how many accounts your team can review and the expected value recovered.")

    c1, c2, c3 = st.columns(3)
    with c1:
        daily_capacity = st.number_input("Reviews per day per analyst", min_value=1, max_value=50, value=8, step=1)
    with c2:
        team_size = st.number_input("Team size (analysts)", min_value=1, max_value=20, value=3, step=1)
    with c3:
        review_days = st.number_input("Review window (days)", min_value=1, max_value=90, value=30, step=1)

    total_capacity = daily_capacity * team_size * review_days
    n_flagged = len(filtered)
    coverage_pct = min(100, total_capacity / n_flagged * 100) if n_flagged else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Daily capacity", f"{daily_capacity * team_size}")
    with c2:
        st.metric(f"Total capacity ({review_days} days)", f"{total_capacity:,}")
    with c3:
        st.metric("Flagged accounts", f"{n_flagged:,}")
    with c4:
        st.metric("Coverage", f"{coverage_pct:.1f}%")

    if coverage_pct < 100:
        st.warning(f"⚠️ Capacity covers only {coverage_pct:.1f}% of flagged accounts. {n_flagged - total_capacity:,} accounts will not be reviewed in this window.")
    else:
        st.success(f"✅ Capacity exceeds flagged accounts by {total_capacity - n_flagged:,} slots.")

    # ─── Prioritization Policy ───
    st.subheader("Prioritization policy")
    st.caption("Choose how to allocate limited review capacity.")

    policy = st.radio(
        "Prioritization method",
        ["Risk score (highest first)", "Exposure (highest value first)", "Hybrid: score × exposure"],
        horizontal=True,
        key="prioritization_policy",
    )

    # Sort by policy
    if policy == "Risk score (highest first)":
        worklist = filtered.sort_values("Fraud_Risk_Score", ascending=False)
    elif policy == "Exposure (highest value first)":
        worklist = filtered.sort_values("Total_Refund_Amount", ascending=False)
    else:
        worklist = filtered.copy()
        worklist["Hybrid_Score"] = worklist["Fraud_Risk_Score"] * worklist["Total_Refund_Amount"]
        worklist = worklist.sort_values("Hybrid_Score", ascending=False)

    worklist = worklist.head(total_capacity).copy()
    worklist["Review_Order"] = range(1, len(worklist) + 1)

    # ─── Worklist KPIs ───
    st.subheader("Review worklist")
    st.caption(f"Top {len(worklist):,} accounts selected by '{policy}' policy.")

    worklist_exposure = worklist["Total_Refund_Amount"].sum()
    total_exposure = filtered["Total_Refund_Amount"].sum()
    exposure_coverage = worklist_exposure / total_exposure * 100 if total_exposure else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Accounts in worklist", f"{len(worklist):,}")
    with c2:
        st.metric("Worklist exposure", f"₹{worklist_exposure:,.0f}")
    with c3:
        st.metric("Exposure coverage", f"{exposure_coverage:.1f}%")
    with c4:
        avg_score = worklist["Fraud_Risk_Score"].mean()
        st.metric("Avg risk score", f"{avg_score:.1f}")

    # ─── Worklist Table ───
    st.subheader("Worklist — ready for assignment")
    from ui import DataTable, ColumnConfig

    cols = [
        ColumnConfig("Review_Order", "Order", format="num", width="70px", align="center"),
        ColumnConfig("Risk_Tier", "Tier", format="tier", width="80px"),
        ColumnConfig("Customer_ID", "Customer", width="100px"),
        ColumnConfig("Fraud_Risk_Score", "Score", format="score", width="80px"),
        ColumnConfig("Total_Orders", "Orders", format="num", width="80px", align="center"),
        ColumnConfig("Total_Refunds", "Refunds", format="num", width="80px", align="center"),
        ColumnConfig("Refund_Rate", "Rate", format="pct", width="80px", align="center"),
        ColumnConfig("Total_Refund_Amount", "Exposure", format="inr", width="120px", align="right"),
        ColumnConfig("City", "City", width="120px"),
        ColumnConfig("Last_Order_Date", "Last Order", width="120px"),
    ]

    from ui import DataTable
    DataTable(
        worklist,
        columns=cols,
        key="worklist_table",
        export_filename="review_worklist.csv",
    )

    # ─── Alert Economics ───
    st.subheader("Alert economics")
    st.caption("Modelled net value of reviewing flagged accounts under different policies.")

    from alert_economics import compute_alert_economics
    econ = compute_alert_economics(filtered)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("High tier only", f"₹{econ['high_only']['net_value']:,.0f}", f"Precision: {econ['high_only']['precision']:.1%}")
    with c2:
        st.metric("High + Medium", f"₹{econ['high_medium']['net_value']:,.0f}", f"Precision: {econ['high_medium']['precision']:.1%}")
    with c3:
        st.metric("All tiers", f"₹{econ['all_tiers']['net_value']:,.0f}", f"Precision: {econ['all_tiers']['precision']:.1%}")

    # Economics detail table
    econ_df = pd.DataFrame([
        {"Policy": "High only", "Alerts": econ['high_only']['n_alerts'], "Precision": f"{econ['high_only']['precision']:.1%}", "Net Value": f"₹{econ['high_only']['net_value']:,.0f}", "Contact Cost": f"₹{econ['high_only']['contact_cost']:,.0f}"},
        {"Policy": "High + Medium", "Alerts": econ['high_medium']['n_alerts'], "Precision": f"{econ['high_medium']['precision']:.1%}", "Net Value": f"₹{econ['high_medium']['net_value']:,.0f}", "Contact Cost": f"₹{econ['high_medium']['contact_cost']:,.0f}"},
        {"Policy": "All tiers", "Alerts": econ['all_tiers']['n_alerts'], "Precision": f"{econ['all_tiers']['precision']:.1%}", "Net Value": f"₹{econ['all_tiers']['net_value']:,.0f}", "Contact Cost": f"₹{econ['all_tiers']['contact_cost']:,.0f}"},
    ])
    SimpleTable(econ_df)

    # ─── Decision Copilot ───
    st.subheader("Decision copilot")
    st.caption("Record decisions and let the copilot suggest next actions.")

    from decision_copilot import ask
    from decision_history import render_history

    col1, col2 = st.columns([2, 1])
    with col1:
        decision = st.selectbox("Decision status", ["proposed", "approved", "deferred"], key="dec_status")
    with col2:
        if st.button("🤖 Get copilot suggestion", key="copilot_suggest", use_container_width=True):
            with st.spinner("Generating suggestion..."):
                try:
                    suggestion = ask(
                        f"Review worklist has {len(worklist)} accounts. "
                        f"Policy: {policy}. "
                        f"Top account: {worklist.iloc[0]['Customer_ID']} (tier {worklist.iloc[0]['Risk_Tier']}, score {worklist.iloc[0]['Fraud_Risk_Score']:.1f}). "
                        f"Suggest next action for analyst."
                    )
                    st.markdown(
                        f"""
                        <div style="background:var(--color-surface);border:1px solid var(--color-border);border-left:3px solid var(--color-primary);border-radius:10px;padding:16px 20px;margin-top:12px;box-shadow:0 1px 3px rgba(0,0,0,.04);">
                          <div style="font-size:11px;font-weight:700;letter-spacing:.09em;color:var(--color-primary);text-transform:uppercase;margin-bottom:4px;">Decision Copilot Suggestion</div>
                          <div style="font-size:13.5px;line-height:1.6;color:var(--color-text-primary);">{suggestion}</div>
                        </div>
                        """, unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Copilot unavailable: {e}")

    render_history()

    # ─── Sensitivity Analysis ───
    st.subheader("Sensitivity analysis")
    st.caption("How does worklist value change if key assumptions shift?")

    contact_cost = st.slider("Contact cost per account (₹)", 100, 1000, 250, 50, key="contact_cost_slider")
    conversion_rate = st.slider("Recovery conversion rate", 0.05, 0.50, 0.20, 0.01, key="conv_rate_slider")

    worklist["Expected_Recovery"] = worklist["Total_Refund_Amount"] * conversion_rate
    worklist["Net_Value"] = worklist["Expected_Recovery"] - contact_cost
    total_net = worklist["Net_Value"].sum()

    st.metric("Total modelled net value", f"₹{total_net:,.0f}", f"Contact cost: ₹{contact_cost}, Conversion: {conversion_rate:.0%}")

    from ui import Footer
    Footer()