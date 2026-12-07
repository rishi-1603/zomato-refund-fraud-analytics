# FoodTrust — Architecture Review

**Date:** 2026-12-07  
**Scope:** Current `dashboard/app.py` → Target component architecture  
**Goal:** Enable Day 2-5 refactor with zero regression

---

## Current Architecture Analysis

### File Structure (Current)

```
dashboard/
├── app.py                 # 2,000+ lines — monolith
├── kpi_engine.py          # Pure business logic (good)
├── decision_history.py    # Pure business logic (good)
├── decision_copilot.py    # AI integration (good)
├── baseline_normalization.py
├── validate_risk_score.py
└── ... (11 analytical scripts in /scripts)
```

### `app.py` Breakdown (2,000 lines)

| Section | Lines | Responsibility | Coupling |
|---------|-------|----------------|----------|
| CSS injection | 58-552 | 494 lines of embedded CSS | None (presentation) |
| Color constants | 73-80 | Design tokens | Used throughout |
| Plotly layout | 82-95 | Chart theme | Used in all pages |
| Helpers | 98-724 | Formatting, risk calc, charts | Mixed logic/presentation |
| `ft_header` | 555-602 | Page header + export | Uses `st.columns` |
| `ft_empty_state` | 604-613 | Empty state | HTML string |
| `ft_footer` | 616-628 | Global footer | HTML string |
| Data loading | 631-724 | Cached loaders + risk table | Business logic |
| Chart helpers | 727-747 | `bar_chart`, `concentration_curve` | Plotly wrappers |
| **Page 1: Executive** | 752-990 | 238 lines | Heavy HTML, inline charts |
| **Page 2: Refunds** | 993-1115 | 122 lines | Pareto, concentration |
| **Page 3: Risk Review** | 1118-1330 | 212 lines | Selectbox, dialog, HTML tables |
| **Page 4: Operations** | 1332-1523 | 191 lines | Capacity, decisions, copilot |
| **Page 5: Methodology** | 1525-1523 | 100 lines | Markdown content |
| **Main shell** | 1526-1691 | 165 lines | Config, sidebar, routing, pages |

---

## Coupling Analysis

| Module | Depends On | Coupled By |
|--------|------------|------------|
| `app.py` → `kpi_engine` | High | Direct import, calls `compute_kpis` |
| `app.py` → `decision_history` | Medium | Calls `render_history` |
| `app.py` → `decision_copilot` | Medium | Calls `ask` |
| `app.py` → `baseline_normalization` | Low | Only in risk review page |
| Pages → CSS constants | High | `C_PRIMARY`, `C_ACCENT`, etc. used in HTML |
| Pages → `PLOTLY_LAYOUT` | High | Direct reference |
| Pages → `inject_css()` | High | Must be called before rendering |

---

## Anti-Patterns Identified

| Pattern | Location | Risk |
|---------|----------|------|
| **HTML-in-Python strings** | 40+ `unsafe_allow_html` calls | XSS risk, unmaintainable, breaks a11y |
| **Repeated KPI card HTML** | 4 variants across pages | Copy-paste drift, inconsistent |
| **Repeated table HTML** | 3 implementations | Different styling, no sorting |
| **CSS as Python string** | `inject_css()` = 494 lines | Unlintable, untestable, no sourcemaps |
| **Business logic in page functions** | Risk calc in `build_customer_risk_table` | Hard to test, reuse |
| **Inline Plotly creation** | 20+ charts inline | No theme consistency, no a11y |
| **Session state scattered** | 12+ `st.session_state` keys | Hard to debug, test |
| **Navigation as inline buttons** | Lines 1659-1665 | Not responsive, no a11y |

---

## Target Architecture

### Principles

1. **Separation of concerns** — Logic in `/scripts`, `/dashboard/*.py`; UI in `/dashboard/ui/`
2. **Component-first** — Reusable components with clear props
3. **Design tokens as code** — Single source of truth in `ui/tokens.py`
4. **Streamlit-native** — Use `st.*` components, minimize `unsafe_allow_html`
5. **Testable** — Pure functions for logic; components render deterministically
6. **Streamlit Cloud compatible** — No external build step

---

## Proposed File Structure

