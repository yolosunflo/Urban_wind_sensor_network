"""Data: every message as it arrives, and a CSV download."""
from datetime import timedelta

import streamlit as st

from uwsn.analysis import Analyzer
from uwsn.dashboard import common, data
from uwsn.export import DataExporter

st.title("Data")


@st.fragment(run_every=common.REFRESH_S)        # new messages appear without reloading the page
def live_list(was_empty: bool):
    rows = common.load_measurements(device_ids=None)
    if rows.empty:
        st.info("Waiting for the first message.", icon=":material/hourglass_empty:")
        return
    if was_empty:
        st.rerun()                              # the first message arrived: draw the rest of the page
    names = common.names(rows["device_id"].unique(), common.load_sensors())
    st.caption(f"{':orange[**Simulated data.**] ' if common.SIMULATED else ''}"
               "One line per message, newest first. Swiss time.")
    number = st.column_config.NumberColumn
    st.dataframe(
        data.latest_messages(rows, names), hide_index=True, height=460, key="live",
        alt="The latest message from every sensor, newest first",
        column_config={
            "time": st.column_config.DatetimeColumn("Time", format="DD MMM HH:mm:ss", timezone=data.LOCAL_TZ),
            "sensor": "Sensor",
            "wind": number("Wind (m/s)", format="%.2f"),
            "gust": number("Gust (m/s)", format="%.2f"),
            "spread": number("Wind spread (m/s)", format="%.2f", help="Standard deviation of the wind speed"),
            "direction": number("Direction (°)", format="%.0f", help="Where the wind comes from. 0 = north"),
            "temperature": number("Temp. (°C)", format="%.1f"),
            "battery": number("Battery (V)", format="%.2f"),
            "problem": st.column_config.TextColumn("Problem", help="Quality flags. Empty = all good")})


everything = common.load_measurements(device_ids=None)
live_list(was_empty=everything.empty)
if everything.empty:
    st.stop()
labels = common.names(sorted(everything["device_id"].unique()), common.load_sensors())

st.subheader("Download")


def options():
    st.segmented_control("Resolution", ["10 min", "Hourly"], default="10 min", key="dl_resolution",
                         help="10 min: every message as received, with its quality flags. "
                              "Hourly: means of the reliable data only.")
    st.toggle("Include unreliable rows", value=True, key="dl_flagged",
              help="Rows the server flagged (spike, stuck sensor, sensor fault...). "
                   "The flags column says why. Only for 10-min data.")


ids, start, end = common.filter_bar(everything, labels, "dl", extra=options)
resolution = st.session_state.get("dl_resolution") or "10 min"
include_flagged = st.session_state.get("dl_flagged", True)

last = end - timedelta(days=1)
if resolution == "Hourly":
    table = Analyzer(common.load_measurements(ids, start, end, usable_only=True)).hourly()
    csv = table.to_csv(index=False)
else:
    table = common.load_measurements(ids, start, end, usable_only=not include_flagged)
    csv = DataExporter().csv_text(table)

name = f"uwsn_{start:%Y%m%d}_{last:%Y%m%d}_{'hourly' if resolution == 'Hourly' else '10min'}.csv"
with st.container(border=True):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(f"**{len(table):,} rows** · {len(ids)} sensors · {start:%d %b} – {last:%d %b %Y}")
        st.space("stretch")
        st.download_button("Download CSV", csv.encode(), file_name=name, mime="text/csv",
                           icon=":material/download:", type="primary", disabled=table.empty)

with st.expander("What the columns mean", icon=":material/help:"):
    st.markdown(
        "- **mean_speed_ms**: mean wind speed over the 10-minute window (m/s)\n"
        "- **gust_ms**: strongest short gust in the window (m/s)\n"
        "- **mean_dir_deg**: direction the wind comes from, 0° = north, 90° = east\n"
        "- **std_speed_ms**: standard deviation of the speed, a measure of turbulence (m/s)\n"
        "- **temp_c**: air temperature (°C)\n"
        "- **battery_v**: node battery voltage (V)\n"
        "- **flags**: quality flags set by the server, as a number; 0 means no flag\n"
        "- **usable** (download only): true when the wind values are reliable\n"
        "- **flags_text** (download only): the flags in words, for example SENSOR_FAULT")
