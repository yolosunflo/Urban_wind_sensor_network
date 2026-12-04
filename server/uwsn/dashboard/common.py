"""Shared by every dashboard page: cached data loading, filters and small helpers."""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.config import SETTINGS
from uwsn.dashboard import charts
from uwsn.storage import Repository

REFRESH = "1m"          # how often new measurements are picked up from the database
FLAGGED_MODES = {"Hide": "hide", "Grey out": "grey", "Show": "show"}
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


# ---------------------------------------------------------------- data loading (cached)

@st.cache_resource
def get_repo() -> Repository:
    return Repository(SETTINGS.db_path)


@st.cache_data(ttl=REFRESH)
def load_sensors() -> pd.DataFrame:
    return get_repo().load_sensors()


@st.cache_data(ttl=REFRESH)
def load_measurements(device_ids: tuple | None, start: date | None = None, end: date | None = None,
                      usable_only: bool = False) -> pd.DataFrame:
    return get_repo().load_measurements(None if device_ids is None else list(device_ids),
                                        start, end, usable_only)


@st.cache_data(ttl=REFRESH)
def analyse_hourly(df_ok: pd.DataFrame) -> pd.DataFrame:
    return Analyzer(df_ok).hourly()


# ---------------------------------------------------------------- helpers

def dark_theme() -> bool:
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


def compass(deg: float) -> str:
    """Wind direction in degrees -> 'SW'."""
    return COMPASS[int(((deg % 360) + 22.5) // 45) % 8]


def site_name(site: str) -> str:
    """'Esplanade, open square (placeholder)' -> 'Esplanade'."""
    return site.split(",")[0].split("(")[0].strip() if site else ""


def sensor_label(device_id: str, sites: dict[str, str]) -> str:
    name = site_name(sites.get(device_id, ""))
    return f"{charts.short_id(device_id)} · {name}" if name else device_id


def require_data() -> pd.DataFrame:
    """All measurements; stops the page with a helpful message when the database is empty."""
    everything = load_measurements(device_ids=None)
    if everything.empty:
        st.title("Campus wind network")
        st.info("No measurements in the database yet.", icon=":material/database:")
        st.markdown("For a demo with fake data, run `python scripts/seed_fake_data.py --db fake.sqlite` "
                    "from the `server` folder, then start the dashboard with `UWSN_MODE=fake` "
                    f"(database now: `{SETTINGS.db_path}`).")
        st.stop()
    return everything


def filter_bar(everything: pd.DataFrame, sites: dict[str, str], prefix: str,
               extra=None) -> tuple[tuple, date, date]:
    """Sensors + period, in one row at the top of a page. Returns (ids, first day, last day).
    `extra`: optional function that draws more widgets in the same row."""
    all_ids = sorted(everything["device_id"].unique())
    first_day, last_day = everything["ts"].min().date(), everything["ts"].max().date()
    default = st.session_state.get("focus_sensor")
    with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
        selected = st.pills("Sensors", all_ids, selection_mode="multi", key=f"{prefix}_sensors",
                            default=[default] if default in all_ids else all_ids,
                            format_func=lambda d: sensor_label(d, sites))
        period = st.date_input("Period", key=f"{prefix}_period", value=(first_day, last_day),
                               min_value=first_day, max_value=last_day, format="YYYY-MM-DD", width=240)
        if extra:
            extra()
    if not selected:
        st.warning("Select at least one sensor.", icon=":material/sensors:")
        st.stop()
    if not isinstance(period, tuple) or len(period) != 2:
        st.info("Pick an end date to complete the period.", icon=":material/date_range:")
        st.stop()
    return tuple(selected), period[0], period[1]


def end_exclusive(day: date):
    return day + timedelta(days=1)
