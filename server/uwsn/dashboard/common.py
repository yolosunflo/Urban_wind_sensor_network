"""Shared by every dashboard page: cached data loading, the filter bar and sensor names."""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from uwsn.config import SETTINGS
from uwsn.storage import Repository

REFRESH_S = 10          # how often new measurements are picked up from the database
SIMULATED = SETTINGS.db_path.startswith("fake")
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


@st.cache_resource
def get_repo() -> Repository:
    return Repository(SETTINGS.db_path)


@st.cache_data(ttl=REFRESH_S - 1)
def load_sensors() -> pd.DataFrame:
    """The registered sensors, one row per device_id."""
    return get_repo().load_sensors().set_index("device_id")


@st.cache_data(ttl=REFRESH_S - 1)
def load_measurements(device_ids: tuple | None, start: date | None = None, end: date | None = None,
                      usable_only: bool = False) -> pd.DataFrame:
    return get_repo().load_measurements(None if device_ids is None else list(device_ids),
                                        start, end, usable_only)


def compass(deg: float) -> str:
    """Wind direction in degrees -> 'SW'."""
    return "–" if pd.isna(deg) else COMPASS[int(((deg % 360) + 22.5) // 45) % 8]


def spot_name(site: str) -> str:
    """'Esplanade, open square (placeholder)' -> 'Esplanade'."""
    return site.split(",")[0].split("(")[0].strip()


def names(device_ids, sensors: pd.DataFrame) -> dict[str, str]:
    """device_id -> name of the spot, or the device_id itself if the sensor is not registered."""
    sites = sensors["site_description"].fillna("").to_dict()
    return {d: spot_name(sites.get(d, "")) or d for d in device_ids}


def require_data() -> pd.DataFrame:
    """All measurements; stops the page with a helpful message when the database is empty."""
    everything = load_measurements(device_ids=None)
    if everything.empty:
        st.title("Campus wind")
        st.html('<div class="bise-state" role="img" aria-label="Bise, the mascot, looking puzzled"></div>')
        st.info("No measurements yet.", icon=":material/database:")
        st.markdown("Real sensors: run `python main.py` in a second terminal. Simulated data: run "
                    "`python scripts/seed_fake_data.py --db fake.sqlite`, then start the dashboard "
                    "with `UWSN_MODE=fake`.")
        st.stop()
    return everything


def filter_bar(everything: pd.DataFrame, labels: dict[str, str], prefix: str,
               extra=None) -> tuple[tuple, date, date]:
    """Sensors + period, in one row at the top of a page. Returns (ids, first day, day after the last).
    `extra`: optional function that draws more widgets in the same row."""
    all_ids = sorted(labels)
    first_day, last_day = everything["ts"].min().date(), everything["ts"].max().date()
    focus = st.session_state.pop("focus_sensor", None)               # coming from the overview card
    with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
        selected = st.pills("Sensors", all_ids, selection_mode="multi", key=f"{prefix}_sensors",
                            default=[focus] if focus in all_ids else all_ids, format_func=labels.get)
        period = st.date_input("Period", key=f"{prefix}_period", value=(first_day, last_day),
                               min_value=first_day, max_value=last_day, format="YYYY-MM-DD", width=240)
        if extra:
            extra()
    if not selected or len(period) != 2:
        st.info("Select at least one sensor and a start and end date.")
        st.stop()
    return tuple(selected), period[0], period[1] + timedelta(days=1)
