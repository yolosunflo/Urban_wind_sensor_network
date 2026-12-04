"""Overview: aerial map of the campus with a card for the chosen sensor, then the network in four numbers."""
from datetime import timedelta

import pandas as pd
import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.dashboard import common, data
from uwsn.dashboard.hero import campus_hero

CALM_MS = 1.0
everything = common.require_data()                                  # all sensors, all time
usable = common.load_measurements(None, usable_only=True)
sensors = common.load_sensors()
meta = sensors.set_index("device_id") if not sensors.empty else pd.DataFrame(
    columns=["lat", "lon", "height_m", "site_description"])
all_ids = sorted(everything["device_id"].unique())

latest_ts = everything["ts"].max()
day_ago = latest_ts - timedelta(hours=24)
last_day_all = everything[everything["ts"] > day_ago]
last_day_ok = usable[usable["ts"] > day_ago]
received = Analyzer(last_day_all).availability() if not last_day_all.empty else pd.Series(dtype=float)
health = data.network_health(everything, sensors, all_ids, received).set_index("device_id")
latest_ok = usable.sort_values("ts").groupby("device_id").tail(1).set_index("device_id")
now_utc = pd.Timestamp.now(tz="UTC")


def num(v):
    return None if pd.isna(v) else float(v)


def about(dev: str, site: str, height) -> str:
    """'Esplanade, open square (placeholder)' + height -> one plain sentence for the card."""
    detail = site.split(",", 1)[1].strip() if "," in site else ""
    text = f"{detail[:1].upper()}{detail[1:]}." if detail else ""
    if pd.notna(height):
        text += f" Mounted {height:g} m above ground."
    return f"{text} Sensor {dev}.".strip()


def sensor_payload(dev: str) -> dict:
    site = str(meta["site_description"].get(dev, "") or "")
    h = health.loc[dev]
    mine = last_day_ok[last_day_ok["device_id"] == dev]
    series = mine.set_index("ts")["mean_speed_ms"].resample("1h").mean().round(2)
    now = None
    if dev in latest_ok.index:
        r = latest_ok.loc[dev]
        now = {"speed": num(r["mean_speed_ms"]), "gust": num(r["gust_ms"]), "dir": num(r["mean_dir_deg"]),
               "temp": num(r["temp_c"]), "compass": common.compass(r["mean_dir_deg"])}
    status = {"Online": "Online", "Delayed": "Late", "Offline": "Offline"}.get(h["status"], "No data")
    return {
        "id": dev, "name": common.site_name(site) or dev, "about": about(dev, site, meta["height_m"].get(dev)),
        "lat": num(meta["lat"].get(dev)), "lon": num(meta["lon"].get(dev)),
        "status": status, "online": h["status"] in ("Online", "Delayed"),
        "age": data.humanize_age(now_utc - h["last_seen"]) if pd.notna(h["last_seen"]) else "never",
        "now": now,
        "day": None if mine.empty else {
            "mean": num(mine["mean_speed_ms"].mean()), "max_gust": num(mine["gust_ms"].max()),
            "calm": 100 * float((mine["mean_speed_ms"] < CALM_MS).mean()),
            "series": [None if pd.isna(v) else float(v) for v in series]},
        "battery": num(h["battery_v"]), "low_battery": bool(h["low_battery"]),
        "calibration": str(h["calibration"]), "calibration_due": bool(h["calibration_due"]),
        "received": None if pd.isna(h["availability"]) else 100 * float(h["availability"]),
    }


payload = [sensor_payload(d) for d in all_ids if pd.notna(meta["lat"].get(d)) and pd.notna(meta["lon"].get(d))]
online = int(health["status"].isin(["Online", "Delayed"]).sum())

# ---------------------------------------------------------------- page
st.title("Campus wind")
st.caption(f"Live from {len(all_ids)} sensors on the EPFL campus. "
           f"Latest message {latest_ts.tz_convert('Europe/Zurich'):%-d %B, %H:%M}.")

if not payload:
    st.info("The sensors have no position stored yet, so they cannot be shown on the map. "
            "Add them with scripts/register_sensors.py.", icon=":material/location_off:")
else:
    chosen = (st.session_state.get("hero") or {}).get("selected")
    result = campus_hero(payload, chosen if chosen in all_ids else payload[0]["id"], online)
    if result.open:
        st.session_state.focus_sensor = result.open
        st.switch_page("app_pages/analysis.py")

# ---------------------------------------------------------------- the network in four numbers
st.subheader("Across the network", anchor=False)
live = latest_ok[latest_ok.index.isin(health.index[health["status"].isin(["Online", "Delayed"])])]
temps = live["temp_c"].dropna()
tiles = [
    ("Wind now", f"{live['mean_speed_ms'].mean():.1f}" if len(live) else "–", "m/s",
     "Mean of the latest reading of every sensor that is sending."),
    ("Mean wind, 24 h", f"{last_day_ok['mean_speed_ms'].mean():.1f}" if len(last_day_ok) else "–", "m/s", None),
    ("Calm, 24 h", f"{100 * (last_day_ok['mean_speed_ms'] < CALM_MS).mean():.0f}" if len(last_day_ok) else "–", "%",
     f"Share of time with wind below {CALM_MS:g} m/s: a sign of poor ventilation."),
    ("Temperature now", f"{temps.mean():.1f}" if len(temps) else "–", "°C", None),
]
with st.container(horizontal=True, gap="small"):
    for i, (label, value, unit, help_text) in enumerate(tiles):
        with st.container(key=f"tile_{i}"):
            st.metric(label, f"{value} {unit}", help=help_text)

problems = data.attention_items(health.reset_index())
with st.container(key="tile_attention"):
    if problems:
        st.markdown("**Needs attention**\n\n" + "\n\n".join(problems))
    else:
        st.markdown(":green[:material/check_circle:] Every sensor is sending and healthy.")
