# FoodTrust — Design System

**Version:** 1.0  
**Date:** 2026-12-07  
**Status:** Draft — to be implemented Day 1-2  
**Theme:** Light Enterprise (clean, professional, accessible)  
**Reference:** Current dark theme → migrate to light with restrained accents

---

## Design Philosophy

> **Clean enterprise analytics product. Human-centred, calm, precise, trustworthy.**

Not a generic Streamlit template. Not a flashy AI dashboard. A professional risk operations interface that could ship as a real B2B SaaS product.

---

## Color System

### Light Theme (Primary)

| Token | Hex | Usage | Contrast (AA/AAA) |
|-------|-----|-------|-------------------|
| `color.bg` | `#FAFAFA` | Page background | — |
| `color.surface` | `#FFFFFF` | Cards, panels | — |
| `color.surface-hover` | `#F5F5F5` | Card hover | — |
| `color.border` | `#E0E0E0` | Dividers, input borders | — |
| `color.border-strong` | `#CCCCCC` | Focus rings, active states | — |
| `color.text-primary` | `#1A1A2E` | Headings, primary text | 14.2:1 / 10.7:1 |
| `color.text-secondary` | `#4A4A6A` | Body text, labels | 7.8:1 / 5.9:1 |
| `color.text-muted` | `#8B8BA8` | Captions, placeholders | 4.2:1 / 3.1:1 |
| `color.text-inverse` | `#FFFFFF` | On primary/dark surfaces | — |

### Accent Colors (Semantic)

| Token | Hex | Usage | Contrast on White |
|-------|-----|-------|-------------------|
| `color.primary` | `#2F81F7` | Primary actions, links, focus | 4.8:1 |
| `color.primary-hover` | `#1E6FD9` | Hover state | 5.2:1 |
| `color.accent` | `#E23744` | Risk High, critical alerts | 4.5:1 |
| `color.accent-soft` | `#FEE2E2` | High tier backgrounds | — |
| `color.warning` | `#D29922` | Risk Medium, warnings | 3.8:1* |
| `color.warning-soft` | `#FEF3C7` | Medium tier backgrounds | — |
| `color.success` | `#3FB950` | Risk Low, success states | 4.1:1 |
| `color.success-soft` | `#DCFCE7` | Low tier backgrounds | — |
| `color.info` | `#0D9488` | Secondary accent, info | 4.3:1 |

> *Warning on white fails AAA for small text — use `color.warning-soft` background or increase font size.

### Tier Mapping

| Tier | Text Color | Background | Border | Badge |
|------|------------|------------|--------|-------|
| High | `#E23744` | `#FEE2E2` | `#FECACA` | `color.accent` |
| Medium | `#D29922` | `#FEF3C7` | `#FDE68A` | `color.warning` |
| Low | `#3FB950` | `#DCFCE7` | `#BBF7D0` | `color.success` |

### Dark Theme (Future / Optional)

| Token | Hex |
|-------|-----|
| `color.bg` | `#0D1117` |
| `color.surface` | `#161B22` |
| `color.border` | `#30363D` |
| `color.text-primary` | `#E6EDF3` |
| `color.primary` | `#58A6FF` |
| `color.accent` | `#F85149` |
| `color.warning` | `#D29922` |
| `color.success` | `#3FB950` |

---

## Typography Scale

| Token | Size | Weight | Line Height | Usage |
|-------|------|--------|-------------|-------|
| `text-display` | 32px | 800 | 1.15 | Page titles (rare) |
| `text-h1` | 24px | 800 | 1.2 | Page headers |
| `text-h2` | 20px | 700 | 1.25 | Section headers |
| `text-h3` | 16px | 600 | 1.35 | Sub-section headers |
| `text-body-lg` | 16px | 400 | 1.5 | Primary body text |
| `text-body` | 14px | 400 | 1.5 | Standard body |
| `text-body-sm` | 13px | 400 | 1.5 | Secondary text |
| `text-caption` | 12px | 400 | 1.4 | Captions, help text |
| `text-label` | 11px | 600 | 1.4 | Form labels, KPI labels |
| `text-micro` | 10px | 700 | 1.3 | Badges, chips, uppercase labels |