```
dashboard/
├── app.py                      # Thin shell: config, routing, shell (≤100 lines)
├── config.py                   # Streamlit config, theme, page config
├── ui/
│   ├── __init__.py
│   ├── tokens.py               # ALL design tokens (colors, type, spacing, etc.)
│   ├── css/
│   │   ├── variables.css       # CSS custom properties
│   │   ├── components.css      # Component styles
│   │   ├── utilities.css       # Spacing, type, responsive
│   │   └── main.css            # Imports above
│   ├── components/
│   │   ├── __init__.py
│   │   ├── kpi_card.py         # KPICard component
│   │   ├── chart_card.py       # ChartCard wrapper
│   │   ├── data_table.py       # DataTable with sorting/filtering
│   │   ├── nav_bar.py          # Responsive NavBar
│   │   ├── filter_bar.py       # FilterBar + chips
│   │   ├── badge.py            # TierBadge, StatusBadge
│   │   ├── empty_state.py      # EmptyState
│   │   ├── page_header.py      # PageHeader with actions
│   │   ├── insight_banner.py   # InsightBanner
│   │   └── footer.py           # Footer
│   ├── charts.py               # Plotly theme + ChartCard
│   ├── layout.py               # Page shell, sidebar, containers
│   └── utils.py                # UI helpers (formatters, etc.)
├── pages/
│   ├── __init__.py
│   ├── executive.py            # Page 1
│   ├── refunds.py              # Page 2
│   ├── risk_review.py          # Page 3
│   ├── operations.py           # Page 4
│   └── methodology.py          # Page 5
├── data.py                     # Cached loaders (from app.py)
├── risk.py                     # Risk calculation (from app.py)
├── charts.py                   # Chart helpers (from app.py)
└── utils.py                    # Shared helpers (formatters, etc.)
```

---

## Component Specifications

### 1. KPICard (`ui/components/kpi_card.py`)

```python
def KPICard(
    label: str,
    value: str,
    sub: str = "",
    note: str = "",
    icon: str = "",
    accent_color: str = C_PRIMARY,
    trend: str = "",
    trend_good: bool = True,
    compact: bool = False,
) -> None:
    """Renders a KPI card using Streamlit native components."""
    # Uses st.container, st.metric, st.caption
    # No unsafe_allow_html
```

**Replaces:** 4 HTML variants in executive, refunds, operations, methodology

---

### 2. ChartCard (`ui/components/chart_card.py`)

```python
def ChartCard(
    title: str,
    figure: go.Figure,
    description: str = "",
    insight: str = "",
    height: int = 360,
    actions: list[ChartAction] = None,
) -> None:
    """Wraps a Plotly figure with accessible container."""
    # Renders: title (h3), description (sr-only), chart, insight (muted)
    # Adds: download button, fullscreen toggle
```

**Replaces:** Inline `st.plotly_chart` + caption pattern

---

### 3. DataTable (`ui/components/data_table.py`)

```python
def DataTable(
    data: pd.DataFrame,
    columns: list[ColumnConfig] = None,
    sortable: bool = True,
    filterable: bool = True,
    page_size: int = 20,
    max_height: int = 500,
    key: str = None,
) -> None:
    """Wrapper around st.dataframe with consistent config."""
    # Uses st.dataframe with column_config, hide_index
    # Adds: CSV download, column visibility toggle
```

**Replaces:** 3 different table implementations

---

### 4. NavBar (`ui/components/nav_bar.py`)

```python
def NavBar(
    items: list[NavItem],
    active: int,
    on_change: Callable[[int], None],
    responsive: bool = True,
) -> None:
    """Responsive navigation with hamburger on mobile."""
    # ≥1024px: horizontal button bar
    # <1024px: hamburger → drawer
    # Keyboard accessible, ARIA labeled
```

**Replaces:** Lines 1653-1665 inline button bar

---

### 5. FilterBar (`ui/components/filter_bar.py`)

```python
def FilterBar(
    filters: list[FilterConfig],
    active_chips: list[str],
    on_change: Callable,
    on_reset: Callable,
    layout: str = "sidebar",
) -> None:
    """Unified filter experience with active chips."""
    # Single filter system (replaces sidebar + investigation filters)
    # Active chips as interactive pills
    # Presets for common combinations
```

**Replaces:** Sidebar filters (lines 1575-1618) + Investigation filters (1594-1606)

---

### 6. TierBadge (`ui/components/badge.py`)

