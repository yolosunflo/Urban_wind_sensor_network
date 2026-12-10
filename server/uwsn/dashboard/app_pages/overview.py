"""Overview: which spot is hot and still? One sentence, the campus map, one card per spot."""
import pandas as pd
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.dashboard import common, data
from uwsn.dashboard.hero import campus_hero
from uwsn.models import TEMP_FAULT_MASK

DAYS = 7


def num(v):
    return None if pd.isna(v) else float(v)


@st.fragment(run_every=common.REFRESH_S)        # new readings appear without reloading the page
def page():
    everything = common.require_data()
    sensors = common.load_sensors()
    ids = sorted(everything["device_id"].unique())
    names = common.names(ids, sensors)
    health = data.network_health(everything, pd.Timestamp.now(tz="UTC"))

    usable = common.load_measurements(None, usable_only=True)
    usable["temp_c"] = usable["temp_c"].where((usable["flags"] & TEMP_FAULT_MASK) == 0)
    recent = usable[usable["ts"] > everything["ts"].max() - pd.Timedelta(days=DAYS)]
    hourly = Analyzer(recent).hourly()
    shares = data.hot_and_still(hourly)

    # now = the newest reliable reading of every spot that is still sending
    online = health.index[health["status"] != "Offline"]
    now = usable.sort_values("ts").groupby("device_id").tail(1).set_index("device_id")
    now = now[now.index.isin(online)]
    warmer = data.warmer_than_others(now["temp_c"])

    st.title(data.headline(shares, names))
    st.caption(f"{':orange[**Simulated data.**] ' if common.SIMULATED else ''}Last {DAYS} days. "
               f"Hot: at least {data.HOT_C:g} °C warmer than the other spots. "
               f"Still: wind below {data.STILL_MS:g} m/s.")

    spots = []
    for dev in ids:
        if dev not in sensors.index or sensors.loc[dev, ["lat", "lon"]].isna().any():
            continue
        s, h = sensors.loc[dev], health.loc[dev]
        reading = None
        if dev in now.index:
            r = now.loc[dev]
            reading = {"speed": num(r["mean_speed_ms"]), "dir": num(r["mean_dir_deg"]),
                       "from": common.compass(r["mean_dir_deg"]), "temp": num(r["temp_c"]),
                       "warmer": num(warmer[dev]), "verdict": data.verdict(r["mean_speed_ms"], warmer[dev])}
        mine = hourly[hourly["device_id"] == dev]["mean_speed_ms"].tail(24)
        spots.append({
            "id": dev, "name": names[dev], "lat": num(s["lat"]), "lon": num(s["lon"]),
            "status": h["status"], "age": h["age"], "battery": num(h["battery_v"]),
            "low_battery": bool(h["low_battery"]), "now": reading,
            "share": {k: num(shares[k].get(dev, float("nan"))) for k in ("all", "day", "night")},
            "series": [num(v) for v in mine]})

    if spots:
        result = campus_hero(spots)
        if result.open:
            st.session_state.focus_sensor = result.open
            st.switch_page("app_pages/analysis.py")
    missing = [d for d in ids if d not in [s["id"] for s in spots]]
    if missing:
        st.info(f"Not on the map, no position yet: {', '.join(missing)}. "
                "Add them with scripts/register_sensors.py.", icon=":material/location_off:")

    problems = data.attention_items(health, names)
    st.markdown("\n\n".join(f":orange[:material/error:] {p}" for p in problems)
                or ":green[:material/check_circle:] Every sensor is sending.")


page()