**Font Stack:** `'Inter', 'Segoe UI Variable', 'Segoe UI', system-ui, sans-serif`

---

## Spacing Scale

| Token | Value | Usage |
|-------|-------|-------|
| `space-0` | 0 | Reset |
| `space-1` | 4px | Tight gaps |
| `space-2` | 8px | Standard gap |
| `space-3` | 12px | Component internal |
| `space-4` | 16px | Standard spacing |
| `space-5` | 24px | Section spacing |
| `space-6` | 32px | Major sections |
| `space-7` | 48px | Page-level |
| `space-8` | 64px | Hero sections |

---

## Border Radius

| Token | Value | Usage |
|-------|-------|-------|
| `radius-none` | 0 | Tables, full-width |
| `radius-sm` | 4px | Inputs, badges |
| `radius-md` | 8px | Cards, buttons |
| `radius-lg` | 12px | Modals, panels |
| `radius-xl` | 16px | Hero cards |
| `radius-full` | 9999px | Pills, avatars |

---

## Shadows

| Token | Value | Usage |
|-------|-------|-------|
| `shadow-none` | none | Flat |
| `shadow-sm` | `0 1px 2px rgba(0,0,0,0.04)` | Cards, default |
| `shadow-md` | `0 4px 12px rgba(0,0,0,0.08)` | Hover, dropdowns |
| `shadow-lg` | `0 8px 24px rgba(0,0,0,0.12)` | Modals, popovers |
| `shadow-focus` | `0 0 0 3px color.primary@0.3` | Focus rings |

---

## Component Specifications

### KPICard

```python
KPICard(
    label: str,           # "Delivery orders"
    value: str,           # "45,584"
    sub: str = "",        # "vs prev month"
    note: str = "",       # "Observed orders in scope"
    icon: str = "",       # "🛒" or emoji
    accent_color: str = color.primary,
    trend: str = "",      # "+2.1%" or "-1.3%"
    trend_good: bool = True,
)
```

**Variants:**
- Default: 4-col grid (≥1024), 2-col (640-1024), 1-col (<640)
- Compact: smaller padding, 18px value font
- With trend chip: colored `trend` with ▲/▼

---

### ChartCard

```python
ChartCard(
    title: str,
    figure: plotly.graph_objects.Figure,
    description: str = "",      # Accessible description
    insight: str = "",          # Key takeaway
    height: int = 360,
    actions: list = [],         # Download, fullscreen
)
```

**Accessibility Requirements:**
- `figure.update_layout(title=dict(text=title))` — title in chart
- `description` → `aria-describedby` on chart container
- `insight` → visually hidden but screen-reader accessible

---

### DataTable

```python
DataTable(
    data: pd.DataFrame,
    columns: list[ColumnConfig] = None,
    sortable: bool = True,
    filterable: bool = True,
    page_size: int = 20,
    max_height: int = 500,
    sticky_header: bool = True,
    row_click: callable = None,
)
```

**ColumnConfig:**
```python
ColumnConfig(
    key: str,
    label: str,
    format: str = None,         # "₹{:,.0f}", "{:.1f}%", etc.
    width: str = None,          # "120px", "auto"
    sortable: bool = True,
    align: str = "left",        # left, center, right
)
```

---

### NavBar

```python
NavBar(
    items: list[NavItem],
    active: int,
    on_change: callable,
    responsive: bool = True,    # Hamburger on <1024px
)
```

**NavItem:**
```python
NavItem(
    label: str,           # "1 Overview"
    icon: str = None,     # Optional leading icon
    badge: str = None,    # Optional count
)
```

