"""NavBar Component — Responsive, accessible navigation"""

import streamlit as st
from typing import Callable, List, Optional
from dataclasses import dataclass


@dataclass
class NavItem:
    label: str
    icon: str = ""
    badge: str = ""
    disabled: bool = False


def NavBar(
    items: List[NavItem],
    active: int,
    on_change: Callable[[int], None],
    responsive: bool = True,
    key: Optional[str] = None,
) -> None:
    """
    Responsive navigation bar with hamburger menu on mobile.

    Features:
    - ≥1024px: Horizontal button bar
    - <1024px: Hamburger → drawer
    - Keyboard accessible, ARIA labeled
    - Active state management
    """
    nav_key = f"nav_{key}" if key else "nav_main"
    drawer_key = f"drawer_{key}" if key else "drawer_main"

    # Initialize drawer state
    if f"{drawer_key}_open" not in st.session_state:
        st.session_state[f"{drawer_key}_open"] = False

    # Desktop: Horizontal bar (≥1024px)
    st.markdown('<div class="nav-bar" role="navigation" aria-label="Main navigation">', unsafe_allow_html=True)

    cols = st.columns(len(items))
    for i, item in enumerate(items):
        with cols[i]:
            is_active = i == active
            btn_type = "primary" if is_active else "secondary"
            badge_html = f'<span class="badge" style="background: var(--color-primary); color: white;">{item.badge}</span>' if item.badge else ""

            if st.button(
                f"{item.icon} {item.label} {badge_html}",
                key=f"nav_{nav_key}_{i}",
                use_container_width=True,
                type=btn_type,
                disabled=item.disabled,
            ):
                on_change(i)
                st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

    # Mobile: Hamburger button (hidden on desktop via CSS)
    st.markdown(
        f"""
        <button class="nav-hamburger" aria-label="Toggle navigation menu"
                onclick="toggleDrawer('{drawer_key}')" aria-expanded="false">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <line x1="3" y1="6" x2="21" y2="6"></line>
                <line x1="3" y1="12" x2="21" y2="12"></line>
                <line x1="3" y1="18" x2="21" y2="18"></line>
            </svg>
        </button>
        """,
        unsafe_allow_html=True,
    )

    # Mobile Drawer
    is_open = st.session_state.get(f"{drawer_key}_open", False)
    drawer_class = "nav-drawer open" if is_open else "nav-drawer"
    drawer_items_html = "".join(
        '<li><button class="nav-drawer-item {}" onclick="selectNav({}, \'{}\')">{}</button></li>'.format(
            "active" if i == active else "", i, key, item.icon + " " + item.label
        )
        for i, item in enumerate(items)
    )

    st.markdown(
        f"""
        <div class="{drawer_class}" id="{drawer_key}" role="dialog" aria-modal="true" aria-label="Navigation menu">
            <div class="nav-drawer-header">
                <span style="font-weight: 700; font-size: 16px;">Navigation</span>
                <button class="nav-drawer-close" onclick="toggleDrawer('{drawer_key}')" aria-label="Close menu">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
            <ul class="nav-drawer-list">
                {drawer_items_html}
            </ul>
        </div>
        <div class="nav-drawer-overlay" onclick="toggleDrawer('{drawer_key}')" style="display: {'block' if is_open else 'none'};"></div>
        """,
        unsafe_allow_html=True,
    )

    # JavaScript for drawer (injected once)
    if f"nav_js_{key}" not in st.session_state:
        st.markdown(
            f"""
            <script>
            function toggleDrawer(key) {{
                const drawer = document.getElementById(key);
                const overlay = drawer.nextElementSibling;
                const isOpen = drawer.classList.toggle('open');
                overlay.style.display = isOpen ? 'block' : 'none';
                document.body.style.overflow = isOpen ? 'hidden' : '';
            }}
            function selectNav(index, key) {{
                // Use Streamlit's internal mechanism
                const btn = document.querySelector(`button[key="nav_{key}_{{index}}"]`);
                if (btn) {{
                    btn.click();
                }}
                toggleDrawer(key);
            }}
            // Close on escape
            document.addEventListener('keydown', (e) => {{
                if (e.key === 'Escape') {{
                    const drawers = document.querySelectorAll('.nav-drawer.open');
                    drawers.forEach(d => {{
                        d.classList.remove('open');
                        d.nextElementSibling.style.display = 'none';
                        document.body.style.overflow = '';
                    }});
                }}
            }});
            </script>
            """,
            unsafe_allow_html=True,
        )
        st.session_state[f"nav_js_{key}"] = True


def simple_nav_bar(
    items: List[str],
    active: int,
    on_change: Callable[[int], None],
    key: str = "simple_nav",
) -> None:
    """Simple horizontal nav bar for desktop-only or when drawer not needed."""
    cols = st.columns(len(items))
    for i, label in enumerate(items):
        with cols[i]:
            is_active = i == active
            if st.button(
                label,
                key=f"nav_{key}_{i}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                on_change(i)
                st.rerun()