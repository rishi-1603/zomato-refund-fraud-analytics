"""Page 2 — Refund Analysis"""

import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

from ui import (
    ChartCard,
    concentration_chart,
    city_refund_chart,
    tier_distribution_chart,
    TierBadge,
    KPICard,
    InsightBanner,
    Footer,
    SimpleTable,
    _inr,
    PLOTLY_LAYOUT,
    CHART_TIER_MAP,
)


def page_refunds(
    orders: pd.DataFrame,
    suspects: pd.DataFrame,
    all_orders: pd.DataFrame | None = None,
) -> None:
    """Refund Analysis page — Concentration, amounts, volume-band context."""

    refunds = orders[orders["Refund_Requested"] == True].copy()

    # Pareto concentration
    total = float(orders["Refund_Amount"].sum())
    cust = orders.groupby("Customer_ID")["Refund_Amount"].sum().sort_values(ascending=False)
    n = len(cust)
    cum = (cust.cumsum() / total * 100).values
    x = np.arange(1, n + 1) / n * 100
    k50 = int(np.searchsorted(cum, 50) + 1)
    k80 = int(np.searchsorted(cum, 80) + 1)
    k10 = max(1, int(np.ceil(n * 0.10)))

    # KPI Cards
    st.subheader("Refund concentration at a glance")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Top 10% customers", f"{cum[k10 - 1]:.1f}%", "of total refund value")
    with c2:
        st.metric("50% of refund value", f"top {k50} customers", f"of {n:,}")
    with c3:
        st.metric("80% of refund value", f"top {k80} customers", f"of {n:,}")
    with c4:
        st.metric("Total refund value", f"₹{total:,.0f}", f"{n:,} customers")

    # Pareto Curve
    fig_conc = concentration_chart(x, cum, n, total, k50, k80, cum[k10 - 1])
    ChartCard(
        "Refund value concentration (Pareto / Lorenz)",
        fig_conc,
        description="X-axis: top % of customers. Y-axis: cumulative % of refund value. Diagonal = perfect equality.",
        insight=f"Top {k10}% of customers drive {cum[k10 - 1]:.1f}% of refund value. Concentration is {'high' if cum[k10 - 1] > 50 else 'moderate'}.",
    )

    # Refund amount distribution
    left, right = st.columns(2)
    with left:
        fig = px.histogram(
            orders, x="Refund_Amount", nbins=50,
            title="Refund amount distribution",
            labels={"Refund_Amount": "Refund amount (₹)", "count": "Frequency"}
        )
        fig.update_layout(**PLOTLY_LAYOUT)
        ChartCard(
            "Refund amount distribution",
            fig,
            description="Distribution of individual refund amounts.",
            insight="Most refunds are small; heavy tail indicates high-value outliers.",
        )

    with right:
        reasons = (
            orders[orders["Refund_Requested"] == True]["Refund_Reason"]
            .value_counts().rename_axis("Reason").reset_index(name="count")
        )
        if reasons.empty:
            st.caption("No refunds in scope.")
        else:
            fig = px.bar(reasons, y="Reason", x="count", orientation="h",
                         title="Refund reasons, ranked")
            fig.update_traces(marker_color="#A371F7", text=reasons["count"],
                              textposition="inside", insidetextanchor="end",
                              textfont=dict(color="white", size=12))
            fig.update_layout(**PLOTLY_LAYOUT)
            ChartCard(
                "Refund reasons, ranked",
                fig,
                insight="Top reason drives majority of refunds.",
            )

    # Volume band analysis
    st.subheader("Volume-band context")
    st.caption("Refund rate by customer order-volume band. Uses all orders as denominator (not just refunded).")

    from kpi_engine import band_refund_rates
    rates = band_refund_rates(orders)
    fig = px.bar(rates, x="Volume_Band", y="refund_rate",
                 title="Refund rate by volume band",
                 text="refund_rate", hover_data=["orders", "refunds"])
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", marker_color="#2F81F7")
    fig.update_layout(**PLOTLY_LAYOUT, yaxis_title="Refund rate (%)")
    ChartCard(
        "Refund rate by volume band",
        fig,
        description="Refund rate = refunded orders ÷ total orders in each band.",
        insight="Refund rate is relatively flat across volume bands — no single band dominates risk.",
    )

    # Volume band table
    st.subheader("Volume band detail")
    SimpleTable(rates, formatters={
        "orders": lambda x: f"{x:,}",
        "refunds": lambda x: f"{x:,}",
        "refund_rate": lambda x: f"{x:.1f}%",
    })

    # City analysis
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
    ChartCard(
        "Orders by city type (colour = refund rate)",
        fig,
        description="Bar height = total orders. Color = refund rate.",
        insight="Volume and refund rate vary by city tier.",
    )

    from ui import Footer
    Footer()