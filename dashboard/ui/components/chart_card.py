"""ChartCard Component — Accessible Plotly chart wrapper"""

import streamlit as st
import plotly.graph_objects as go
from typing import Optional, List, Dict, Any
from ui.config import PLOTLY_LAYOUT


def ChartCard(
    title: str,
    figure: go.Figure,
    description: str = "",
    insight: str = "",
    height: int = 360,
    actions: Optional[List[Dict[str, Any]]] = None,
    key: Optional[str] = None,
    full_width: bool = True,
) -> None:
    """
    Accessible Plotly chart wrapper with consistent styling.

    Args:
        title: Chart title (required for accessibility)
        figure: Plotly figure object
        description: Accessible description (read by screen readers)
        insight: Key takeaway shown below chart
        height: Chart height in pixels
        actions: List of action dicts: {"label": "...", "icon": "...", "callback": fn, "key": "..."}
        key: Unique Streamlit key
        full_width: Use container width
    """
    # Apply consistent Plotly theme
    figure.update_layout(**PLOTLY_LAYOUT)
    figure.update_layout(
        title=dict(text=title, font=dict(size=15, color="#1A1A2E")),
        height=height,
    )

    # Ensure axis titles exist
    if not figure.layout.xaxis.title.text:
        figure.update_xaxes(title_text="")
    if not figure.layout.yaxis.title.text:
        figure.update_yaxes(title_text="")

    desc_id = f"chart-desc-{key}" if key else None

    st.markdown(
        f"""
        <div class="chart-card" role="img" aria-labelledby="{f'chart-title-{key}' if key else ''}" aria-describedby="{desc_id or ''}">
            <div class="chart-header">
                <h3 class="chart-title" id="{f'chart-title-{key}' if key else ''}">{title}</h3>
                <div class="chart-actions">
                    {''.join(_action_btn(a, key) for a in (actions or []))}
                </div>
            </div>
            <p class="chart-description" id="{desc_id or ''}">{description}</p>
            <div class="plotly-container" style="height: {height}px;"></div>
            {f'<p class="chart-insight">{insight}</p>' if insight else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Render Plotly chart in the container
    st.plotly_chart(figure, use_container_width=full_width, key=key)


def _action_btn(action: Dict[str, Any], key: Optional[str]) -> str:
    """Generate action button HTML."""
    action_key = f"{key}_{action['key']}" if key and action.get('key') else action.get('key', '')
    return (
        f'<button class="chart-action-btn" '
        f'data-action="{action_key}" '
        f'title="{action.get("tooltip", action["label"])}" '
        f'aria-label="{action.get("tooltip", action["label"])}">'
        f'{action.get("icon", "⋯")}</button>'
    )


def apply_plotly_theme(fig: go.Figure, height: int = 360, title: str = "") -> go.Figure:
    """Apply FoodTrust theme to any Plotly figure."""
    fig.update_layout(**PLOTLY_LAYOUT)
    fig.update_layout(height=height)
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=15, color="#1A1A2E")))
    return fig


def standard_chart_config(fig: go.Figure, x_title: str = "", y_title: str = "") -> go.Figure:
    """Apply standard axis titles and formatting."""
    if x_title:
        fig.update_xaxes(title_text=x_title)
    if y_title:
        fig.update_yaxes(title_text=y_title)
    return fig


# ─── Standard Chart Types ───

def bar_chart(
    df,
    x: str,
    y: str,
    title: str = "",
    color: str = "#2F81F7",
    horizontal: bool = False,
    text_fmt: callable = None,
    height: int = 360,
) -> go.Figure:
    """Consistent bar chart."""
    import plotly.express as px
    from ui.config import PLOTLY_LAYOUT

    orientation = "h" if horizontal else "v"
    fig = px.bar(df, x=x, y=y, orientation=orientation, title=title)
    fig.update_traces(marker_color=color, marker_line_width=0)
    if text_fmt is not None:
        fig.update_traces(text=df[y].apply(text_fmt), textposition="outside")
    fig.update_layout(**PLOTLY_LAYOUT, height=height)
    return fig


def line_chart(
    df,
    x: str,
    y: str,
    title: str = "",
    color: str = "#2F81F7",
    markers: bool = True,
    height: int = 360,
) -> go.Figure:
    """Consistent line chart."""
    import plotly.express as px
    from ui.config import PLOTLY_LAYOUT

    fig = px.line(df, x=x, y=y, title=title, markers=markers)
    fig.update_traces(line_color=color, line_width=3, marker=dict(size=8, color=color, line=dict(color="#0D1117", width=1)))
    fig.update_layout(**PLOTLY_LAYOUT, height=height)
    return fig


def dual_axis_chart(
    df,
    x: str,
    y_bar: str,
    y_line: str,
    title: str = "",
    bar_name: str = "Orders",
    line_name: str = "Rate (%)",
    bar_color: str = "#2F81F7",
    line_color: str = "#E23744",
    height: int = 360,
) -> go.Figure:
    """Consistent dual-axis chart (bar + line)."""
    from plotly.subplots import make_subplots
    from ui.config import PLOTLY_LAYOUT

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(
        x=df[x], y=df[y_bar], name=bar_name,
        marker_color=bar_color, opacity=0.65,
        text=df[y_bar], textposition="outside", textfont=dict(size=10)
    )
    fig.add_scatter(
        x=df[x], y=df[y_line], name=line_name,
        mode="lines+markers", line=dict(color=line_color, width=3),
        marker=dict(size=8, color=line_color, line=dict(color="#0D1117", width=1)),
        secondary_y=True
    )
    fig.update_layout(title=title, **PLOTLY_LAYOUT, height=height, bargap=0.25)
    fig.update_yaxes(title_text=bar_name, secondary_y=False)
    fig.update_yaxes(title_text=line_name, secondary_y=True)
    return fig


def concentration_chart(
    x, cum, n_cust, total_val, k50, k80, top10_share,
    height: int = 360,
) -> go.Figure:
    """Pareto/Lorenz concentration curve."""
    import plotly.graph_objects as go
    from ui.config import PLOTLY_LAYOUT

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=cum,
        mode="lines",
        line=dict(color="#2F81F7", width=3),
        fill="tozeroy",
        fillcolor="rgba(47, 129, 247, 0.1)",
        name="Cumulative %"
    ))
    # Diagonal reference line
    fig.add_trace(go.Scatter(
        x=[0, 100], y=[0, 100],
        mode="lines",
        line=dict(color="#8B8BA8", width=1, dash="dash"),
        name="Perfect equality"
    ))
    # Annotations
    fig.add_annotation(x=k50, y=50, text=f"50% at top {k50}%", showarrow=True, arrowhead=2, ax=0, ay=-30, font=dict(color="#D29922", size=11))
    fig.add_annotation(x=k80, y=80, text=f"80% at top {k80}%", showarrow=True, arrowhead=2, ax=0, ay=-30, font=dict(color="#E23744", size=11))

    fig.update_layout(
        title="Refund value concentration (Pareto/Lorenz)",
        **PLOTLY_LAYOUT,
        height=height,
        xaxis_title="Top % of customers",
        yaxis_title="Cumulative % of refund value",
    )
    return fig


def tier_distribution_chart(
    tier_counts,
    height: int = 360,
) -> go.Figure:
    """Risk tier distribution bar chart."""
    import plotly.express as px
    from ui.config import CHART_TIER_MAP, PLOTLY_LAYOUT

    tdf = tier_counts.rename_axis("Tier").reset_index(name="Flagged accounts")
    fig = px.bar(
        tdf, x="Tier", y="Flagged accounts", color="Tier",
        category_orders={"Tier": ["Low", "Medium", "High"]},
        color_discrete_map=CHART_TIER_MAP,
        title="Flagged pool by risk tier",
        text="Flagged accounts"
    )
    fig.update_layout(**PLOTLY_LAYOUT, height=height)
    fig.update_traces(textposition="outside", marker_line_width=0)
    return fig


def city_refund_chart(
    city_df,
    height: int = 360,
) -> go.Figure:
    """Orders by city with refund rate color."""
    import plotly.express as px
    from ui.config import PLOTLY_LAYOUT

    fig = px.bar(
        city_df, x="City", y="orders", color="refund_rate",
        color_continuous_scale=["#1E3A8A", "#2F81F7", "#FCA5A5"],
        title="Orders by city type (colour = refund rate)",
        text="orders", hover_data=["refunds", "refund_rate"]
    )
    fig.update_traces(textposition="outside", marker_line_width=0)
    fig.update_layout(**PLOTLY_LAYOUT, height=height, yaxis_title="Orders")
    fig.update_coloraxes(colorbar_title="Refund rate (%)")
    return fig