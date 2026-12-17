"""The Live page's table: one row per message, newest first (Streamlit custom component, v2).

A plain HTML table instead of st.dataframe, which draws on a canvas and cannot mark one row. Rows that
arrive while the page is open flash orange, and the newest arrivals keep an orange border until the
next ones come in. The component remembers which rows it has shown, so the first load marks nothing."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from uwsn.config import SETTINGS
from uwsn.dashboard import common

_HERE = Path(__file__).parent
_COMPONENT = st.components.v2.component(
    "uwsn_live_table",
    html='<div class="wrap" role="region" aria-label="The latest messages, newest first" tabindex="0">'
         '<table><thead></thead><tbody></tbody></table></div>\n',
    css=(_HERE / "live_table.css").read_text(),
    js=(_HERE / "live_table.js").read_text(),
)

# (column, header, help text, number format); None = text
COLUMNS = [
    ("time", "Time", None, None),
    ("sensor", "Sensor", None, None),
    ("wind", "Wind (m/s)", None, "{:.2f}"),
    ("gust", "Gust (m/s)", None, "{:.2f}"),
    ("spread", "Wind spread (m/s)", "Standard deviation of the wind speed", "{:.2f}"),
    ("direction", "Direction (°)", "Where the wind comes from. 0 = north", "{:.0f}"),
    ("temperature", "Temp. (°C)", None, "{:.1f}"),
    ("battery", "Battery (V)", None, "{:.2f}"),
    ("problem", "Problem", "Quality flags. Empty = all good", None),
]
if not SETTINGS.battery_monitoring:                 # no battery measured on our nodes
    COLUMNS = [c for c in COLUMNS if c[0] != "battery"]


def _cell(value, fmt):
    if fmt is None:
        return "" if pd.isna(value) else str(value)
    return "–" if pd.isna(value) else fmt.format(value)


def rows_for_table(messages: pd.DataFrame) -> list[dict]:
    """data.latest_messages() -> what the component shows: an id per message and formatted cells."""
    out = []
    for _, m in messages.iterrows():
        cells = [m["time"].strftime("%d %b %H:%M:%S")] + [_cell(m[c], f) for c, _, _, f in COLUMNS[1:]]
        out.append({"id": f"{m['time'].isoformat()}|{m['sensor']}", "cells": cells})
    return out


def live_table(messages: pd.DataFrame, *, height: int = 620, key: str = "live_table"):
    columns = [{"label": label, "help": help_, "num": fmt is not None} for _, label, help_, fmt in COLUMNS]
    return _COMPONENT(data={"columns": columns, "rows": rows_for_table(messages), "dark": common.is_dark()}, key=key, height=height)
