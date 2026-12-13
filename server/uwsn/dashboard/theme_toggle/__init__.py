"""The light / dark toggle at the top right of every page (a Streamlit custom component, v2).

Streamlit keeps the chosen theme in the browser (localStorage, one entry per page path) and applies it
when the page loads, so the toggle animates, saves the choice for every page and reloads once. The sensor
and period filter is copied into the address (common.filter_bar), so it survives the reload.

Python needs to know the theme too, for the charts and the custom components: common.is_dark(). On load
the toggle reports the theme the browser is really showing, and Python stores it in the session."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from uwsn.dashboard import common

_HERE = Path(__file__).parent
_COMPONENT = st.components.v2.component(
    "uwsn_theme_toggle",
    html='<button class="toggle" type="button" role="switch"></button>\n',
    css=(_HERE / "toggle.css").read_text(),
    js=(_HERE / "toggle.js").read_text(),
)


def toggle(paths: list[str], *, key: str = "theme_toggle") -> None:
    """`paths`: the URL path of every page ("/", "/live", ...), so the choice is saved for all of them."""
    result = _COMPONENT(data={"dark": common.is_dark(), "paths": paths}, key=key, height=0,
                        on_dark_change=lambda: None)
    actual = result.dark                       # the browser's real theme, sent when Python got it wrong
    if actual is not None and bool(actual) != common.is_dark():
        st.session_state[common.DARK_KEY] = bool(actual)
        st.rerun()
