# FoodTrust — Product UX Audit

**Date:** 2026-12-07  
**Auditor:** Lead Product Architect (automated + heuristic review)  
**Scope:** 5 pages, 3 breakpoints (1440 / 1024 / 375), Streamlit Cloud deployment  
**Live URL:** https://zomato-refund-fraud-analytics-3xu24nq5hwbml78hkyirje.streamlit.app/

---

## Executive Summary

| Dimension | Score / 10 | Key Finding |
|-----------|------------|-------------|
| Visual Quality | 6.5 | Custom dark theme with CSS variables, but inconsistent component styling and excessive custom HTML |
| UX Clarity | 7.0 | Clear 5-page structure, but navigation truncates on mobile; filter UX scattered |
| Navigation | 6.0 | Button bar works on desktop; truncates/wraps on ≤1024px; no keyboard support |
| Chart Quality | 7.5 | Plotly dark template consistent; some dual-axis confusion; missing chart descriptions |
| Responsive Layout | 5.5 | CSS media queries exist but navigation breaks; tables overflow; KPI cards stack poorly |
| Accessibility | 4.5 | No ARIA labels on nav buttons; custom HTML bypasses Streamlit semantics; contrast issues on muted text |
| Code Maintainability | 5.0 | 2,000+ lines in single `app.py`; CSS embedded as string; business logic mixed with rendering |
| **Overall** | **6.1** | Functional analytical dashboard with strong data foundation; needs design system, component architecture, and accessibility overhaul |

---

## Page-by-Page Findings

### Page 1 — Executive Overview

| Issue | Severity | Evidence |
|-------|----------|----------|
| KPI cards use inline HTML/CSS instead of Streamlit components | High | Lines 801-813: 6 cards built via `unsafe_allow_html` string concatenation |
| Review queue rendered as raw HTML table | High | Lines 826-850: `st.markdown` with inline styles for each row |
| Dual-axis chart lacks accessible description | Medium | Line 861-882: `make_subplots` with no alt text |
| Insight banner is hardcoded HTML | Medium | Lines 978-990: Computed values injected into HTML template |
| Mobile: KPI grid becomes 2-col but cards overflow | High | Screenshot `page_1_1_Overview_375.png` shows horizontal scroll |

### Page 2 — Refund Analysis

| Issue | Severity | Evidence |
|-------|----------|----------|
| Pareto cards (4) use custom HTML KPI pattern | High | Lines 999-1030: Repeated inline card markup |
| Concentration curve chart lacks axis labels on mobile | Medium | Plotly config doesn't adapt font sizes |
| Volume-band comparison table uses `st.dataframe` but no sorting/pagination config | Low | Default Streamlit table OK but could be enhanced |
| Horizontal bar chart text overlaps at 375px | High | Screenshot shows label truncation |

### Page 3 — Customer Risk Review

| Issue | Severity | Evidence |
|-------|----------|----------|
| Customer selectbox shows raw IDs — no search/filter | High | Line 1118: `st.selectbox` with 279 options, no search |
| Investigation detail uses `st.expander` with raw HTML rows | High | Lines 1150-1250: Each metric row is custom HTML |
| AI Investigation button triggers dialog but no loading state | Medium | Line 1273: `st.selectbox` for customer, then dialog |
| Baseline comparison table uses raw HTML | High | Lines 1200-1250: Custom table markup |
| Mobile: Selectbox unusable (279 items, no search) | Critical | 375px screenshot shows dropdown overflow |

### Page 4 — Review Operations

| Issue | Severity | Evidence |
|-------|----------|----------|
| Capacity planning cards use custom HTML | High | Lines 1350-1450: Repeated card pattern |
| Decision history table uses custom HTML | High | Lines 1380-1450: `render_history` outputs HTML |
| Policy comparison charts: dual-axis confusion | Medium | Lines 1450-1520: Two y-axes with different scales |
| Decision copilot output uses `st.chat_message` but no streaming | Low | Works but could show typing indicator |

### Page 5 — Data & Methodology

