"""Data: pick sensors, period and resolution, preview the rows, download them as CSV."""
import streamlit as st

from uwsn.dashboard import common
from uwsn.export import DataExporter

everything = common.require_data()
sensors = common.load_sensors()
sites = sensors.set_index("device_id")["site_description"].to_dict() if not sensors.empty else {}

st.title("Data")
st.caption("Raw measurements for your own analysis. Times are in UTC.")


def options():
    st.segmented_control("Resolution", ["10 min", "Hourly"], default="10 min", key="dl_resolution",
                         help="10 min: every message as received, with its quality flags. "
                              "Hourly: means of the reliable data only.")
    st.toggle("Include unreliable rows", value=True, key="dl_flagged",
              help="Rows the server flagged (spike, stuck sensor, sensor fault...). "
                   "The flags column says why. Only for 10-min data.")


ids, start_day, end_day = common.filter_bar(everything, sites, "dl", extra=options)
resolution = st.session_state.get("dl_resolution") or "10 min"
include_flagged = st.session_state.get("dl_flagged", True)

start, end = start_day, common.end_exclusive(end_day)
if resolution == "Hourly":
    table = common.analyse_hourly(common.load_measurements(ids, start, end, usable_only=True))
    csv = table.to_csv(index=False)
else:
    table = common.load_measurements(ids, start, end, usable_only=not include_flagged)
    csv = DataExporter().csv_text(table)

name = f"uwsn_{start_day:%Y%m%d}_{end_day:%Y%m%d}_{'hourly' if resolution == 'Hourly' else '10min'}.csv"
with st.container(border=True):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(f"**{len(table):,} rows** · {len(ids)} sensors · {start_day:%d %b} – {end_day:%d %b %Y}")
        st.space("stretch")
        st.download_button("Download CSV", csv.encode(), file_name=name, mime="text/csv",
                           icon=":material/download:", type="primary", disabled=table.empty)
    if table.empty:
        st.info("No data for this selection.", icon=":material/search_off:")
    else:
        st.dataframe(table.head(500), hide_index=True, height=480,
                     alt="Preview of the first 500 rows that the CSV download will contain")
        if len(table) > 500:
            st.caption("Showing the first 500 rows. The download has all of them.")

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
