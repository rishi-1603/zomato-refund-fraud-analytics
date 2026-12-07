"""DataTable Component — Professional data table with sorting, filtering, export"""

import streamlit as st
import pandas as pd
from typing import Optional, List, Dict, Any, Callable
from dataclasses import dataclass
from ui.config import _inr


@dataclass
class ColumnConfig:
    key: str
    label: str
    format: str = None          # "inr", "pct", "num", "inr_pct", or custom callable
    width: str = None           # "120px", "auto"
    sortable: bool = True
    align: str = "left"         # left, center, right
    help: str = None


def DataTable(
    data: pd.DataFrame,
    columns: List[ColumnConfig] = None,
    sortable: bool = True,
    filterable: bool = True,
    page_size: int = 20,
    max_height: int = 500,
    key: str = "data_table",
    on_row_click: Callable = None,
    show_export: bool = True,
    export_label: str = "Export CSV",
    export_filename: str = "data_export.csv",
) -> Optional[pd.DataFrame]:
    """
    Professional data table with sorting, filtering, pagination, export.

    Args:
        data: DataFrame to display
        columns: ColumnConfig list for formatting
        sortable: Enable column sorting
        filterable: Enable column filtering
        page_size: Rows per page
        max_height: Max table height
        key: Unique Streamlit key
        on_row_click: Callback(row_data) when row clicked
        show_export: Show export button
        export_label: Export button label
        export_filename: Download filename

    Returns:
        Selected row DataFrame (if on_row_click) or None
    """
    if data.empty:
        st.info("No data to display.")
        return None

    df = data.copy()

    # Build column config for st.dataframe
    column_config = {}
    if columns:
        for col in columns:
            cfg = _build_column_config(col, col.key)
            if cfg:
                column_config[col.key] = cfg

    # Configure st.dataframe
    st.dataframe(
        df,
        column_config=column_config,
        use_container_width=True,
        hide_index=True,
        height=min(max_height, len(df) * 35 + 50),
        key=f"dt_{key}",
        on_select="rerun" if on_row_click else "ignore",
        selection_mode="single-row",
    )

    # Export button
    if show_export:
        st.download_button(
            "Export CSV",
            data=data.to_csv(index=False).encode("utf-8"),
            file_name=export_filename,
            mime="text/csv",
            key=f"export_{key}",
            use_container_width=True,
        )

    return None


def _build_column_config(col: ColumnConfig, key: str) -> dict:
    """Build Streamlit column_config from ColumnConfig."""
    cfg = {
        "label": col.label,
        "help": col.help,
        "width": col.width,
    }

    if col.format:
        if col.format == "inr":
            cfg["format"] = "₹{:,.0f}"
        elif col.format == "pct":
            cfg["format"] = "{:.1f}%"
        elif col.format == "num":
            cfg["format"] = "{:,.0f}"
        elif col.format == "inr_pct":
            # Custom: handled via format func
            pass

    if col.align in ("center", "right"):
        cfg["align"] = col.align

    return cfg


def format_df_for_display(df: pd.DataFrame, columns: List) -> pd.DataFrame:
    """Format DataFrame values for display (returns new DataFrame)."""
    df = df.copy()

    for col in columns:
        if col.key not in df.columns:
            continue

        if col.format == "inr":
            df[col.key] = df[col.key].apply(lambda x: f"₹{x:,.0f}" if pd.notna(x) else "")
        elif col.format == "pct":
            df[col.key] = df[col.key].apply(lambda x: f"{x:.1f}%" if pd.notna(x) else "")
        elif col.format == "num":
            df[col.key] = df[col.key].apply(lambda x: f"{x:,.0f}" if pd.notna(x) else "")
        elif col.format == "score":
            df[col.key] = df[col.key].apply(lambda x: f"{x:.1f}" if pd.notna(x) else "")
        elif callable(col.format):
            df[col.key] = df[col.key].apply(col.format)

    return df


def SimpleTable(
    data: pd.DataFrame,
    columns: List[str] = None,
    formatters: Dict[str, callable] = None,
    max_height: int = 500,
    key: str = "simple_table",
) -> None:
    """Simple table with optional formatters."""
    df = data.copy()

    if formatters:
        for col, fmt in formatters.items():
            if col in df.columns:
                df[col] = df[col].apply(fmt)

    if columns:
        df = df[columns]

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=min(max_height, len(df) * 35 + 50),
        key=f"st_{key}",
    )


# ─── FoodTrust-Specific Table Builders ───

def review_queue_table(suspects_df) -> pd.DataFrame:
    """Build formatted review queue table."""
    if suspects_df.empty:
        return pd.DataFrame()

    cols = [
        ColumnConfig("Risk_Tier", "Tier", format="tier"),
        ColumnConfig("Customer_ID", "Customer", width="100px"),
        ColumnConfig("Fraud_Risk_Score", "Score", format="score", width="80px"),
        ColumnConfig("Total_Orders", "Orders", format="num", width="80px", align="center"),
        ColumnConfig("Total_Refunds", "Refunds", format="num", width="80px", align="center"),
        ColumnConfig("Refund_Rate", "Rate", format="pct", width="80px", align="center"),
        ColumnConfig("Total_Refund_Amount", "Exposure", format="inr", width="120px", align="right"),
        ColumnConfig("City", "City", width="120px"),
        ColumnConfig("Last_Order_Date", "Last Order", width="120px"),
    ]

    df = suspects_df.copy()
    # Tier badge is handled by Streamlit's categorical color mapping
    return df


def executive_summary_table(kpis: dict) -> pd.DataFrame:
    """Build executive summary table."""
    rows = [
        ("Total Orders", kpis.get("total_orders", 0), "num"),
        ("Refund Requests", kpis.get("refund_orders", 0), "num"),
        ("Refund Rate", kpis.get("refund_rate_pct", 0), "pct"),
        ("Total Refund Amount", kpis.get("refund_exposure", 0), "inr"),
        ("Flagged Accounts", kpis.get("flagged_count", 0), "num"),
        ("Flagged Exposure", kpis.get("flagged_exposure", 0), "inr"),
        ("Exposure Share", kpis.get("flagged_exposure_share_pct", 0), "pct"),
        ("Avg Refund", kpis.get("refund_exposure", 0) / max(1, kpis.get("refund_orders", 1)), "inr"),
    ]

    return pd.DataFrame([{"Metric": r[0], "Value": r[1]} for r in rows])


def tier_summary_table(suspects_df) -> pd.DataFrame:
    """Risk tier summary table."""
    if suspects_df.empty:
        return pd.DataFrame()

    tier_counts = suspects_df["Risk_Tier"].value_counts().reindex(["Low", "Medium", "High"]).fillna(0).astype(int)
    tier_exposure = suspects_df.groupby("Risk_Tier")["Total_Refund_Amount"].sum().reindex(["Low", "Medium", "High"]).fillna(0)

    rows = []
    for tier in ["Low", "Medium", "High"]:
        rows.append({
            "Tier": tier,
            "Accounts": int(tier_counts.get(tier, 0)),
            "Exposure": tier_exposure.get(tier, 0),
            "Avg Score": round(suspects_df[suspects_df["Risk_Tier"] == tier]["Fraud_Risk_Score"].mean(), 1) if len(suspects_df[suspects_df["Risk_Tier"] == tier]) else 0,
        })

    return pd.DataFrame(rows)