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


SENSORS_KEY, PERIOD_KEY = "filter_sensors", "filter_period"   # shared by Analysis and Data
DARK_KEY = "theme_dark"


def switch_page(page) -> None:
    """st.switch_page, keeping the address parameters (the filter, written by filter_bar)."""
    st.switch_page(page, query_params={k: st.query_params.get_all(k) for k in st.query_params})


def is_dark() -> bool:
    """Is the page showing the dark theme? The theme toggle stores what the browser really shows; until it
    has, Streamlit's own idea (st.context.theme) is the best guess."""
    if DARK_KEY in st.session_state:
        return bool(st.session_state[DARK_KEY])
    return getattr(st.context.theme, "type", None) == "dark"


def _from_address(all_ids: list[str], first_day: date, last_day: date) -> tuple[list[str] | None, tuple | None]:
    """The filter as written in the address by filter_bar (?sensors=a&sensors=b&period=2026-12-01..2026-12-05)."""
    ids = [i for i in st.query_params.get_all("sensors") if i in all_ids] or None
    try:
        a, b = (date.fromisoformat(x) for x in st.query_params.get("period", "").split(".."))
        period = (a, b) if a <= b else None
    except ValueError:
        period = None
    return ids, period


def filter_bar(everything: pd.DataFrame, labels: dict[str, str], extra=None) -> tuple[tuple, date, date]:
    """Sensors + period, in one row at the top of a page. Returns (ids, first day, day after the last).
    The choice is shared by every page that shows this bar and kept for the session, so it survives page
    switches. It is also copied into the address, so it survives the reload of the theme toggle (a new
    session) and can be shared as a link. `extra`: optional function that draws more widgets in the same row."""
    all_ids = sorted(labels)
    first_day, last_day = everything["ts"].min().date(), everything["ts"].max().date()
    state = st.session_state
    # First visit: what the address says, else all sensors and the whole period. Later visits keep what
    # the user chose, trimmed to sensors and days that still exist.
    if SENSORS_KEY not in state or PERIOD_KEY not in state:
        ids, period = _from_address(all_ids, first_day, last_day)
        state.setdefault(SENSORS_KEY, ids or all_ids)
        state.setdefault(PERIOD_KEY, period or (first_day, last_day))
    kept = [i for i in state[SENSORS_KEY] if i in all_ids]
    state[SENSORS_KEY] = kept or all_ids
    focus = state.pop("focus_sensor", None)                       # coming from the overview card
    if focus in all_ids:
        state[SENSORS_KEY] = [focus]
    period = tuple(min(max(d, first_day), last_day) for d in state[PERIOD_KEY])
    state[PERIOD_KEY] = period or (first_day, last_day)
    with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
        selected = st.pills("Sensors", all_ids, selection_mode="multi", key=SENSORS_KEY,
                            persist_state="session", format_func=labels.get)
        period = st.date_input("Period", key=PERIOD_KEY, persist_state="session",
                               min_value=first_day, max_value=last_day, format="YYYY-MM-DD", width=240)
        if extra:
            extra()
    if selected and len(period) == 2:
        st.query_params["sensors"] = list(selected)
        st.query_params["period"] = f"{period[0]}..{period[1]}"
    if not selected or len(period) != 2:
        st.info("Select at least one sensor and a start and end date.")
        st.stop()
    return tuple(selected), period[0], period[1] + timedelta(days=1)
