"""Campus map hero: aerial map of EPFL with one pin per sensor and a floating card for the
selected one. A Streamlit custom component (v2); the frontend is hero.js + hero.css."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from uwsn.dashboard import common

_HERE = Path(__file__).parent
_COMPONENT = st.components.v2.component(
    "uwsn_campus_hero",
    html='<div class="hero"></div>\n',
    css=(_HERE / "hero.css").read_text(),
    js=(_HERE / "intro.js").read_text() + "\n" + (_HERE / "hero.js").read_text(),   # intro.js: the presentation intro
)


def campus_hero(spots: list[dict], *, present: bool = False, intro: int = 0, key: str = "hero", height: int = 680):
    """Show the hero. `present`: the map fills the window (presentation view); a new `intro` number plays
    the wind-into-the-city intro first. Of the result, `.open` is a device_id for one run when "Open analysis"
    is pressed, and `.exit` is True for one run when the presentation view is left with Esc or the × button."""
    return _COMPONENT(data={"sensors": spots, "height": height, "present": present, "intro": intro,
                            "dark": common.is_dark()},
                      key=key, height=height, on_open_change=lambda: None, on_exit_change=lambda: None)