```python
def TierBadge(tier: str, size: str = "md") -> None:
    """Semantic tier badge: High/Medium/Low with color + text + icon."""
    # Uses design tokens, no hardcoded colors
    # Accessible: text + color + icon
```

**Replaces:** 5+ inline badge implementations

---

## Migration Sequence (Day 2-3)

### Phase 1: Foundation (2 hours)
1. Create `ui/tokens.py` from `DESIGN_SYSTEM.md`
2. Extract CSS to `ui/css/` + `.streamlit/config.toml`
3. Create `ui/charts.py` with Plotly theme + `ChartCard`
4. Create `ui/tokens.py` exports for Python + CSS variables

### Phase 2: Core Components (4 hours)
1. `KPICard` — replace all 4 variants
2. `ChartCard` — wrap all 20+ charts
3. `DataTable` — replace 3 table implementations
4. `TierBadge` — replace 5+ badge implementations

### Phase 3: Layout Components (3 hours)
1. `NavBar` — responsive, accessible
2. `FilterBar` — unified filter UX
3. `PageHeader`, `InsightBanner`, `Footer`
4. `PageShell` — consistent container

### Phase 4: Page Migration (4 hours × 5 pages)
1. `pages/executive.py` — use KPICard, ChartCard, DataTable
2. `pages/refunds.py` — use KPICard, ChartCard, DataTable
3. `pages/risk_review.py` — use NavBar, FilterBar, ChartCard, TierBadge
4. `pages/operations.py` — use KPICard, ChartCard, DataTable
4. `pages/methodology.py` — use PageHeader, markdown sections

### Phase 5: Shell + Routing (2 hours)
1. `config.py` — Streamlit config, theme, CSS import
2. `app.py` — thin shell: load data → render NavBar → render active page
3. Update `.streamlit/config.toml` for theme

---

## Testing Strategy

| Layer | Tool | Coverage |
|-------|------|----------|
| Unit (logic) | pytest | `kpi_engine`, `risk`, `charts` helpers |
| Component | pytest + snapshot | `KPICard`, `ChartCard`, `DataTable` render |
| Visual | Playwright | 5 pages × 3 breakpoints = 15 screenshots |
| Accessibility | axe-core (Playwright) | All pages |
| Integration | pytest | Full app load, navigation, filters |

---

## Regression Prevention

| Risk | Mitigation |
|------|------------|
| KPI values change | `test_kpi_engine.py` pins exact values — must pass |
| Chart regression | Snapshot test key figures (Pareto, concentration, monthly) |
| Filter behavior | `test_kpi_engine.py::test_global_filters` |
| Navigation | Playwright: click each nav item, verify page |
| Responsive | Playwright: 4 breakpoints, no horizontal scroll |
| Accessibility | axe-core: 0 violations on all pages |

---

## Rollback Plan

| Step | Action |
|------|--------|
| 1 | `git stash` new components |
| 2 | `git checkout main -- dashboard/app.py` |
| 3 | Deploy original `app.py` |
| 4 | Verify CI green |
| 5 | Re-apply changes incrementally |

---

## Dependencies

| Package | Current | Required | Note |
|---------|---------|----------|------|
| streamlit | 1.58.0 | ≥1.35 | `st.dataframe` column_config, `st.Page` |
| plotly | 5.24.1 | ≥5.20 | Theme, colorway |
| pandas | 2.3.3 | ≥2.0 | Data manipulation |
| playwright | 1.40+ | Dev only | Visual testing |

---

## Day 2 Kickoff Checklist

- [ ] `ui/tokens.py` created from `DESIGN_SYSTEM.md`
- [ ] `ui/charts.py` with `PLOTLY_THEME` + `ChartCard`
- [ ] `KPICard` component working in isolation
- [ ] `DataTable` component working in isolation
- [ ] CSS extracted to `.streamlit/config.toml` + `ui/css/`
- [ ] Original `app.py` backed up (`git tag pre-redesign`)

---

## Success Criteria (End of Day 3)

| Criterion | Target |
|-----------|--------|
| All 5 pages render with new components | ✅ |
| Zero `unsafe_allow_html` in page functions | ✅ |
| All 222 tests pass | ✅ |
| Visual parity at 1440px | ✅ |
| No horizontal scroll at 375px | ✅ |
| axe-core: 0 violations | ✅ |
| CI green | ✅ |