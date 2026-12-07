"""Page 1 — Executive Overview"""

import streamlit as st
import pandas as pd
import plotly.express as px
from plotly.subplots import make_subplots
import numpy as np

from ui import (
    KPIRow,
    executive_kpi_cards,
    ChartCard,
    ChartCard,
    InsightBanner,
    Footer,
    BrandHeader,
    SimpleTable,
    tier_distribution_chart,
    city_refund_chart,
    _inr,
    format_pct,
    PLOTLY_LAYOUT,
    CHART_TIER_MAP,
)


def page_executive(
    orders: pd.DataFrame,
    suspects: pd.DataFrame,
    truth: pd.DataFrame | None,
    metric_defs: dict | None,
) -> None:
    """Executive Overview page — primary KPIs, trends, review queue snapshot."""

    refund_amount = orders["Refund_Amount"].sum()
    flagged_exposure = suspects["Total_Refund_Amount"].sum()
    exposure_share = flagged_exposure / refund_amount * 100 if refund_amount else 0

    # Compute KPIs
    from kpi_engine import compute_kpis
    kpis = compute_kpis(orders, suspects, truth)
    mom = kpis.get("mom", {})

    # ─── Brand Header ───
    period_label = f"{orders['Order_Date'].min().strftime('%b %Y')} – {orders['Order_Date'].max().strftime('%d %b %Y')}"
    BrandHeader(
        orders_count=len(orders),
        period_label=period_label,
        export_df=suspects if len(suspects) else None,
    )

    # ─── KPI Row ───
    kpi_cards = executive_kpi_cards(kpis, mom)
    KPIRow(kpi_cards, columns=4)

    st.caption(
        "A refund request is not a confirmed refund, and a flag is a review priority — "
        "not proof of fraud. The refund layer is synthetic and disclosed in the README."
    )

    # ─── KPI Definitions ───
    if metric_defs:
        with st.expander("📖 KPI definitions"):
            for _key, _m in metric_defs["metrics"].items():
                st.markdown(f"**{_key.replace('_', ' ').title()}** — {_m['definition']}")

    # ─── Review Queue Snapshot ───
    if len(suspects):
        top_n = min(8, len(suspects))
        rows = ""
        for _, r in suspects.head(top_n).iterrows():
            tier = str(r["Risk_Tier"])
            rows += (
                f'<div style="display:flex;align-items:center;gap:12px;padding:8px 4px;'
                f'border-bottom:1px solid rgba(38,55,92,.5);font-size:12.5px;'
                f'background:var(--color-surface);border:1px solid var(--color-border);'
                f'border-radius:12px;padding:6px 14px;margin-top:6px;">'
                f'<span style="font-size:10px;font-weight:800;letter-spacing:.07em;border-radius:999px;'
                f'padding:2px 9px;flex-shrink:0;'
                f'{"color:var(--tier-high-text);background:var(--tier-high-bg);border:1px solid var(--tier-high-border);" if tier=="High" else "color:var(--tier-medium-text);background:var(--tier-medium-bg);border:1px solid var(--tier-medium-border);" if tier=="Medium" else "color:var(--tier-low-text);background:var(--tier-low-bg);border:1px solid var(--tier-low-border);"}">{tier.upper()}</span>'
                f'<span style="color:var(--color-text-primary);font-weight:700;font-variant-numeric:tabular-nums;width:92px;">#{r["Customer_ID"]}</span>'
                f'<span style="color:var(--color-text-secondary);font-variant-numeric:tabular-nums;white-space:nowrap;"><b>{r["Fraud_Risk_Score"]:.1f}</b> risk score</span>'
                f'<span style="color:var(--color-text-secondary);font-variant-numeric:tabular-nums;white-space:nowrap;">{r["Refund_Rate"]:.0f}% refund rate · {int(r["Total_Refunds"])}/{int(r["Total_Orders"])} orders</span>'
                f'<span style="flex:1;"></span>'
                f'<span style="color:var(--color-text-secondary);font-variant-numeric:tabular-nums;"><b>₹{r["Total_Refund_Amount"]:,.0f}</b> exposure</span>'
                f'</div>'
            )

        st.subheader("Review queue — highest priority first")
        st.caption(
            "The highest review priority scores in the current view. A flag means look closer — never a guilt verdict. "
            "The full list, baselines and per-customer details are on the Customer Risk Review page."
        )
        st.markdown(
            f'<div style="background:var(--color-surface);border:1px solid var(--color-border);border-radius:12px;padding:6px 14px;margin-top:6px;">{rows}</div>',
            unsafe_allow_html=True,
        )

    # ─── Monthly Trend: Dual-Axis ───
    m = (
        orders.groupby(orders["Order_Date"].dt.to_period("M"))
        .agg(orders=("ID", "count"), refunds=("Refund_Requested", "sum"))
        .reset_index()
    )
    m["Order_Date"] = m["Order_Date"].dt.to_timestamp()
    m["refund_rate"] = (m["refunds"] / m["orders"] * 100).round(2)

    fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend.add_bar(
        x=m["Order_Date"], y=m["orders"], name="Orders",
        marker_color="#2F81F7", opacity=0.65,
        text=m["orders"], textposition="outside", textfont=dict(size=10)
    )
    fig_trend.add_scatter(
        x=m["Order_Date"], y=m["refund_rate"], name="Refund rate (%)",
        mode="lines+markers", line=dict(color="#E23744", width=3),
        marker=dict(size=8, color="#E23744", line=dict(color="#FAFAFA", width=1)),
        secondary_y=True
    )
    if len(m):
        peak_idx = m["refund_rate"].idxmax()
        fig_trend.add_annotation(
            x=m.loc[peak_idx, "Order_Date"], y=m.loc[peak_idx, "refund_rate"],
            text=f"Peak {m.loc[peak_idx, 'refund_rate']:.1f}%",
            showarrow=True, arrowhead=2, ax=0, ay=-30,
            font=dict(color="#D29922", size=11), secondary_y=True
        )
    fig_trend.update_layout(
        title="Monthly order volume vs refund rate (observed data)",
        **PLOTLY_LAYOUT,
        bargap=0.25
    )
    fig_trend.update_yaxes(title_text="Orders", secondary_y=False)
    fig_trend.update_yaxes(title_text="Refund rate (%)", secondary_y=True)

    # ─── Bottom Row: Reasons + City ───
    left, right = st.columns(2)

    with left:
        reasons = (
            orders[orders["Refund_Requested"] == True]["Refund_Reason"]
            .value_counts().rename_axis("Reason").reset_index(name="count")
        )
        if reasons.empty:
            st.caption("No refunds in the current scope — reason concentration is not computable here.")
        else:
            fig = px.bar(reasons, y="Reason", x="count", orientation="h",
                         title="Refund reasons, ranked")
            fig.update_traces(marker_color="#A371F7", text=reasons["count"],
                              textposition="inside", insidetextanchor="end",
                              textfont=dict(color="white", size=12))
            fig.update_layout(**PLOTLY_LAYOUT)
            ChartCard("Refund reasons, ranked", fig, insight="Top reason drives majority of refunds.")

    with right:
        city = (
            orders.groupby("City")
            .agg(orders=("ID", "count"), refunds=("Refund_Requested", "sum"))
            .reset_index()
        )
        city["refund_rate"] = (city["refunds"] / city["orders"] * 100).round(2)
        city = city.sort_values("orders", ascending=False)
        fig = px.bar(city, x="City", y="orders", color="refund_rate",
                     color_continuous_scale=["#1E3A8A", "#2F81F7", "#FCA5A5"],
                     title="Orders by city type (colour = refund rate)",
                     text="orders", hover_data=["refunds", "refund_rate"])
        fig.update_traces(textposition="outside", marker_line_width=0)
        fig.update_layout(**PLOTLY_LAYOUT, yaxis_title="Orders")
        fig.update_coloraxes(colorbar_title="Refund rate (%)")
        ChartCard("Orders by city type", fig, insight="Metro cities drive volume but refund rates vary.")

    # ─── Risk Tier Distribution + Claim Behaviour ───
    tier_left, tier_right = st.columns(2)

    with tier_left:
        tier_counts = (
            suspects["Risk_Tier"].value_counts()
            .reindex(["Low", "Medium", "High"]).fillna(0).astype(int)
        )
        fig = tier_distribution_chart(tier_counts)
        ChartCard(
            "Flagged pool by risk tier",
            fig,
            description="Distribution of flagged accounts across risk tiers.",
            insight="Medium tier dominates — focus review capacity there."
        )

        gt_note = ""
        if truth is not None and truth["Planted_Risk"].notna().any():
            gt_mix = truth["Planted_Risk"].value_counts(normalize=True) * 100
            gt_note = (
                f"Planted ground-truth mix across all {truth['Customer_ID'].nunique():,} customers "
                f"(validation only, disclosed): Low {gt_mix.get('Low', 0):.0f}% · "
                f"Medium {gt_mix.get('Medium', 0):.0f}% · High {gt_mix.get('High', 0):.0f}%."
            )
        st.caption(
            "Tiers come from the documented review priority score on the flagged pool — not from the planted labels. "
            + gt_note
        )

    with tier_right:
        refund_rows = orders[orders["Refund_Requested"] == True]
        refund_orders = int(orders["Refund_Requested"].sum())
        refunders = int(orders.loc[orders["Refund_Requested"] == True, "Customer_ID"].nunique())
        claims_per_refunder = refund_orders / refunders if refunders else 0.0
        refunds_by_cust = refund_rows.groupby("Customer_ID").size()
        repeat_claim_rate = (refunds_by_cust >= 2).mean() * 100 if len(refunds_by_cust) else 0.0
        reason_words = refund_rows["Refund_Reason"].dropna().str.split().str.len().mean()
        top_reason_share_val = (
            refund_rows["Refund_Reason"].value_counts(normalize=True).iloc[0] * 100
            if len(refund_rows) else 0.0
        )

        chips = [
            (f"{claims_per_refunder:.1f}", "Avg. refund requests per refunding customer"),
            (f"{repeat_claim_rate:.1f}%", "Refunding customers with repeat claims"),
            (f"{reason_words:.1f}", "Avg. reason length (words)"),
            (f"{top_reason_share_val:.1f}%", "Top reason's share of all refunds"),
        ]

        st.markdown("**Claim behaviour**")
        cc1, cc2, cc3, cc4 = st.columns(4)
        for col, (v, l) in zip((cc1, cc2, cc3, cc4), chips):
            col.markdown(
                f'<div style="background:var(--color-surface);border:1px solid var(--color-border);border-radius:10px;padding:10px 12px;text-align:left;height:100%;">'
                f'<div style="font-size:19px;font-weight:800;color:var(--color-text-primary);font-variant-numeric:tabular-nums;">{v}</div>'
                f'<div style="font-size:10px;font-weight:600;color:var(--color-text-muted);margin-top:2px;line-height:1.35;">{l}</div></div>',
                unsafe_allow_html=True,
            )
        st.caption("Behavioural patterns of refund requests in the current scope. Repeat claiming is an investigation signal, not proof of fraud.")

    # ─── Key Insight Banner ───
    top_reason = reasons.iloc[0]["Reason"] if len(reasons) else "No refunds in scope"
    top_reason_share = reasons.iloc[0]["count"] / reasons["count"].sum() * 100 if len(reasons) else 0.0
    busiest_month = m.loc[m["orders"].idxmax(), "Order_Date"].strftime("%b %Y")
    n_high_tier = int((suspects["Risk_Tier"] == "High").sum()) if len(suspects) else 0

    InsightBanner(
        label="Financial impact & actions — computed from the current scope",
        text=f"Flagged customers ({len(suspects):,} accounts) hold <b>{exposure_share:.1f}%</b> of total refund exposure. The most common refund reason is \"{top_reason}\" ({top_reason_share:.1f}% of refunds); busiest month: <b>{busiest_month}</b>.",
        insight=f"Why it matters: exposure is concentrated, not uniform — review effort pointed at the flagged list covers the most refund value per account reviewed.\n\nInvestigate next: open the Customer Risk Review page and start with the High tier ({n_high_tier} accounts) — each carries the strongest evidence.",
    )

    # ─── Monthly Trend Chart ───
    ChartCard(
        "Monthly order volume vs refund rate (observed data)",
        fig_trend,
        description="Monthly bars show order volume; line shows refund rate. Partial months (Feb, Apr) noted.",
        insight="Refund rate spikes indicate periods needing investigation focus.",
    )

    # ─── Footer ───
    Footer()