**Responsive Behavior:**
- ≥1024px: 5-button horizontal bar
- 640-1024px: Scrollable horizontal bar
- <640px: Hamburger → drawer with full labels

---

### FilterBar

```python
FilterBar(
    filters: list[FilterConfig],
    active_chips: list[str],
    on_change: callable,
    on_reset: callable,
    layout: str = "sidebar",  # "sidebar" | "inline"
)
```

**FilterConfig:**
```python
FilterConfig(
    key: str,
    label: str,
    type: str,              # "multiselect", "select", "date_range", "slider"
    options: list = None,
    default: any = None,
    help: str = None,
)
```

---

## Plotly Chart Theme

```python
PLOTLY_THEME = dict(
    template="plotly_white",
    height=360,
    margin=dict(l=56, r=32, t=62, b=52),
    title_font=dict(size=15, color=color.text-primary, family=font_stack),
    font=dict(family=font_stack, size=12, color=color.text-secondary),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    hoverlabel=dict(
        bgcolor=color.surface,
        font_size=12,
        font_color=color.text-primary,
        bordercolor=color.border,
        font_family=font_stack
    ),
    hovermode="closest",
    xaxis=dict(
        gridcolor=color.border,
        zerolinecolor=color.border,
        showgrid=True,
        title_font=dict(color=color.text-secondary),
        tickfont=dict(color=color.text-secondary, size=11),
        automargin=True
    ),
    yaxis=dict(
        gridcolor=color.border,
        zerolinecolor=color.border,
        showgrid=True,
        title_font=dict(color=color.text-secondary),
        tickfont=dict(color=color.text-secondary, size=11),
        automargin=True
    ),
    legend=dict(
        bgcolor="rgba(255,255,255,0.95)",
        bordercolor=color.border,
        borderwidth=1,
        font=dict(color=color.text-secondary, size=11),
        bgcolor_rgba="255,255,255,0.95"
    ),
    colorway=[
        color.primary,      # #2F81F7
        color.accent,       # #E23744
        color.warning,      # #D29922
        color.success,      # #3FB950
        color.info,         # #0D9488
        "#A78BFA",          # violet
        "#EC4899",          # pink
        "#F59E0B",          # amber
    ],
    # Categorical colors for tier charts
    color_discrete_map={
        "High": color.accent,
        "Medium": color.warning,
        "Low": color.success,
    }
)
```

**Accessibility Additions:**
- Every chart: `title` in layout (not just card title)
- Axis titles required: `xaxis_title`, `yaxis_title`
- Hover template with units: `₹%{y:,.0f}`, `%{x:.1f}%`
- No dual-axis unless essential — if used, label both axes clearly

---

## Chart Color Mapping (Semantic)

| Data Type | Color |
|-----------|-------|
| Primary metric | `color.primary` |
| Refund / Risk / Alert | `color.accent` |
| Warning / Medium | `color.warning` |
| Success / Low | `color.success` |
| Info / Secondary | `color.info` |
| Neutral / Baseline | `color.border` |

---

## Icon System

| Token | SVG / Emoji | Usage |
|-------|-------------|-------|
| `icon-logo` | FT monogram | Brand |
| `icon-orders` | 🛒 | Orders |
| `icon-refunds` | ↩ | Refunds |
| `icon-rupee` | ₹ | Currency |
| `icon-shield` | 🛡 | Flagged |
| `icon-warning` | ⚠ | Exposure |
| `icon-chart` | 📊 | Analytics |
| `icon-user` | 👤 | Customer |
| `icon-filter` | 🔍 | Filters |
| `icon-export` | ⬇ | Export |
| `icon-search` | 🔎 | Search |
| `icon-calendar` | 📅 | Date |
| `icon-tier-high` | ● | High (red) |
| `icon-tier-med` | ● | Medium (amber) |
| `icon-tier-low` | ● | Low (green) |

---

## Animation & Motion

