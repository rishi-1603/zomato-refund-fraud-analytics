"""FoodTrust — Zomato Refund Risk & Operations Analytics (New Architecture)

Five analytical pages:
1. Executive Overview    — Primary KPIs, trends, review queue snapshot
2. Refund Analysis       — Concentration, amounts, volume-band context
3. Customer Risk Review  — Explain a flag, baselines, review list, AI investigation
4. Review Operations     — Review prioritization, capacity planning, analyst workflow
5. Data & Methodology    — Provenance, validation, KPI definitions, limitations

Run: streamlit run dashboard/app_new.py
"""

import os
from pathlib import Path
import pandas as pd
import numpy as np
import streamlit as st

# ─── UI Setup ───
from ui import (
    setup_page,
    PAGE_CONFIG,
    inject_css,
    ICON_LOGO,
    TIER_COLORS,
    BAND_LABELS,
)

# ─── Data & Logic Imports ───
_REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = str(_REPO_ROOT / "data" / "processed" / "zomato_with_refunds.csv")
TRUTH_PATH = str(_REPO_ROOT / "data" / "processed" / "ground_truth_customer_risk.csv")
METRICS_PATH = str(_REPO_ROOT / "data" / "metrics.json")

RISK_WEIGHTS = {
    "Refund_Rate": 0.40,
    "Reason_Repetition_Rate": 0.30,
    "Refunds_Per_Day": 0.20,
    "Avg_Reason_Length": 0.10,
}

MIN_ORDERS_THRESHOLD = 5
MIN_REFUND_RATE_PCT = 30

try:
    from kpi_engine import (
        BAND_LABELS as _BAND_LABELS,
        apply_global_filters,
        band_refund_rates,
        compute_kpis,
        load_metric_definitions,
        volume_band,
    )
