"""FilterBar Component — Unified filter experience with active chips"""

import streamlit as st
from typing import Callable, List, Optional, Any, Literal
from dataclasses import dataclass
from ui.tokens import BAND_LABELS


@dataclass
class FilterConfig:
    key: str
    label: str
    type: Literal["multiselect", "select", "date_range", "slider", "number"]
    options: List[Any] = None
    default: Any = None
    help: str = None
    min_value: float = None
    max_value: float = None
    step: float = 1.0


def FilterBar(
    filters: List[FilterConfig],
    active_chips: List[str],
    on_change: Callable[[dict], None],
    on_reset: Callable[[], None] = None,
    layout: Literal["sidebar", "inline"] = "sidebar",
    key: str = "filter_bar",
) -> dict:
    """
    Unified filter experience with active chips.

    Features:
    - Single filter system (replaces sidebar + investigation filters)
    - Active chips as interactive pills
    - Presets for common combinations
    - Responsive layout
    """
    filter_key = f"fb_{key}"

    # Initialize filter state
    state_key = f"fb_state_{key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = {
            f.key: f.default for f in filters
        }

    state = st.session_state[state_key]

    # Render filters
    if layout == "sidebar":
        _render_sidebar_filters(filters, state, key)
    else:
        _render_inline_filters(filters, state, key)

    # Active chips
    _render_active_chips(active_chips, key)

    # Reset button
    if on_reset:
        if st.button("Reset all filters", key=f"reset_{key}", use_container_width=True):
            for f in filters:
                state[f.key] = f.default
            st.rerun()

    # Trigger on_change with current state
    on_change(state)

    return state


def _render_sidebar_filters(filters: List, state: dict, key: str) -> None:
    """Render filters in sidebar layout."""
    with st.sidebar:
        st.markdown("**Filters**")

        for f in filters:
            _render_filter_control(f, state, key)

        # Reset button
        st.markdown("---")
        if st.button("Reset all filters", key=f"reset_sidebar_{key}", use_container_width=True):
            for f in filters:
                state[f.key] = f.default
            st.rerun()


def _render_inline_filters(filters: List, state: dict, key: str) -> None:
    """Render filters in inline horizontal layout."""
    st.markdown('<div class="filter-bar">', unsafe_allow_html=True)

    for f in filters:
        st.markdown('<div class="filter-group">', unsafe_allow_html=True)
        st.markdown(f'<div class="filter-label">{f.label}</div>', unsafe_allow_html=True)
        _render_filter_control(f, state, key, inline=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)


def _render_filter_control(f, state: dict, key: str, inline: bool = False) -> None:
    """Render individual filter control based on type."""
    control_key = f"fb_{key}_{f.key}"
    current = state.get(f.key, f.default)

    if f.type == "multiselect":
        options = f.options or []
        default = current if isinstance(current, list) else (f.default or [])
        selected = st.multiselect(
            f.label,
            options,
            default=default,
            help=f.help,
            key=f"{control_key}_ms",
            label_visibility="collapsed" if inline else "visible",
        )
        if selected != current:
            state[f.key] = selected
            st.rerun()

    elif f.type == "select":
        options = f.options or []
        default = current if current in options else (f.default or options[0] if options else None)
        selected = st.selectbox(
            f.label,
            options,
            index=options.index(default) if default in options else 0,
            help=f.help,
            key=f"{control_key}_sel",
            label_visibility="collapsed" if inline else "visible",
        )
        if selected != current:
            state[f.key] = selected
            st.rerun()

    elif f.type == "date_range":
        default = current if isinstance(current, tuple) and len(current) == 2 else (f.default or (None, None))
        date_range = st.date_input(
            f.label,
            value=default,
            min_value=f.min_value,
            max_value=f.max_value,
            key=f"{control_key}_dr",
            label_visibility="collapsed" if inline else "visible",
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            if date_range != current:
                state[f.key] = date_range
                st.rerun()

    elif f.type == "slider":
        min_v = f.min_value or 0
        max_v = f.max_value or 100
        step = f.step or 1
        default = current if current is not None else (f.default or min_v)
        selected = st.slider(
            f.label,
            min_value=min_v,
            max_value=max_v,
            value=default,
            step=step,
            help=f.help,
            key=f"{control_key}_sl",
            label_visibility="collapsed" if inline else "visible",
        )
        if selected != current:
            state[f.key] = selected
            st.rerun()

    elif f.type == "number":
        default = current if current is not None else (f.default or 0)
        selected = st.number_input(
            f.label,
            min_value=f.min_value,
            max_value=f.max_value,
            value=default,
            step=f.step,
            help=f.help,
            key=f"{control_key}_num",
            label_visibility="collapsed" if inline else "visible",
        )
        if selected != current:
            state[f.key] = selected
            st.rerun()


def _render_active_chips(active_chips: List[str], key: str) -> None:
    """Render active filter chips with remove buttons."""
    if not active_chips:
        return

    chip_html = ""
    for chip in active_chips:
        # Extract filter key from chip label if possible
        chip_html += f'<span class="filter-chip">{chip} <span class="remove" data-chip="{chip}" aria-label="Remove {chip}">✕</span></span>'

    st.markdown(
        f'<div class="active-chips">{chip_html}</div>',
        unsafe_allow_html=True,
    )

    # Handle chip removal via session state
    if f"remove_chip_{key}" in st.session_state:
        # This would need JavaScript integration for full interactivity
        pass


def build_active_chips(state: dict, filters: List) -> List[str]:
    """Build active chips list from filter state."""
    chips = []
    for f in filters:
        val = state.get(f.key)
        if val is None or val == f.default:
            continue
        if f.type == "multiselect" and val:
            chips.append(f"{f.label}: {', '.join(val)}")
        elif f.type == "select" and val and val != f.default:
            chips.append(f"{f.label}: {val}")
        elif f.type == "date_range" and isinstance(val, tuple) and val != f.default:
            start, end = val
            if start and end:
                chips.append(f"{f.label}: {start} – {end}")
        elif f.type in ("slider", "number") and val != f.default:
            chips.append(f"{f.label}: {val}")
    return chips


# ─── FoodTrust-Specific Filter Builders ───

def foodtrust_global_filters(orders_df) -> List:
    """Build standard FoodTrust global filters."""
    from ui.tokens import BAND_LABELS

    all_cities = sorted(orders_df["City"].dropna().unique().tolist())

    return [
        FilterConfig(
            key="city",
            label="City type",
            type="multiselect",
            options=all_cities,
            default=all_cities,
            help="Order-level city type — applies to every page.",
        ),
        FilterConfig(
            key="band",
            label="Customer volume band",
            type="multiselect",
            options=BAND_LABELS,
            default=BAND_LABELS,
            help="1-2 / 3-5 / 6-10 / 11-20 / 21+ orders (customer-level) — applies to every page.",
        ),
    ]


def foodtrust_investigation_filters(suspects_df) -> List:
    """Build FoodTrust investigation filters."""
    min_date = suspects_df["Last_Order_Date"].min().date()
    max_date = suspects_df["Last_Order_Date"].max().date()

    return [
        FilterConfig(
            key="date_range",
            label="Last order date range",
            type="date_range",
            default=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        ),
        FilterConfig(
            key="risk_tiers",
            label="Risk tier",
            type="multiselect",
            options=["Low", "Medium", "High"],
            default=["Low", "Medium", "High"],
        ),
    ]