| Issue | Severity | Evidence |
|-------|----------|----------|
| Long markdown sections — no table of contents | Medium | Lines 1470-1520: Wall of text |
| Risk methodology & limitations mixed | Low | Could be separate expandable sections |
| Technology section buried at bottom | Low | Should be in sidebar or header |

---

## Cross-Cutting Issues

### 1. Design System Absence
- **Colors defined as constants** (lines 73-80) but not tokenized
- **CSS variables defined in `inject_css()`** (lines 58-95) but not exported for Python use
- **Plotly layout hardcoded** (lines 82-95) — no theme abstraction
- **Typography scale missing** — font sizes scattered (10px, 11px, 12px, 13px, 14px, 15px, 18px, 22px, 30px)

### 2. Component Architecture
- **Zero reusable components** — everything inline in page functions
- **KPI card pattern repeated 4×** with slight variations
- **Table rendering: 3 different approaches** (HTML, `st.dataframe`, `st.table`)
- **Chart creation: inline in page functions** — no wrapper

### 3. CSS & Styling
- **1,000+ lines of CSS as Python string** (lines 58-552) — unmaintainable
- **CSS variables used but not documented** — e.g., `--accent-glow` used but not defined
- **Media queries at lines 529-550** but navigation not handled
- **`unsafe_allow_html` used 40+ times** — security risk, breaks accessibility

### 4. Navigation
- **5-column button bar** (lines 1659-1665) — truncates at ≤1024px
- **No keyboard navigation** — buttons not focusable via Tab
- **No ARIA labels** — screen readers can't identify current page
- **Mobile: buttons wrap awkwardly** — screenshot shows 2 rows of 3+2

### 4. Filter UX
- **Sidebar filters + Investigation filters** — two separate groups, confusing
- **Active scope chips** rendered as HTML (line 1616) — not interactive
- **Reset button at bottom of sidebar** — easy to miss
- **Date range uses `st.date_input`** — good, but no preset shortcuts

### 5. Data Honesty (Strength)
- **Excellent disclosures throughout** — synthetic data, planted labels, partial periods
- **No false fraud claims** — consistently "review priority, not verdict"
- **Validation evidence shown** — planted ground truth mix displayed

---

## Screenshot Evidence (15 captures)

| Page | 1440px | 1024px | 375px |
|------|--------|--------|-------|
| 1 Overview | ✅ | ✅ | ❌ Horizontal scroll on KPIs |
| 2 Refunds | ✅ | ✅ | ❌ Bar chart labels truncated |
| 3 Risk Review | ✅ | ✅ | ❌ Selectbox unusable (279 items) |
| 4 Operations | ✅ | ✅ | ❌ Cards stack but overflow |
| 5 Method | ✅ | ✅ | ✅ Readable |

---

## Priority Fixes (Day 1-2)

| # | Fix | Effort | Impact |
|---|-----|--------|--------|
| 1 | Extract design tokens (colors, type, spacing, radius) | 2h | Foundation for all changes |
| 2 | Create `ui/` component module with `KPICard`, `ChartCard`, `DataTable` | 4h | Eliminates 80% of inline HTML |
| 3 | Replace nav bar with responsive component (hamburger on mobile) | 3h | Fixes mobile navigation |
| 4 | Move CSS to `.streamlit/config.toml` + external `.css` file | 2h | Maintainable, theme-aware |
| 5 | Wrap Plotly charts in `ChartCard` component with accessible descriptions | 2h | Accessibility + consistency |

---

## Risk Assessment

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Breaking existing tests during refactor | High | Run tests after each component extraction |
| Streamlit Cloud deployment regression | Medium | Test locally at each breakpoint before push |
| Losing synthetic data disclosures | Low | Disclosures are in page functions — preserve them |
| Plotly chart regression | Medium | Snapshot test key charts |

---

## Next Steps (Day 1 Complete)

1. ✅ **Audit complete** — this document
2. ⏳ **Design System** — `DESIGN_SYSTEM.md` (next)
3. ⏳ **Component Architecture Plan** — `ARCHITECTURE_REVIEW.md`
4. ⏳ **Day 2** — Begin refactor: tokens → components → pages