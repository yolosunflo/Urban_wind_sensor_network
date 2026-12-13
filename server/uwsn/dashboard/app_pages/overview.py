"""Overview: which spot is hot and still? One sentence, the campus map, one card per spot."""
import pandas as pd
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.dashboard import common, data, photos
from uwsn.dashboard.hero import campus_hero
from uwsn.models import TEMP_FAULT_MASK

DAYS = 7
RECENT = 30         # messages in the live wind trace of the card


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
        recent = usable[usable["device_id"] == dev].sort_values("ts")["mean_speed_ms"].tail(RECENT)
        newest = everything.loc[everything["device_id"] == dev, "ts"].max()
        spots.append({
            "id": dev, "name": names[dev], "lat": num(s["lat"]), "lon": num(s["lon"]),
            "photo": photos.url(dev),
            "status": h["status"], "age": h["age"], "battery": num(h["battery_v"]),
            "low_battery": bool(h["low_battery"]), "now": reading,
            "share": {k: num(shares[k].get(dev, float("nan"))) for k in ("all", "day", "night")},
            "recent": [num(v) for v in recent],
            "last_ts": None if pd.isna(newest) else int(newest.timestamp())})

    if spots:
        result = campus_hero(spots, present=st.session_state.get("present", False),
                             intro=st.session_state.get("present_intro", 0))
        if result.exit:                          # Esc or the × button in the presentation view
            st.session_state.present = False
            st.rerun()
        if result.open:
            st.session_state.focus_sensor = result.open
            common.switch_page("app_pages/analysis.py")
    missing = [d for d in ids if d not in [s["id"] for s in spots]]
    if missing:
        st.info(f"Not on the map, no position yet: {', '.join(missing)}. "
                "Add them with scripts/register_sensors.py.", icon=":material/location_off:")

    problems = data.attention_items(health, names)
    with st.container(key="status"):
        st.markdown("\n\n".join(f":orange[:material/error:] {p}" for p in problems)
                    or ":green[:material/check_circle:] Every sensor is sending.")


page()

# ---------------------------------------------------------------- a photo of each sensor where it hangs
ids = sorted(common.load_sensors().index)
if ids:
    names = common.names(ids, common.load_sensors())
    with st.container(key="photos"), st.popover("Sensor photos", icon=":material/photo_camera:"):
        dev = st.selectbox("Sensor", ids, format_func=names.get, key="photo_sensor")
        has_photo = photos.url(dev) is not None
        st.caption("The photo replaces the aerial picture in this sensor's card.")
        turn = st.session_state.setdefault("photo_turn", 0)          # a new key empties the uploader
        file = st.file_uploader("Photo of the sensor at its spot", type=["jpg", "jpeg", "png", "webp"],
                                key=f"photo_file_{turn}", max_upload_size=20)
        if file is not None:
            if file.size > photos.MAX_BYTES:
                st.error("This picture is larger than 20 MB. Choose a smaller one.")
            else:
                try:
                    photos.save(dev, file)
                except ValueError as err:
                    st.error(str(err))
                else:
                    st.session_state.photo_turn = turn + 1
                    st.toast(f"Photo saved for {names[dev]}.", icon=":material/check_circle:")
                    st.rerun()
        if has_photo and st.button("Use the aerial picture again", icon=":material/undo:", key="photo_remove"):
            photos.remove(dev)
            st.rerun()
