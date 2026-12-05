"""Campus map hero: aerial map of EPFL with one pin per sensor and a floating card for the
selected one. A Streamlit custom component (v2); the frontend is hero.js + hero.css."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

_HERE = Path(__file__).parent
_COMPONENT = st.components.v2.component(
    "uwsn_campus_hero",
    html='<div class="hero"></div>\n',
    css=(_HERE / "hero.css").read_text(),
    js=(_HERE / "hero.js").read_text(),
)


def campus_hero(sensors: list[dict], selected: str | None, online: int, *, key: str = "hero",
                height: int = 680):
    """Show the hero. Returns the component result: `.selected` (sensor whose card is open)
    and `.open` (set for one run when the user presses "Open analysis")."""
    return _COMPONENT(
        data={"sensors": sensors, "selected": selected, "online": online, "total": len(sensors),
              "height": height},
        key=key, height=height,
        on_selected_change=lambda: None, on_open_change=lambda: None,
    )