except ImportError:
    import sys
    sys.path.insert(0, str(_REPO_ROOT))
    from kpi_engine import (
        BAND_LABELS as _BAND_LABELS,
        apply_global_filters,
        band_refund_rates,
        compute_kpis,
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

# ─── Page Imports ───
from pages.executive import page_executive
# from pages.refunds import page_refunds
# from pages.risk_review import page_risk_review
# from pages.operations import page_operations
# from pages.methodology import page_methodology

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
    """Build the customer risk table with all signals."""
    from sklearn.preprocessing import MinMaxScaler

    customer_stats = orders.groupby("Customer_ID").agg(
        Total_Orders=("ID", "count"),
        Total_Refunds=("Refund_Requested", "sum"),
        Total_Refund_Amount=("Refund_Amount", "sum"),
    ).reset_index()
    customer_stats["Refund_Rate"] = (
        customer_stats["Total_Refunds"] / customer_stats["Total_Orders"] * 100
    ).round(2)

    flagged = customer_stats[
        (customer_stats["Total_Orders"] >= MIN_ORDERS_THRESHOLD)
        & (customer_stats["Refund_Rate"] > MIN_REFUND_RATE_PCT)
    ].copy()

    if flagged.empty:
        for col in ("Reason_Repetition_Rate", "Avg_Reason_Length", "Days_Span",
                    "Refunds_Per_Day", "Fraud_Risk_Score", "Last_Order_Date", "City"):
            flagged[col] = pd.Series(dtype="float64")
        flagged["Risk_Tier"] = pd.Series(dtype="object")
        return flagged

    refund_df = orders[orders["Refund_Requested"] == True].copy()
    refund_df["Reason_Length"] = refund_df["Refund_Reason"].str.len()

    def top_reason_rate(group: pd.DataFrame) -> float:
        if len(group) == 0:
            return 0.0
        counts = group["Refund_Reason"].value_counts()
        return round(counts.iloc[0] / len(group) * 100, 2)

    reason_repetition = (
        refund_df.groupby("Customer_ID")[["Refund_Reason"]]
        .apply(top_reason_rate)
        .reset_index(name="Reason_Repetition_Rate")
    )
    avg_reason_length = refund_df.groupby("Customer_ID").agg(
        Avg_Reason_Length=("Reason_Length", "mean")
    ).reset_index()
    timeline = refund_df.groupby("Customer_ID").agg(
        First_Refund=("Order_Date", "min"),
        Last_Refund=("Order_Date", "max"),
        Refund_Count=("Refund_Requested", "count"),
    ).reset_index()
    timeline["Days_Span"] = (timeline["Last_Refund"] - timeline["First_Refund"]).dt.days
    timeline["Refunds_Per_Day"] = (
        timeline["Refund_Count"] / (timeline["Days_Span"] + 1)
    ).round(4)

    flagged = flagged.merge(reason_repetition, on="Customer_ID", how="left")
    flagged = flagged.merge(avg_reason_length, on="Customer_ID", how="left")
    flagged = flagged.merge(
        timeline[["Customer_ID", "Days_Span", "Refunds_Per_Day"]],
        on="Customer_ID", how="left",
    )
    flagged[list(RISK_WEIGHTS)] = flagged[list(RISK_WEIGHTS)].fillna(0)

    flagged = flagged.reset_index(drop=True)
    flagged["Fraud_Risk_Score"] = 0.0
    if len(flagged):
        from sklearn.preprocessing import MinMaxScaler
        scaler = MinMaxScaler(feature_range=(0, 100))
        scaled = scaler.fit_transform(flagged[list(RISK_WEIGHTS)])
        scaled_df = pd.DataFrame(scaled, columns=[f"Score_{c}" for c in RISK_WEIGHTS])
        flagged["Fraud_Risk_Score"] = sum(
            scaled_df[f"Score_{col}"] * weight for col, weight in RISK_WEIGHTS.items()
        ).round(2)

    flagged["Risk_Tier"] = pd.cut(
        flagged["Fraud_Risk_Score"],
        bins=[-1, 40, 70, 100],
        labels=["Low", "Medium", "High"],
    )

    latest_order = orders.groupby("Customer_ID")["Order_Date"].max().rename("Last_Order_Date")
    latest_city = orders.sort_values("Order_Date").groupby("Customer_ID")["City"].last().rename("City")
    flagged = flagged.merge(latest_order, on="Customer_ID", how="left")
    flagged = flagged.merge(latest_city, on="Customer_ID", how="left")

    return flagged.sort_values("Fraud_Risk_Score", ascending=False).reset_index(drop=True)


# ─── Main App ───

def main():
    # Setup page config, theme, CSS
    setup_page()

    # Wire API keys from Streamlit secrets
    try:
        if "GOOGLE_API_KEY" in st.secrets and not os.environ.get("GOOGLE_API_KEY"):
            os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]
        if "OPENAI_API_KEY" in st.secrets and not os.environ.get("OPENAI_API_KEY"):
            os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
    except Exception:
        pass

    # Load data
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
        # Brand
        st.markdown(
            f"""
            <div style="display:flex;gap:10px;align-items:center;padding:4px 4px 12px;border-bottom:1px solid var(--color-border);margin-bottom:12px;">
              <div style="width:40px;height:40px;border-radius:10px;flex-shrink:0;
                background:linear-gradient(135deg,#2F81F7,#7C3AED);
                display:flex;align-items:center;justify-content:center;
                font-weight:900;font-size:18px;color:#fff;">FT</div>
              <div>
                <div style="font-size:14px;font-weight:800;color:var(--color-text-primary);line-height:1.2;">FoodTrust</div>
                <div style="font-size:11px;color:var(--color-text-muted);margin-top:2px;">Refund & Trust Intelligence</div>
              </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown(
            f"""
            <div style="font-size:11px;color:var(--color-text-muted);background:var(--color-bg);border:1px solid var(--color-border);border-radius:8px;padding:8px 10px;margin-bottom:12px;line-height:1.5;">
              📅 <b>{period_label}</b><br>
              {len(orders):,} orders · {n_refunds:,} refunds<br>
              <span style="color:var(--color-text-muted)">Synthetic refund layer — disclosed</span></div>
            """, unsafe_allow_html=True)

        # Global Filters
        st.markdown("**Filters**")

        all_city_types = sorted(orders["City"].dropna().unique().tolist())
        selected_cities = st.multiselect(
            "City type", all_city_types, default=all_city_types,
            help="Order-level city type — applies to every page.", key="f_city"
        )
        selected_bands = st.multiselect(
            "Customer volume band", BAND_LABELS, default=BAND_LABELS,
            help="1-2 / 3-5 / 6-10 / 11-20 / 21+ orders (customer-level) — applies to every page.", key="f_band"
        )

        city_subset = selected_cities if len(selected_cities) < len(all_city_types) else None
        band_subset = selected_bands if len(selected_bands) < len(BAND_LABELS) else None

        orders_f = apply_global_filters(orders, city_subset, band_subset)
        suspects_scope = suspects
        if city_subset:
            suspects_scope = suspects_scope[suspects_scope["City"].isin(city_subset)]
        if band_subset:
            suspects_scope = suspects_scope[suspects_scope["Total_Orders"].apply(
                lambda x: "1-2 orders" if x <= 2 else ("3-5 orders" if x <= 5 else ("6-10 orders" if x <= 10 else ("11-20 orders" if x <= 20 else "21+ orders")))
            ).isin(band_subset)]

        # Investigation filters
        st.markdown("**Investigation filters**")
        min_date = suspects["Last_Order_Date"].min().date()
        max_date = suspects["Last_Order_Date"].max().date()
        date_range = st.date_input("Last order date range", value=(min_date, max_date),
                                   min_value=min_date, max_value=max_date, key="f_date")
        risk_tiers = st.multiselect("Risk tier", ["Low", "Medium", "High"],
                                    default=["Low", "Medium", "High"], key="f_tier")

        filtered = suspects_scope[suspects_scope["Risk_Tier"].isin(risk_tiers)]
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start, end = date_range
            filtered = filtered[(filtered["Last_Order_Date"].dt.date >= start) & (filtered["Last_Order_Date"].dt.date <= end)]

        # Active filter chips
        chips = []
        if len(selected_cities) < len(all_city_types):
            chips.append(f"City: {', '.join(selected_cities) if selected_cities else 'none'}")
        if len(selected_bands) < len(BAND_LABELS):
            chips.append(f"Volume band: {', '.join(selected_bands) if selected_bands else 'none'}")
        if len(risk_tiers) < 3:
            chips.append(f"Tier: {', '.join(risk_tiers) if risk_tiers else 'none'}")

        html = "".join(
            f'<span style="font-size:11px;font-weight:600;color:var(--color-primary);background:rgba(47, 166, 255,.12);border:1px solid rgba(47, 166, 255,.3);border-radius:999px;padding:3px 10px;">{c}</span>'
            for c in chips
        ) if chips else \
            '<span style="font-size:11px;color:var(--color-text-muted);">No filters active — full dataset in scope</span>'

        st.markdown(
            f'<div style="margin-top:2px;"><div style="font-size:10px;font-weight:700;letter-spacing:.07em;color:var(--color-text-muted);text-transform:uppercase;margin-bottom:4px;">Active scope</div><div style="display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 4px;">{html}</div></div>',
            unsafe_allow_html=True
        )

        if st.button("↺ Reset all filters", help="Restore the full dataset into scope.", use_container_width=True):
            for _k in ("f_city", "f_band", "f_tier", "f_date"):
                st.session_state.pop(_k, None)
            st.rerun()

        with st.expander("📖 Methodology & how to read this"):
            st.markdown(
                "- **Refund rate** = refunded orders ÷ total orders (current scope)\n"
                "- **Flag eligibility**: ≥5 orders AND refund rate >30% — "
                "*a flag means review, never a guilt verdict*\n"
                "- **Risk score**: a simple weighted formula — refund rate 40% · "
                "reason repetition 30% · refunds/day 20% · reason length 10% "
                "([methodology](https://github.com/rishi-1603/zomato-refund-fraud-analytics/"
                "blob/main/docs/risk_scoring_methodology.md))\n"
                "- **Validation**: the score is checked against known test cases "
                "(the data is synthetic, disclosed)\n"
                "- **Data**: seeded/synthetic Zomato-style delivery data — disclosed "
                "in the README"
            )

    # ─── Navigation ───
    from ui.components.nav_bar import simple_nav_bar
    from ui.tokens import BAND_LABELS

    nav_items = ["1 Overview", "2 Refunds", "3 Risk review", "4 Operations", "5 Method"]

    if "nav_page" not in st.session_state:
        st.session_state.nav_page = 0

    simple_nav_bar(nav_items, st.session_state.nav_page, lambda i: st.session_state.update({"nav_page": i}))

    st.markdown("---")

    page = st.session_state.nav_page

    if page == 0:
        from pages.executive import page_executive
        page_executive(orders_f, suspects_scope, load_truth(TRUTH_PATH), None)
    elif page == 1:
        from pages.refunds import page_refunds
        page_refunds(orders_f, suspects_scope, orders)
    elif page == 2:
        from pages.risk_review import page_risk_review
        page_risk_review(suspects_scope, filtered)
    elif page == 3:
        from pages.operations import page_operations
        page_operations(filtered, city_subset, band_subset, risk_tiers)
    elif page == 4:
        from pages.methodology import page_methodology
        page_methodology(orders_f, suspects_scope)

    # Footer
    from ui.components.page_header import Footer
    Footer()


if __name__ == "__main__":
    main()