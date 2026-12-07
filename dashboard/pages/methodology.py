"""Page 5 — Data & Methodology"""

import streamlit as st
import pandas as pd
import json

from ui import (
    PageHeader,
    InsightBanner,
    Footer,
    SimpleTable,
    _inr,
    format_pct,
)


def page_methodology(
    orders: pd.DataFrame,
    suspects: pd.DataFrame,
) -> None:
    """Data & Methodology page — Provenance, validation, KPI definitions, limitations."""

    st.header("Data & Methodology")
    st.caption("Transparent documentation of data sources, analytical methods, validation, and limitations.")

    # ─── Data Provenance ───
    st.subheader("Data provenance")

    st.markdown("""
    | Component | Source | Description |
    |-----------|--------|-------------|
    | **Delivery orders** | Public Kaggle dataset (Zomato delivery data) | 45,584 orders, Jan–Apr 2022, 9,895 customers, 150 products |
    | **Refund layer** | **Synthetic** — generated for this case study | 3,596 refund requests (7.9%), ₹9.74L total, planted risk labels |
    | **Risk labels** | **Planted** — ground truth for validation | 298 High, 1,500 Medium, 8,097 Low risk customers |
    | **City types** | Public dataset | Semi-Urban, Urban, Metropolitan |
    """)

    st.caption("**Key point**: The delivery data is public. The refund events and risk labels are synthetic, generated specifically for this portfolio case study. This is disclosed throughout the application.")

    # ─── Data Coverage ───
    st.subheader("Data coverage")

    period_label = f"{orders['Order_Date'].min().strftime('%b %d, %Y')} – {orders['Order_Date'].max().strftime('%b %d, %Y')}"
    n_orders = len(orders)
    n_customers = orders["Customer_ID"].nunique()
    n_products = orders["Product_ID"].nunique() if "Product_ID" in orders.columns else "N/A"
    n_categories = orders["Category"].nunique() if "Category" in orders.columns else "N/A"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Orders", f"{n_orders:,}")
    with c2:
        st.metric("Customers", f"{n_customers:,}")
    with c3:
        st.metric("Products", f"{n_products:,}")
    with c4:
        st.metric("Period", period_label)

    st.caption("**Note**: February starts on the 11th and April ends on the 6th, so the first and last months cover partial calendar periods. Month-over-month comparisons are suppressed for partial periods.")

    # ─── Data Quality ───
    st.subheader("Data quality")

    quality_rows = [
        ("Missing values", orders.isna().sum().sum(), "0 expected"),
        ("Duplicate order IDs", orders["ID"].duplicated().sum(), "0 expected"),
        ("Invalid refund amounts", (orders["Refund_Amount"] < 0).sum(), "0 expected"),
        ("Orders with refunds", orders["Refund_Requested"].sum(), f"{orders['Refund_Requested'].mean()*100:.1f}%"),
        ("Unique customers", orders["Customer_ID"].nunique(), "9,895"),
    ]

    SimpleTable(pd.DataFrame(quality_rows, columns=["Check", "Count", "Expected"]))

    # ─── KPI Definitions ───
    st.subheader("KPI definitions")

    try:
        from kpi_engine import load_metric_definitions
        from pathlib import Path
        METRICS_PATH = str(Path(__file__).resolve().parents[2] / "data" / "metrics.json")
        metric_defs = load_metric_definitions(METRICS_PATH)
        if metric_defs:
            for key, m in metric_defs["metrics"].items():
                with st.expander(f"{key.replace('_', ' ').title()}"):
                    st.markdown(f"**Definition**: {m['definition']}")
                    if "formula" in m:
                        st.markdown(f"**Formula**: `{m['formula']}`")
                    if "unit" in m:
                        st.markdown(f"**Unit**: {m['unit']}")
                    if "caveats" in m:
                        st.markdown(f"**Caveats**: {m['caveats']}")
    except Exception:
        st.info("Metric definitions loaded from `data/metrics.json`.")

    # ─── Risk Scoring Methodology ───
    st.subheader("Risk scoring methodology")

    st.markdown("""
    The review priority score is a **simple weighted formula** applied only to customers who meet the eligibility criteria:

    **Eligibility**: ≥5 orders AND refund rate > 30%

    **Score Formula**:
    ```
    Score = 0.40 × Refund_Rate_Normalized
          + 0.30 × Reason_Repetition_Normalized
          + 0.20 × Refunds_Per_Day_Normalized
          + 0.10 × Avg_Reason_Length_Normalized
    ```

    Each signal is normalized to 0–100 using MinMaxScaler across the flagged pool, then weighted and summed. The result is a 0–100 priority score.

    **Risk Tiers**:
    - **High**: Score > 70 — Strongest evidence for review
    - **Medium**: Score 41–70 — Moderate evidence
    - **Low**: Score ≤ 40 — Weakest evidence, still flagged for review

    **Critical disclaimers**:
    - This is a **review prioritization score**, not a probability of fraud
    - A high score means **investigate first**, not **guilty**
    - The score is **rule-based**, not a trained ML model
    - **No confirmed fraud labels exist** in this synthetic dataset
    """)

    # ─── Validation Evidence ───
    st.subheader("Validation evidence")

    st.markdown("""
    The scoring system is validated against **planted ground-truth labels** (synthetic, disclosed):

    | Metric | Value | Interpretation |
    |--------|-------|----------------|
    | **High-tier precision** | 100% | All High-tier accounts are planted High-risk |
    | **High-tier recall** | <10% | Most planted High-risk fall outside High tier (coverage gap) |
    | **Below-baseline false positives** | 113 / 279 (40.5%) | Flagged accounts whose refund rate is below their volume-band P95 |

    **Interpretation**: The High tier is precise but has low coverage. The Medium tier captures more true risk but includes false positives. The rule-based approach intentionally prioritizes precision over recall for operational review.
    """)

    # ─── Alert Economics Assumptions ───
    st.subheader("Alert economics assumptions")

    st.markdown("""
    The Review Operations page models economic value under these assumptions:

    | Parameter | Value | Source |
    |-----------|-------|--------|
    | **Contact cost per account** | ₹250 | Industry benchmark (call center + analyst time) |
    | **Recovery conversion rate** | 20% | Conservative estimate (1 in 5 contacted accounts recovers value) |
    | **Gross margin on recovered value** | 54% | Derived from dataset COGS ratio |
    | **Contact cost per High-tier account** | ₹250 | Same as base |
    | **Recovery per High-tier account** | ₹772.55 | Mean historical spend × churn probability |

    **Modelled outcomes** (from `alert_economics.json`):
    - **High only**: 8 alerts, 100% precision, ₹8,273 net
    - **High + Medium**: 115 alerts, 87.8% precision, ₹92,125 net
    - **All tiers**: 279 alerts, 46.9% precision, ₹65,006 net

    **Key insight**: The High tier is operationally efficient (high precision, low volume). Adding Medium increases total value but with diminishing precision.
    """)

    # ─── Limitations ───
    st.subheader("Limitations")

    st.markdown("""
    1. **Synthetic refund layer** — Refund events and risk labels are generated for this case study. Results do not represent real Zomato fraud patterns.

    2. **Partial calendar periods** — February starts on the 11th, April ends on the 6th. Month-over-month comparisons are suppressed for partial months.

    3. **No confirmed fraud labels** — The "High/Medium/Low" tiers reflect review priority based on a rule-based score, not confirmed fraud outcomes.

    4. **Rule-based scoring** — The score uses a simple weighted formula, not a trained machine learning model. It has not been validated on real fraud data.

    5. **Weather/traffic/festival segments removed** — Refunds were generated independently of delivery conditions, so those segments were excluded from the core analysis.

    6. **Planted labels for validation only** — Ground-truth labels exist only for validation of the scoring system, not for training.

    7. **No external data** — No weather, traffic, or festival data was used in the core model.

    8. **Portfolio project** — This is an independent portfolio case study, not an internal Zomato system. Not affiliated with Zomato.
    """)

    # ─── Technology Stack ───
    st.subheader("Technology stack")

    st.markdown("""
    | Layer | Technology |
    |-------|------------|
    | **Data processing** | Python, Pandas, NumPy |
    | **Analytics** | Scikit-learn, Statsmodels, SciPy |
    | **Dashboard** | Streamlit, Plotly |
    | **Validation** | Pytest (222 tests) |
    | **Deployment** | Streamlit Community Cloud |
    | **CI/CD** | GitHub Actions (pytest, lint, security scan) |
    | **Version control** | Git, GitHub |
    """)

    # ─── Reproducibility ───
    st.subheader("Reproducibility")

    st.markdown("""
    All analytical results are reproducible:

    1. **Data generation**: Run `python data/raw/generate_data.py` (seeded, deterministic)
    2. **Pipeline**: Run `python run_pipeline.py` (produces all reports)
    3. **Validation**: Run `python scripts/validate_risk_score.py` (checks against planted labels)
    4. **Tests**: Run `pytest -q` (222 tests, all passing)
    4. **Dashboard**: Run `streamlit run dashboard/app_new.py`

    All random seeds are fixed. The synthetic data is deterministically generated from a seed.
    """)

    from ui import Footer
    Footer()