| Token | Value | Usage |
|-------|-------|-------|
| `motion-fast` | 150ms ease-out | Button hover, chip appear |
| `motion-base` | 250ms ease-out | Card hover, drawer slide |
| `motion-slow` | 350ms ease-out | Modal, drawer |
| `motion-easing` | `cubic-bezier(0.4, 0, 0.2, 1)` | Standard |

**Reduced Motion:** Respect `prefers-reduced-motion: reduce` — disable all transitions.

---

## Responsive Breakpoints

| Breakpoint | Width | Layout Changes |
|------------|-------|----------------|
| `xl` | ≥1280px | 4-col KPI, 2-col charts, 5-btn nav |
| `lg` | 1024-1279px | 4-col KPI, 2-col charts, scroll nav |
| `md` | 768-1023px | 2-col KPI, 1-col charts, hamburger nav |
| `sm` | 640-767px | 2-col KPI, 1-col charts, hamburger nav |
| `xs` | <640px | 1-col KPI, 1-col charts, hamburger nav |

---

## Accessibility Checklist

- [ ] All interactive elements: focus visible (`outline: 2px solid color.primary`)
- [ ] Color not sole conveyor of meaning (tier badges: text + color + icon)
- [ ] Contrast ≥4.5:1 for text, ≥3:1 for UI elements
- [ ] All images/charts: accessible descriptions
- [ ] Form inputs: labels, error messages, autocomplete
- [ ] Keyboard navigation: Tab order logical, focus trapped in modals
- [ ] ARIA labels on icon-only buttons
- [ ] Live regions for dynamic content (filter results, loading)
- [ ] Skip link for main content
- [ ] Language attribute on HTML

---

## Implementation Mapping

| Token | CSS Variable | Python Constant |
|-------|--------------|-----------------|
| `color.primary` | `--color-primary` | `C_PRIMARY` |
| `color.accent` | `--color-accent` | `C_ACCENT` |
| `color.warning` | `--color-warning` | `C_WARN` |
| `color.success` | `--color-success` | `C_GOOD` |
| `space-4` | `--space-4` | `SPACE_4` |
| `radius-md` | `--radius-md` | `RADIUS_MD` |

---

## File Structure (Proposed)

```
dashboard/
├── ui/
│   ├── __init__.py
│   ├── tokens.py           # All design tokens as Python constants
│   ├── components/
│   │   ├── __init__.py
│   │   ├── kpi_card.py
│   │   ├── chart_card.py
│   │   ├── data_table.py
│   │   ├── nav_bar.py
│   │   ├── filter_bar.py
│   │   ├── badge.py
│   │   └── empty_state.py
│   ├── charts.py           # Plotly theme + chart wrappers
│   └── css/
│       ├── variables.css   # CSS custom properties
│       ├── components.css  # Component styles
│       └── utilities.css   # Spacing, typography, responsive
├── pages/
│   ├── __init__.py
│   ├── executive.py
│   ├── refunds.py
│   ├── risk_review.py
│   ├── operations.py
│   └── methodology.py
├── app.py                  # Thin shell: config, routing, shell
├── config.py               # Streamlit config + theme
└── utils.py                # Shared helpers
```

---

## Migration Checklist

- [ ] Create `ui/tokens.py` from this document
- [ ] Extract CSS to `.streamlit/config.toml` + `ui/css/`
- [ ] Build `ui/components/` — KPICard, ChartCard, DataTable, NavBar, FilterBar, Badge
- [ ] Wrap Plotly in `ui/charts.py` with `ChartCard`
- [ ] Split `app.py` → `pages/` + thin `app.py` shell
- [ ] Update all 5 pages to use components
- [ ] Add accessibility attributes throughout
- [ ] Test at 4 breakpoints
- [ ] Run full test suite
- [ ] Deploy to Streamlit Cloud → verify

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-07 | Initial design system — light enterprise theme |

---

*This design system replaces the embedded CSS in `inject_css()` and the hardcoded color constants. All components must use tokens from `ui/tokens.py`.*