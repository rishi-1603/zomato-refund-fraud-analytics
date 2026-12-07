"""Page 3 — Customer Risk Review"""

import streamlit as st
import pandas as pd
import plotly.express as px

from ui import (
    ChartCard,
    TierBadge,
    DataTable,
    ColumnConfig,
    SimpleTable,
    InsightBanner,
    Footer,
    TierBadgeInline,
    _inr,
    PLOTLY_LAYOUT,
    CHART_TIER_MAP,
)


def page_risk_review(
    suspects: pd.DataFrame,
    filtered: pd.DataFrame,
) -> None:
    """Customer Risk Review page — Explain a flag, baselines, review list, AI investigation."""

    st.header("Customer Risk Review")
    st.caption("Understand why a customer was flagged, compare against baselines, and investigate.")

    if suspects.empty:
        st.info("No customers match the current filters.")
        from ui import Footer
        Footer()
        return

    # ─── Customer Selector ───
    st.subheader("Select a customer to investigate")
    customer_options = suspects["Customer_ID"].astype(str).tolist()
    selected = st.selectbox(
        "Customer ID",
        customer_options,
        index=0,
        key="risk_customer_select",
        help="Type to search. 279 flagged customers in current scope.",
    )

    if not selected:
        return

    customer = suspects[suspects["Customer_ID"] == selected].iloc[0]

    # ─── Customer Header ───
    tier = str(customer["Risk_Tier"])
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:16px;padding:16px 20px;
          background:var(--color-surface);border:1px solid var(--color-border);
          border-radius:12px;margin-bottom:16px;box-shadow:0 1px 3px rgba(0,0,0,.04);flex-wrap:wrap;">
          <div style="display:flex;align-items:center;gap:14px;min-width:0;">
            <div style="width:48px;height:48px;border-radius:12px;flex-shrink:0;
              background:linear-gradient(135deg,#2F81F7,#7C3AED);
              display:flex;align-items:center;justify-content:center;
              font-weight:800;font-size:18px;letter-spacing:.5px;color:#fff;">{selected}</div>
            <div>
              <div style="font-size:20px;font-weight:800;letter-spacing:-0.2px;color:var(--color-text-primary);">Customer #{selected}</div>
              <div style="font-size:12px;color:var(--color-text-muted);margin-top:2px;">
                {TierBadgeInline(customer["Risk_Tier"], size="lg")}
                <span style="margin-left:8px;color:var(--color-text-muted);font-weight:600;">{customer["Fraud_Risk_Score"]:.1f} risk score</span>
              </div>
            </div>
          </div>
          <div style="display:flex;gap:12px;flex-wrap:wrap;margin-left:auto;">
            <span style="font-size:12px;font-weight:600;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:4px 10px;">{int(customer["Total_Orders"])} orders</span>
            <span style="font-size:12px;font-weight:600;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:4px 10px;">{customer["Refund_Rate"]:.1f}% refund rate</span>
            <span style="font-size:12px;font-weight:600;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:4px 10px;">{int(customer["Total_Refunds"])} refunds</span>
            <span style="font-size:12px;font-weight:600;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:999px;padding:4px 10px;">₹{customer["Total_Refund_Amount"]:,.0f} exposure</span>
          </div>
        </div>
        """, unsafe_allow_html=True)

    # ─── Risk Score Breakdown ───
    st.subheader("Risk score breakdown")
    st.caption("Weighted formula: Refund rate 40% · Reason repetition 30% · Refunds/day 20% · Reason length 10%")

    signals = {
        "Refund_Rate": {"weight": 40, "value": customer.get("Refund_Rate", 0), "unit": "%"},
        "Reason_Repetition_Rate": {"weight": 30, "value": customer.get("Reason_Repetition_Rate", 0), "unit": "%"},
        "Refunds_Per_Day": {"weight": 20, "value": customer.get("Refunds_Per_Day", 0), "unit": "/day"},
        "Avg_Reason_Length": {"weight": 10, "value": customer.get("Avg_Reason_Length", 0), "unit": "words"},
    }

    cols = st.columns(4)
    for i, (signal, data) in enumerate(signals.items()):
        with cols[i]:
            score = data["value"] * data["weight"] / 100
            st.markdown(
                f"""
                <div style="background:var(--color-surface);border:1px solid var(--color-border);border-radius:12px;padding:16px;text-align:center;">
                  <div style="font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--color-text-muted);margin-bottom:8px;">{signal.replace('_', ' ')}</div>
                  <div style="font-size:28px;font-weight:800;color:var(--color-text-primary);font-variant-numeric:tabular-nums;">{data['value']:.1f}{data['unit']}</div>
                  <div style="font-size:12px;color:var(--color-text-muted);margin-top:4px;">Weight: {data['weight']}%</div>
                  <div style="font-size:18px;font-weight:800;color:var(--color-primary);margin-top:8px;">{score:.1f} pts</div>
                </div>
                """, unsafe_allow_html=True)

    # ─── Baseline Comparison ───
    st.subheader("Peer comparison — volume-band baseline")
    st.caption("How this customer compares to others with similar order volume.")

    # Volume band
    from kpi_engine import volume_band
    vol_band = volume_band(int(customer["Total_Orders"]))

    # Get baselines
    from kpi_engine import band_refund_rates, band_baselines
    baselines = band_baselines(band_refund_rates(pd.read_csv("data/processed/zomato_with_refunds.csv")))
    band_bl = baselines[baselines["Volume_Band"] == vol_band].iloc[0] if not baselines[baselines["Volume_Band"] == vol_band].empty else None

    if band_bl is not None:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Customer refund rate", f"{customer['Refund_Rate']:.1f}%")
        with c2:
            st.metric(f"Band P95 ({vol_band})", f"{band_bl['Band_P95_Refund_Rate']:.1f}%")
        with c3:
            st.metric(f"Band Median ({vol_band})", f"{band_bl['Band_Median_Refund_Rate']:.1f}%")
        with c4:
            status = "Above P95" if customer['Refund_Rate'] > band_bl['Band_P95_Refund_Rate'] else "Below P95"
            st.metric("Status", status)

        if customer['Refund_Rate'] > band_bl['Band_P95_Refund_Rate']:
            st.warning(f"⚠️ This customer's refund rate exceeds the P95 baseline for {vol_band} customers.")
        else:
            st.success(f"✅ This customer's refund rate is within normal range for {vol_band} customers.")

    # ─── Signal Detail Table ───
    st.subheader("Signal details")
    signal_df = pd.DataFrame([
        {"Signal": "Refund Rate", "Value": f"{customer.get('Refund_Rate', 0):.1f}%", "Weight": "40%", "Contribution": f"{customer.get('Refund_Rate', 0) * 0.4:.1f}"},
        {"Signal": "Reason Repetition", "Value": f"{customer.get('Reason_Repetition_Rate', 0):.1f}%", "Weight": "30%", "Contribution": f"{customer.get('Reason_Repetition_Rate', 0) * 0.3:.1f}"},
        {"Signal": "Refunds/Day", "Value": f"{customer.get('Refunds_Per_Day', 0):.4f}", "Weight": "20%", "Contribution": f"{customer.get('Refunds_Per_Day', 0) * 0.2:.1f}"},
        {"Signal": "Avg Reason Length", "Value": f"{customer.get('Avg_Reason_Length', 0):.1f} words", "Weight": "10%", "Contribution": f"{customer.get('Avg_Reason_Length', 0) * 0.1:.1f}"},
    ])
    SimpleTable(signal_df)

    # ─── AI Investigation ───
    st.subheader("AI Investigation")
    st.caption("Ask the AI copilot to explain this customer's risk signals in plain language.")

    if st.button("🤖 Generate AI explanation", key="ai_investigate", type="primary", use_container_width=True):
        with st.spinner("Analyzing customer signals..."):
            try:
                from decision_copilot import ask
                explanation = ask(
                    f"Customer {selected}: Risk tier {tier}, score {customer['Fraud_Risk_Score']:.1f}. "
                    f"Signals: Refund rate {customer.get('Refund_Rate', 0):.1f}%, "
                    f"Reason repetition {customer.get('Reason_Repetition_Rate', 0):.1f}%, "
                    f"Refunds/day {customer.get('Refunds_Per_Day', 0):.4f}, "
                    f"Avg reason length {customer.get('Avg_Reason_Length', 0):.1f} words. "
                    f"Volume band: {vol_band}. Explain the risk signals in plain language for a review analyst."
                )
                st.markdown(
                    f"""
                    <div style="background:var(--color-surface);border:1px solid var(--color-border);border-left:3px solid var(--color-primary);border-radius:10px;padding:16px 20px;margin-top:12px;box-shadow:0 1px 3px rgba(0,0,0,.04);">
                      <div style="font-size:11px;font-weight:700;letter-spacing:.09em;color:var(--color-primary);text-transform:uppercase;margin-bottom:4px;">AI Investigation — {selected}</div>
                      <div style="font-size:13.5px;line-height:1.6;color:var(--color-text-primary);">{explanation}</div>
                    </div>
                    """, unsafe_allow_html=True)
            except Exception as e:
                st.error(f"AI investigation unavailable: {e}")

    # ─── Full Review List ───
    st.subheader("Full review list (current scope)")
    st.caption(f"{len(suspects):,} customers flagged for review in current scope.")

    cols_config = [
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

    DataTable(
        suspects,
        columns=cols_config,
        key="review_list",
        export_filename="review_queue.csv",
    )

    from ui import Footer
    Footer()