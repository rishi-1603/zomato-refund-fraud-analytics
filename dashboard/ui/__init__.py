"""FoodTrust UI Package — Component Library"""

from ui.config import (
    PAGE_CONFIG,
    THEME_CONFIG,
    inject_css,
    apply_theme,
    setup_page,
    PLOTLY_LAYOUT,
    TIER_COLOR_MAP,
    ICONS,
    _inr,
    format_pct,
    format_num,
)

from ui.tokens import *

from ui.components.kpi_card import (
    KPICard,
    KPIRow,
    executive_kpi_cards,
)

from ui.components.badge import (
    TierBadge,
    TierBadgeInline,
    StatusBadge,
    FilterChip,
    ActiveChips,
)

from ui.components.chart_card import (
    ChartCard,
    apply_plotly_theme,
    standard_chart_config,
    bar_chart,
    line_chart,
    dual_axis_chart,
    concentration_chart,
    tier_distribution_chart,
    city_refund_chart,
)

from ui.components.nav_bar import (
    NavBar,
    NavItem,
    simple_nav_bar,
)

from ui.components.filter_bar import (
    FilterBar,
    FilterConfig,
    foodtrust_global_filters,
    foodtrust_investigation_filters,
    build_active_chips,
)

from ui.components.page_header import (
    PageHeader,
    InsightBanner,
    Footer,
    EmptyState,
    BrandHeader,
)

from ui.components.data_table import (
    DataTable,
    ColumnConfig,
    SimpleTable,
    format_df_for_display,
    review_queue_table,
    executive_summary_table,
    tier_summary_table,
)

from ui.components.chart_card import ChartCard

# ─── Convenience: All exports ───
__all__ = [
    # Config
    "PAGE_CONFIG",
    "THEME_CONFIG",
    "inject_css",
    "apply_theme",
    "setup_page",
    "PLOTLY_LAYOUT",
    "TIER_COLOR_MAP",
    "ICONS",
    "_inr",
    "format_pct",
    "format_num",
    # Tokens (all from tokens.py)
    # Components
    "KPICard",
    "KPIRow",
    "executive_kpi_cards",
    "TierBadge",
    "TierBadgeInline",
    "StatusBadge",
    "FilterChip",
    "ActiveChips",
    "ChartCard",
    "apply_plotly_theme",
    "standard_chart_config",
    "bar_chart",
    "line_chart",
    "dual_axis_chart",
    "concentration_chart",
    "tier_distribution_chart",
    "city_refund_chart",
    "NavBar",
    "NavItem",
    "simple_nav_bar",
    "FilterBar",
    "FilterConfig",
    "foodtrust_global_filters",
    "foodtrust_investigation_filters",
    "build_active_chips",
    "PageHeader",
    "InsightBanner",
    "Footer",
    "EmptyState",
    "BrandHeader",
    "DataTable",
    "ColumnConfig",
    "SimpleTable",
    "format_df_for_display",
    "review_queue_table",
    "executive_summary_table",
    "tier_summary_table",
]